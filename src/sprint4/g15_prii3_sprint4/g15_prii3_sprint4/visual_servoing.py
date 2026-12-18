import math
import time

import cv2 as cv
import cv2.aruco as aruco
import numpy as np
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Image

ROBOT_ID = 57
OBJETIVOS = [20, 21, 22, 23]
FACTOR_GIRO = -1.0   # el giro en la imagen tiene signo contrario al del mundo
K_W, W_MAX = 0.8, 0.9
K_V, V_MAX = 0.001, 0.08
LLEGADA_PX = 30.0    # umbral de llegada
PARALAJE_PX = 62.0   # si el objetivo está tapado, se acepta llegada a esta distancia
UMBRAL_ANG = 0.35    # rad: por encima solo gira, sin avanzar
TIMEOUT = 0.5        # s: una observación más vieja se considera perdida


class VisualServo(Node):
    def __init__(self):
        super().__init__('visual_servo')
        self.bridge = CvBridge()
        self.dic = aruco.getPredefinedDictionary(aruco.DICT_4X4_100)
        if hasattr(aruco, 'ArucoDetector'):          # OpenCV 4.7 o superior (PC y robot)
            detector = aruco.ArucoDetector(self.dic, aruco.DetectorParameters())
            self.detectar = detector.detectMarkers
        else:                                        # OpenCV 4.5 (Ubuntu 22.04)
            params = aruco.DetectorParameters_create()
            self.detectar = lambda img: aruco.detectMarkers(img, self.dic, parameters=params)
        self.obs = {}                        # id -> (cx, cy, yaw, instante)
        self.home = None                     # píxel de partida = centro del tablero
        self.ruta = OBJETIVOS + ['centro']
        self.i = 0

        self.pub_cmd = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(Image, '/overhead_camera/image_raw', self.cb_img, 10)
        self.create_timer(0.05, self.control)

    def cb_img(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        corners, ids, _ = self.detectar(img)
        ahora = time.monotonic()

        for c, marker_id in zip(corners, ids.flatten() if ids is not None else []):
            p = c[0]
            cx, cy = p.mean(axis=0)
            # Frente = contrario al eje x del marcador (lado 1-2 -> lado 0-3)
            f = (p[0] + p[3] - p[1] - p[2]) / 2
            yaw = math.atan2(f[1], f[0])
            self.obs[int(marker_id)] = (cx, cy, yaw, ahora)

            cv.circle(img, (int(cx), int(cy)), 5, (0, 255, 0), -1)
            cv.putText(img, str(marker_id), (int(cx) + 8, int(cy) - 8),
                       cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            if marker_id == ROBOT_ID:
                punta = (int(cx + 45 * math.cos(yaw)), int(cy + 45 * math.sin(yaw)))
                cv.arrowedLine(img, (int(cx), int(cy)), punta, (0, 0, 255), 2, tipLength=0.3)

    def control(self):
        ahora = time.monotonic()
        robot = self.obs.get(ROBOT_ID)
        if self.i >= len(self.ruta) or robot is None or ahora - robot[3] > TIMEOUT:
            self.pub_cmd.publish(Twist())
            return

        if self.home is None:
            self.home = robot[:2]

        nombre = self.ruta[self.i]
        if nombre == 'centro':
            destino, visible = self.home, True
        else:
            o = self.obs.get(nombre)
            if o is None:
                self.pub_cmd.publish(Twist())
                return
            destino, visible = o[:2], ahora - o[3] <= TIMEOUT

        dx, dy = destino[0] - robot[0], destino[1] - robot[1]
        dist = math.hypot(dx, dy)

        if dist <= LLEGADA_PX or (not visible and dist <= PARALAJE_PX):
            self.get_logger().info(f'Llegó a {nombre} (error {dist:.1f} px)')
            self.i += 1
            self.pub_cmd.publish(Twist())
            if self.i >= len(self.ruta):
                self.get_logger().info('Ruta completa: de vuelta en el centro')
            return

        err = math.atan2(math.sin(math.atan2(dy, dx) - robot[2]),
                         math.cos(math.atan2(dy, dx) - robot[2]))
        cmd = Twist()
        cmd.angular.z = float(np.clip(FACTOR_GIRO * K_W * err, -W_MAX, W_MAX))
        if abs(err) <= UMBRAL_ANG:
            cmd.linear.x = min(V_MAX, K_V * dist)
        self.pub_cmd.publish(cmd)
        self.get_logger().info(
            f'{nombre}: error {dist:.0f} px, rumbo {math.degrees(err):.0f} deg',
            throttle_duration_sec=1.0)

def main(args=None):
    rclpy.init(args=args)
    nodo = VisualServo()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.pub_cmd.publish(Twist())
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()