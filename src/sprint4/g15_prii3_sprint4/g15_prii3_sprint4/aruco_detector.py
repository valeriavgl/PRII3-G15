import argparse
import json
import math
import os
import sys
import cv2 as cv
import cv2.aruco as aruco
import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Image
from std_msgs.msg import String

# Calibración instalada con el paquete (config/calibracion_camara.yml): vale en cualquier PC
CALIB_PATH = os.path.join(get_package_share_directory('g15_prii3_sprint4'),
                          'config', 'calibracion_camara.yml')
MARKER_SIZE = 0.1
IDS_VALIDOS = [20, 21, 22, 23, 51, 52, 53, 54, 55, 56, 57, 58, 59]


class ArucoDetector(Node):
    def __init__(self, camara, rectificar, offset_frente):
        super().__init__('aruco_detector')
        self.bridge = CvBridge()
        self.rectificar = rectificar
        self.offset_frente = math.radians(offset_frente)
        self.ultima_deteccion = {}

        # Carga calibración si está disponible
        fs = cv.FileStorage(CALIB_PATH, cv.FILE_STORAGE_READ)
        self.cam_mat = fs.getNode("cameraMatrix").mat() if fs.isOpened() else None
        self.dist_coeffs = fs.getNode("distCoeffs").mat() if fs.isOpened() else None
        if fs.isOpened():
            fs.release()
        else:
            self.get_logger().warn(f'Sin calibración en {CALIB_PATH}: se publican píxeles (u, v), no metros')

        self.obj_points = np.array(
            [[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], dtype=np.float32
        ) * (MARKER_SIZE / 2.0)

        self.detector = aruco.ArucoDetector(
            aruco.getPredefinedDictionary(aruco.DICT_4X4_100),
            aruco.DetectorParameters()
        )

        # Un topic /overhead_camera/aruco_<ID> por cada marcador válido
        self.pubs = {
            i: self.create_publisher(String, f'/overhead_camera/aruco_{i}', 10)
            for i in IDS_VALIDOS
        }
        self.create_subscription(Image, camara, self.callback_imagen, 10)
        self.create_timer(0.1, self.publicar_datos)
        self.get_logger().info(f'Detector ArUco (PBI 4.1) activo en {camara}')

    def callback_imagen(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        dist = self.dist_coeffs

        if self.rectificar and self.cam_mat is not None:
            img = cv.undistort(img, self.cam_mat, self.dist_coeffs)
            dist = np.zeros((4, 1), dtype=np.float32)

        corners, ids, _ = self.detector.detectMarkers(img)
        detecciones = {}

        if ids is not None:
            for i, marker_id in enumerate(ids.flatten()):
                id_num = int(marker_id)
                if id_num not in self.pubs:
                    continue

                pts = corners[i][0]
                u, v = float(np.mean(pts[:, 0])), float(np.mean(pts[:, 1]))
                frente_u = 0.5 * float(pts[0, 0] + pts[1, 0])
                frente_v = 0.5 * float(pts[0, 1] + pts[1, 1])

                yaw = math.atan2(frente_v - v, frente_u - u) + self.offset_frente
                yaw = (yaw + math.pi) % (2.0 * math.pi) - math.pi

                if self.cam_mat is not None:
                    _, _, tvec = cv.solvePnP(self.obj_points, corners[i], self.cam_mat, dist)
                    x, y, _ = tvec.flatten()
                else:
                    x, y = u, v

                detecciones[id_num] = {
                    'id': id_num,
                    'x': round(float(x), 3),
                    'y': round(float(y), 3),
                    'yaw': round(yaw, 3),
                    'u': round(u, 1),
                    'v': round(v, 1),
                }

        # Si un marcador deja de verse en este frame, desaparece del diccionario y deja de publicarse
        self.ultima_deteccion = detecciones

    def publicar_datos(self):
        for id_num, datos in self.ultima_deteccion.items():
            self.pubs[id_num].publish(String(data=json.dumps(datos)))


def main(args=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', '--camara', default='/camera/image_raw')
    parser.add_argument('-r', '--rectificar', action='store_true')
    parser.add_argument('--offset-frente', type=float, default=0.0)
    cli = parser.parse_args(remove_ros_args(args or sys.argv)[1:])

    rclpy.init(args=args)
    nodo = ArucoDetector(cli.camara, cli.rectificar, cli.offset_frente)
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
