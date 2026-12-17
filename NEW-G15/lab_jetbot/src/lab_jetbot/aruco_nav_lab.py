import json
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String

# PBI 4.3: navegación guiada por visión (visual servoing basado en imagen, cámara fija).
# Sin Nav2 ni odometría: en cada ciclo se mide en la imagen el error entre el ArUco del
# robot y el objetivo, y se manda cmd_vel para reducirlo.

ID_ROBOT = 57
TOPIC_CMD_VEL = '/robot15/cmd_vel'  # namespace de nuestro robot (G15), como pide el profesor
IDS_OBJETIVO = [20, 21, 22, 23]
RECORRIDO = IDS_OBJETIVO + ['centro']

K_V = 0.001          # m/s por píxel de error
K_W = 1.0            # rad/s por radián de error de rumbo
V_MAX = 0.15         # m/s
W_MAX = 1.0          # rad/s
FACTOR_GIRO = -1.0   # el eje y de la imagen va hacia abajo: invierte el giro (comprobar en el lab)
TOLERANCIA_PX = 40   # error en píxeles para dar el objetivo por alcanzado
ANGULO_AVANCE = 0.5  # rad: con más error de rumbo el robot solo gira, no avanza
TIMEOUT_ROBOT = 0.5  # s sin ver el ArUco del robot -> se para


def normalizar(angulo):
    return (angulo + math.pi) % (2.0 * math.pi) - math.pi


def saturar(valor, limite):
    return max(-limite, min(limite, valor))


class VisualServoing(Node):
    def __init__(self):
        super().__init__('aruco_nav_lab')
        self.pub_cmd = self.create_publisher(Twist, TOPIC_CMD_VEL, 10)

        self.robot = None        # (u, v, yaw) del ArUco del robot en la imagen
        self.t_robot = 0.0       # instante de la última detección del robot
        self.arucos = {}         # id -> (u, v); se guarda la última posición vista
        self.indice = 0          # posición en RECORRIDO
        self.terminado = False

        self.create_subscription(
            String, f'/overhead_camera/aruco_{ID_ROBOT}', self.cb_robot, 10)
        for aruco_id in IDS_OBJETIVO:
            self.create_subscription(
                String, f'/overhead_camera/aruco_{aruco_id}',
                lambda msg, id_actual=aruco_id: self.cb_aruco(msg, id_actual), 10)

        self.create_timer(0.1, self.control)  # 10 Hz
        self.get_logger().info('Visual servoing: esperando a ver los 4 ArUcos y el robot...')

    def cb_robot(self, msg):
        d = json.loads(msg.data)
        self.robot = (float(d['u']), float(d['v']), float(d['yaw']))
        self.t_robot = time.monotonic()

    def cb_aruco(self, msg, aruco_id):
        # Si el robot tapa el ArUco al llegar, se mantiene su última posición conocida
        d = json.loads(msg.data)
        self.arucos[aruco_id] = (float(d['u']), float(d['v']))

    def pixel_objetivo(self, nombre):
        if nombre == 'centro':
            # El centro del tablero es el punto medio de los 4 ArUcos (simétricos respecto a él)
            us = [p[0] for p in self.arucos.values()]
            vs = [p[1] for p in self.arucos.values()]
            return (sum(us) / len(us), sum(vs) / len(vs))
        return self.arucos[nombre]

    def parar(self):
        self.pub_cmd.publish(Twist())

    def control(self):
        if self.terminado:
            return

        # Espera a tener los 4 ArUcos del tablero
        if len(self.arucos) < len(IDS_OBJETIVO):
            return

        # Seguridad: si se pierde el ArUco del robot, se para
        if self.robot is None or time.monotonic() - self.t_robot > TIMEOUT_ROBOT:
            self.parar()
            self.get_logger().warn('ArUco del robot no visible: parado', throttle_duration_sec=2.0)
            return

        nombre = RECORRIDO[self.indice]
        u_obj, v_obj = self.pixel_objetivo(nombre)
        u_rob, v_rob, yaw_rob = self.robot

        # Error visual: vector en píxeles del robot al objetivo
        eu = u_obj - u_rob
        ev = v_obj - v_rob
        distancia = math.hypot(eu, ev)

        if distancia < TOLERANCIA_PX:
            self.parar()
            self.get_logger().info(f'Objetivo {nombre} alcanzado')
            self.indice += 1
            if self.indice >= len(RECORRIDO):
                self.get_logger().info('Recorrido completado')
                self.terminado = True
            return

        # Error de rumbo: ángulo del error menos hacia dónde mira el robot en la imagen
        error_rumbo = normalizar(math.atan2(ev, eu) - yaw_rob)

        cmd = Twist()
        cmd.angular.z = saturar(FACTOR_GIRO * K_W * error_rumbo, W_MAX)
        if abs(error_rumbo) < ANGULO_AVANCE:
            cmd.linear.x = min(V_MAX, K_V * distancia)
        self.pub_cmd.publish(cmd)

        self.get_logger().info(
            f'-> {nombre}: error {distancia:.0f} px, rumbo {math.degrees(error_rumbo):.0f}°',
            throttle_duration_sec=1.0)


def main(args=None):
    rclpy.init(args=args)
    nodo = VisualServoing()
    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.parar()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
