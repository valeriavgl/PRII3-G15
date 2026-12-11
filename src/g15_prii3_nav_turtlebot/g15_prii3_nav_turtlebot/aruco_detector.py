import argparse
import sys
import cv2 as cv
import cv2.aruco as aruco
import numpy as np
import rclpy
import os
from cv_bridge import CvBridge
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Image
from std_msgs.msg import String


BASE_DIR = os.path.expanduser("~/Documents/Proyecto3/PRII3-G15")
CALIB_PATH = os.path.join(BASE_DIR, "camera/calibration/calibracion_camara.yml")
MARKER_SIZE = 0.1  # metros
IDS_VALIDOS = [20, 21, 22, 23, 51, 52, 53, 54, 55, 56, 57, 58, 59]


def extract_yml(path_doc):
    # Abre el .yml y extrae la matriz de cámara y coeficientes de distorsión
    p_file = cv.FileStorage(path_doc, cv.FILE_STORAGE_READ)
    if not p_file.isOpened():
        sys.exit(f"No se pudo abrir el archivo de calibración: {path_doc}")
    cameraMatrix = p_file.getNode("cameraMatrix").mat()
    distCoeffs = p_file.getNode("distCoeffs").mat()
    p_file.release()
    return cameraMatrix, distCoeffs


class ArucoDetector(Node):
    def __init__(self, camara, rectificar):
        super().__init__('aruco_detector')
        self.bridge = CvBridge()
        self.rectificar = rectificar

        # Almacena el texto general y los datos por ID para publicarlos en el timer
        self.text = ""
        self.datos_por_id = {}

        # Cargar calibración y definir esquinas 3D del marcador centradas en (0,0)
        self.cameraMatrix, self.distCoeffs = extract_yml(CALIB_PATH)
        self.obj_points = np.array(
            [[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], dtype=np.float32
        ) * (MARKER_SIZE / 2.0)

        # Detectores para 4x4 (tablero físico) y 5x5 (simulación) en OpenCV 4.5.4
        self.aruco_params = aruco.DetectorParameters_create()
        self.diccionarios = [
            aruco.Dictionary_get(dic)
            for dic in (aruco.DICT_4X4_100, aruco.DICT_5X5_100)
        ]

        # Crea un publicador independiente para cada ID válido
        self.pubs_arucos = {
            aruco_id: self.create_publisher(PoseStamped, f'/overhead_camera/aruco_{aruco_id}', 10)
            for aruco_id in IDS_VALIDOS
        }

        # Suscriptor a la cámara, publicador en /arucos y temporizador cada 0.5 s
        self.create_subscription(Image, camara, self.callback_imagen, 10)
        self.pub = self.create_publisher(String, '/arucos', 10)
        self.pub_img = self.create_publisher(Image, '/image_arucos', 10)
        self.create_timer(0.5, self.callback_topico_aruco)

        self.get_logger().info(f'Escuchando {camara} (rectificar={rectificar}) -> /overhead_camera/aruco_<id>')

    def callback_imagen(self, msg):
        image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        # Rectifica solo si se activa -r (cámara real); en Gazebo usa la imagen directa
        img_proc = cv.undistort(image, self.cameraMatrix, self.distCoeffs) if self.rectificar else image
        dist_pnp = np.zeros((4, 1), dtype=np.float32) if self.rectificar else self.distCoeffs

        # Busca marcadores (4x4 y 5x5)
        corners, ids = None, None
        for dic in self.diccionarios:
            corners, ids, _ = aruco.detectMarkers(img_proc, dic, parameters=self.aruco_params)
            if ids is not None:
                break

        detectados = []
        detectados_id = {}

        if ids is not None:
            for i, marker_id in enumerate(ids.flatten()):
                id_num = int(marker_id)

                # Filtra solo los IDs incluidos en la lista válida
                if id_num not in self.pubs_arucos:
                    continue

                # Dibuja el contorno del marcador válido
                aruco.drawDetectedMarkers(img_proc, [corners[i]], np.array([[id_num]]))

                # solvePnP calcula rotación (rvec) y posición 3D (tvec)
                _, rvec, tvec = cv.solvePnP(self.obj_points, corners[i], self.cameraMatrix, dist_pnp)
                cv.drawFrameAxes(img_proc, self.cameraMatrix, dist_pnp, rvec, tvec, MARKER_SIZE)
                x, y, z = tvec.flatten()

                # Formatea el texto con ID y coordenadas en metros
                info = f"ID:{id_num} (X:{x:.2f}, Y:{y:.2f}, Z:{z:.2f})"
                detectados.append(info)
                detectados_id[id_num] = (float(x), float(y), float(z))

                # Dibuja el ID y las coordenadas encima de la esquina superior izquierda del ArUco
                pos_texto = (int(corners[i][0][0][0]), int(corners[i][0][0][1]) - 10)
                cv.putText(
                    img_proc,
                    f"ID:{id_num} X:{x:.2f} Y:{y:.2f} Z:{z:.2f}m",
                    pos_texto,
                    cv.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    2,
                )

        # Guarda los resultados para publicarlos en el timer y envía la imagen procesada
        self.text = " | ".join(detectados)
        self.datos_por_id = detectados_id
        self.pub_img.publish(self.bridge.cv2_to_imgmsg(img_proc, encoding='bgr8'))

    def callback_topico_aruco(self):
        # Imprime y publica solo si se ha detectado algún ArUco válido
        if self.text:
            self.get_logger().info(f'Coordenadas -> {self.text}')
            self.pub.publish(String(data=self.text))

            # Publica cada detección en su tópico correspondiente (/overhead_camera/aruco_<id>)
            ahora = self.get_clock().now().to_msg()
            for aruco_id, (x, y, z) in self.datos_por_id.items():
                pose_msg = PoseStamped()
                pose_msg.header.frame_id = 'map'
                pose_msg.header.stamp = ahora
                pose_msg.pose.position.x = x
                pose_msg.pose.position.y = y
                pose_msg.pose.position.z = z
                pose_msg.pose.orientation.w = 1.0
                self.pubs_arucos[aruco_id].publish(pose_msg)


def main(args=None):
    # Opciones por terminal: -c (tópico cámara) y -r (rectificar imagen)
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', '--camara', default='/camera/image_raw')
    parser.add_argument('-r', '--rectificar', action='store_true')
    cli = parser.parse_args(remove_ros_args(args or sys.argv)[1:])

    rclpy.init(args=args)
    nodo = ArucoDetector(cli.camara, cli.rectificar)
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
