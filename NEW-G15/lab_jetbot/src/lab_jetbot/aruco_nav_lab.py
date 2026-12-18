#import json
#import math
#import time
#import rclpy
#from rclpy.node import Node
#from geometry_msgs.msg import Twist
#from std_msgs.msg import String
#
## PBI 4.3: navegación guiada por visión (visual servoing basado en imagen, cámara fija).
## Sin Nav2 ni odometría: en cada ciclo se mide en la imagen el error entre el ArUco del
## robot y el objetivo, y se manda cmd_vel para reducirlo.
#
#ID_ROBOT = 57
#TOPIC_CMD_VEL = '/robot15/cmd_vel'  # namespace de nuestro robot (G15), como pide el profesor
#IDS_OBJETIVO = [20, 21, 22, 23]
#RECORRIDO = IDS_OBJETIVO + ['centro']
#
#K_V = 0.001          # m/s por píxel de error
#K_W = 1.0            # rad/s por radián de error de rumbo
#V_MAX = 0.15         # m/s
#W_MAX = 1.0          # rad/s
#FACTOR_GIRO = -1.0   # el eje y de la imagen va hacia abajo: invierte el giro (comprobar en el lab)
#TOLERANCIA_PX = 40   # error en píxeles para dar el objetivo por alcanzado
#ANGULO_AVANCE = 0.5  # rad: con más error de rumbo el robot solo gira, no avanza
#TIMEOUT_ROBOT = 0.5  # s sin ver el ArUco del robot -> se para
#
#
#def normalizar(angulo):
#    return (angulo + math.pi) % (2.0 * math.pi) - math.pi
#
#
#def saturar(valor, limite):
#    return max(-limite, min(limite, valor))
#
#
#class VisualServoing(Node):
#    def __init__(self):
#        super().__init__('aruco_nav_lab')
#        self.pub_cmd = self.create_publisher(Twist, TOPIC_CMD_VEL, 10)
#
#        self.robot = None        # (u, v, yaw) del ArUco del robot en la imagen
#        self.t_robot = 0.0       # instante de la última detección del robot
#        self.arucos = {}         # id -> (u, v); se guarda la última posición vista
#        self.indice = 0          # posición en RECORRIDO
#        self.terminado = False
#
#        self.create_subscription(
#            String, f'/overhead_camera/aruco_{ID_ROBOT}', self.cb_robot, 10)
#        for aruco_id in IDS_OBJETIVO:
#            self.create_subscription(
#                String, f'/overhead_camera/aruco_{aruco_id}',
#                lambda msg, id_actual=aruco_id: self.cb_aruco(msg, id_actual), 10)
#
#        self.create_timer(0.1, self.control)  # 10 Hz
#        self.get_logger().info('Visual servoing: esperando a ver los 4 ArUcos y el robot...')
#
#    def cb_robot(self, msg):
#        d = json.loads(msg.data)
#        self.robot = (float(d['u']), float(d['v']), float(d['yaw']))
#        self.t_robot = time.monotonic()
#
#    def cb_aruco(self, msg, aruco_id):
#        # Si el robot tapa el ArUco al llegar, se mantiene su última posición conocida
#        d = json.loads(msg.data)
#        self.arucos[aruco_id] = (float(d['u']), float(d['v']))
#
#    def pixel_objetivo(self, nombre):
#        if nombre == 'centro':
#            # El centro del tablero es el punto medio de los 4 ArUcos (simétricos respecto a él)
#            us = [p[0] for p in self.arucos.values()]
#            vs = [p[1] for p in self.arucos.values()]
#            return (sum(us) / len(us), sum(vs) / len(vs))
#        return self.arucos[nombre]
#
#    def parar(self):
#        self.pub_cmd.publish(Twist())
#
#    def control(self):
#        if self.terminado:
#            return
#
#        # Espera a tener los 4 ArUcos del tablero
#        if len(self.arucos) < len(IDS_OBJETIVO):
#            return
#
#        # Seguridad: si se pierde el ArUco del robot, se para
#        if self.robot is None or time.monotonic() - self.t_robot > TIMEOUT_ROBOT:
#            self.parar()
#            self.get_logger().warn('ArUco del robot no visible: parado', throttle_duration_sec=2.0)
#            return
#
#        nombre = RECORRIDO[self.indice]
#        u_obj, v_obj = self.pixel_objetivo(nombre)
#        u_rob, v_rob, yaw_rob = self.robot
#
#        # Error visual: vector en píxeles del robot al objetivo
#        eu = u_obj - u_rob
#        ev = v_obj - v_rob
#        distancia = math.hypot(eu, ev)
#
#        if distancia < TOLERANCIA_PX:
#            self.parar()
#            self.get_logger().info(f'Objetivo {nombre} alcanzado')
#            self.indice += 1
#            if self.indice >= len(RECORRIDO):
#                self.get_logger().info('Recorrido completado')
#                self.terminado = True
#            return
#
#        # Error de rumbo: ángulo del error menos hacia dónde mira el robot en la imagen
#        error_rumbo = normalizar(math.atan2(ev, eu) - yaw_rob)
#
#        cmd = Twist()
#        cmd.angular.z = saturar(FACTOR_GIRO * K_W * error_rumbo, W_MAX)
#        if abs(error_rumbo) < ANGULO_AVANCE:
#            cmd.linear.x = min(V_MAX, K_V * distancia)
#        self.pub_cmd.publish(cmd)
#
#        self.get_logger().info(
#            f'-> {nombre}: error {distancia:.0f} px, rumbo {math.degrees(error_rumbo):.0f}°',
#            throttle_duration_sec=1.0)
#
#
#def main(args=None):
#    rclpy.init(args=args)
#    nodo = VisualServoing()
#    try:
#        while rclpy.ok() and not nodo.terminado:
#            rclpy.spin_once(nodo, timeout_sec=0.1)
#    except KeyboardInterrupt:
#        pass
#    finally:
#        nodo.parar()
#        nodo.destroy_node()
#        if rclpy.ok():
#            rclpy.shutdown()
#
#
#if __name__ == '__main__':
#    main()
#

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
        self.params = aruco.DetectorParameters_create()
        self.obs = {}                        # id -> (cx, cy, yaw, instante)
        self.home = None                     # píxel de partida = centro del tablero
        self.ruta = OBJETIVOS + ['centro']
        self.i = 0

        self.pub_cmd = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(Image, '/overhead_camera/image_raw', self.cb_img, 10)
        self.create_timer(0.05, self.control)

    def cb_img(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        corners, ids, _ = aruco.detectMarkers(img, self.dic, parameters=self.params)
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