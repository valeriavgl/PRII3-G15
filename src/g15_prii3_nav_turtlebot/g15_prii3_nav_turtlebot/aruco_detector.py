import argparse
import sys
import cv2 as cv
import cv2.aruco as aruco
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Image
from std_msgs.msg import String

CALIB_PATH = "/home/valeria/Documents/UPV/3/PRII3-G15/camera/calibration/calibracion_camara.yml"
MARKER_SIZE = 0.1  # metros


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
        self.text = ""

        # Cargar calibración y definir esquinas 3D del marcador centradas en (0,0)
        self.cameraMatrix, self.distCoeffs = extract_yml(CALIB_PATH)
        self.obj_points = np.array(
            [[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], dtype=np.float32
        ) * (MARKER_SIZE / 2.0)

        # Detectores para 4x4 (tablero físico) y 5x5 (simulación)
        params = aruco.DetectorParameters()
        self.detectores = [
            aruco.ArucoDetector(aruco.getPredefinedDictionary(d), params)
            for d in (aruco.DICT_4X4_100, aruco.DICT_5X5_100)
        ]

        # Suscriptor a la cámara, publicador en /arucos y temporizador cada 0.5 s
        self.create_subscription(Image, camara, self.callback_imagen, 10)
        self.pub = self.create_publisher(String, '/arucos', 10)
        self.pub_img = self.create_publisher(Image, '/image_arucos', 10)    
        self.create_timer(0.5, self.callback_topico_aruco)
        self.get_logger().info(f'Escuchando {camara} (rectificar={rectificar}) -> /arucos')

    def callback_imagen(self, msg):
        image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        # Rectifica solo si se activa -r (cámara real); en Gazebo usa la imagen directa
        img_proc = cv.undistort(image, self.cameraMatrix, self.distCoeffs) if self.rectificar else image
        #dist_pnp = None if self.rectificar else self.distCoeffs
        dist_pnp = np.zeros((4, 1), dtype=np.float32) if self.rectificar else self.distCoeffs

        # Busca marcadores (4x4 y 5x5)
        for det in self.detectores:
            corners, ids, _ = det.detectMarkers(img_proc)
            if ids is not None:
                break

        detectados = []
        if ids is not None:
            aruco.drawDetectedMarkers(img_proc, corners, ids)
            for i, marker_id in enumerate(ids.flatten()):
                # solvePnP calcula rotación (rvec) y posición 3D (tvec)
                _, rvec, tvec = cv.solvePnP(self.obj_points, corners[i], self.cameraMatrix, dist_pnp)
                x, y, z = tvec.flatten()
                cv.drawFrameAxes(img_proc, self.cameraMatrix, dist_pnp, rvec, tvec, MARKER_SIZE)
                x, y, z = tvec.flatten()
                detectados.append(f"ID:{int(marker_id)} (X:{x:.2f}, Y:{y:.2f}, Z:{z:.2f})")
                
        self.text = " | ".join(detectados)
        self.pub_img.publish(self.bridge.cv2_to_imgmsg(img_proc, encoding='bgr8'))

    def callback_topico_aruco(self):
        self.pub.publish(String(data=self.text))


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