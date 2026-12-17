import math
import cv2 as cv
import cv2.aruco as aruco
import numpy as np
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Image

ROBOT_ID = 57
OBJETIVOS = [20, 21, 22, 23, "CENTRO"]


class VisualServo(Node):
    def __init__(self):
        super().__init__("visual_servo_57")
        self.bridge = CvBridge()
        self.dic = aruco.Dictionary_get(aruco.DICT_4X4_100)
        self.params = aruco.DetectorParameters_create()

        self.pub_cmd = self.create_publisher(Twist, "/cmd_vel", 10)
        self.pub_img = self.create_publisher(Image, "/imagen_vs", 10)
        self.create_subscription(Image, "/overhead_camera/image_raw", self.cb_img, 10)
        self.create_timer(0.05, self.control)

        self.poses = {}   # Guarda la última pose (cx, cy, yaw) vista de cada ID
        self.centro = None
        self.idx = 0

        # En nav2_params.yml: controller_server -> FollowPath -> desired_linear_vel: 0.20
        # y velocity_smoother -> max_velocity: [0.22, 0.0, 1.2].
        # Aquí se deja más bajo (0.12 m/s) como tope conservador sin velocity_smoother.
        self.v_max = 0.08

        # En nav2_params.yml: controller_server -> FollowPath -> rotate_to_heading_angular_vel: 1.0
        # y velocity_smoother -> max_velocity: [..., 1.2].
        # Aquí se acota a 0.6 rad/s para giros suaves en píxeles sin tirones.
        self.w_max = 0.9

        # En nav2_params.yml: controller_server -> general_goal_checker -> xy_goal_tolerance: 0.05 (5 cm).
        # Aquí va en píxeles (25.0 px) como tolerancia de llegada en imagen y para absorber paralaje/oclusión.
        self.umbral_px = 30.0

        # Estos tres no vienen de nav2_params.yml: son propios del lazo visual proporcional en imagen:
        # - giro_signo: corrige el eje Y invertido de la imagen frente a la rotación en el plano (Fase 2).
        # - k_w: ganancia proporcional del error angular en radianes.
        # - k_v: ganancia proporcional de la distancia en píxeles para escalar el avance.
        self.giro_signo = -1.0
        self.k_w = 0.8
        self.k_v = 0.001

    def cb_img(self, msg):
        img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        h, w, _ = img.shape
        if self.centro is None:
            self.centro = (w / 2.0, h / 2.0)

        corners, ids, _ = aruco.detectMarkers(img, self.dic, parameters=self.params)
        if ids is not None:
            for c, mid in zip(corners, ids.flatten()):
                mid = int(mid)
                pts = c[0]
                cx, cy = float(np.mean(pts[:, 0])), float(np.mean(pts[:, 1]))

                # Vector hacia el borde superior del marcador en píxeles
                fx = 0.5 * (pts[0][0] + pts[1][0]) - cx
                fy = 0.5 * (pts[0][1] + pts[1][1]) - cy
                yaw = math.atan2(fy, fx)

                self.poses[mid] = (cx, cy, yaw)

                # Centro del marcador
                cv.circle(img, (int(cx), int(cy)), 5, (0, 255, 0), -1)

                # Flecha de orientación en el robot para validar frente y giro
                if mid == ROBOT_ID:
                    px_frente = int(cx + 35.0 * math.cos(yaw))
                    py_frente = int(cy + 35.0 * math.sin(yaw))
                    cv.arrowedLine(
                        img, (int(cx), int(cy)), (px_frente, py_frente),
                        (0, 0, 255), 2, tipLength=0.3
                    )

        self.pub_img.publish(self.bridge.cv2_to_imgmsg(img, "bgr8"))

    def control(self):
        cmd = Twist()
        if self.idx >= len(OBJETIVOS) or ROBOT_ID not in self.poses:
            self.pub_cmd.publish(cmd)
            return

        actual = OBJETIVOS[self.idx]
        obj = self.centro if actual == "CENTRO" else self.poses.get(actual)
        if obj is None:
            self.pub_cmd.publish(cmd)
            return

        rx, ry, ryaw = self.poses[ROBOT_ID]
        dx, dy = obj[0] - rx, obj[1] - ry
        dist = math.hypot(dx, dy)

        if dist < self.umbral_px:
            self.get_logger().info(f"Llegó a {actual} (error final: {dist:.1f} px)")
            self.idx += 1
            self.pub_cmd.publish(cmd)
            return

        ang_obj = math.atan2(dy, dx)
        err_ang = math.atan2(math.sin(ang_obj - ryaw), math.cos(ang_obj - ryaw))

        cmd.angular.z = max(-self.w_max, min(self.w_max, self.giro_signo * self.k_w * err_ang))

        # Si aún está muy desalineado (~20 deg), frena el avance para orientarse primero
        if abs(err_ang) > 0.35:
            cmd.linear.x = 0.0
        else:
            cmd.linear.x = max(0.0, min(self.v_max, self.k_v * dist * math.cos(err_ang)))

        self.pub_cmd.publish(cmd)


def main():
    rclpy.init()
    nodo = VisualServo()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.pub_cmd.publish(Twist())
    nodo.destroy_node()
    rclpy.shutdown()