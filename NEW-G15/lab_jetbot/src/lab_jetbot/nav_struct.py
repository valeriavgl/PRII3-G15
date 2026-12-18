import json
import math
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from std_msgs.msg import String


class Nav2ActionClient(Node):
    def __init__(self, nombre_nodo='nav2_action_client', action_name='/robot15/navigate_to_pose'):
        super().__init__(nombre_nodo)
        self.action_client = ActionClient(self, NavigateToPose, action_name)
        self.pub_initialpose = self.create_publisher(PoseWithCovarianceStamped, '/initialpose', 10)
        self.pose_camara_robot = None

    def fijar_pose_inicial_desde_camara(self, id_robot=57):
        sub = self.create_subscription(
            String,
            f'/overhead_camera/aruco_{id_robot}',
            self._cb_pose_robot,
            10
        )
        self.get_logger().info(f'Leyendo pose inicial del robot (ArUco {id_robot}) desde cámara cenital...')
        while rclpy.ok() and self.pose_camara_robot is None:
            rclpy.spin_once(self, timeout_sec=0.1)

        x, y, yaw = self.pose_camara_robot
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = 'map'
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.pose.position.x = x
        msg.pose.pose.position.y = y
        msg.pose.pose.orientation.z = math.sin(yaw / 2.0)
        msg.pose.pose.orientation.w = math.cos(yaw / 2.0)

        # Publica varias veces para asegurar que Nav2/AMCL recibe la pose inicial
        for _ in range(3):
            self.pub_initialpose.publish(msg)
            time.sleep(0.2)

        self.destroy_subscription(sub)
        self.get_logger().info(f'Pose inicial fijada en mapa: X={x:.2f}m, Y={y:.2f}m, Yaw={math.degrees(yaw):.1f}°')

    def _cb_pose_robot(self, msg):
        datos = json.loads(msg.data)
        self.pose_camara_robot = (float(datos['x']), float(datos['y']), float(datos['yaw']))

    def crear_posicion(self, x, y, grados=0.0):
        yaw = math.radians(grados)

        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()

        pose.pose.position.x = float(x)
        pose.pose.position.y = float(y)
        pose.pose.position.z = 0.0

        pose.pose.orientation.x = 0.0
        pose.pose.orientation.y = 0.0
        pose.pose.orientation.z = math.sin(yaw / 2.0)
        pose.pose.orientation.w = math.cos(yaw / 2.0)
        return pose

    def send_goal(self, coords, grados=0.0):
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = self.crear_posicion(coords[0], coords[1], grados)

        self.get_logger().info(
            f'Surfeando al objetivo: X={goal_msg.pose.pose.position.x:.2f}m, '
            f'Y={goal_msg.pose.pose.position.y:.2f}m, Ángulo={grados}°'
        )

        self.action_client.wait_for_server()

        future = self.action_client.send_goal_async(
            goal_msg,
            feedback_callback=self.feedback_callback
        )
        return future

    def navegar_y_esperar(self, coords, grados=0.0):
        send_future = self.send_goal(coords, grados)
        rclpy.spin_until_future_complete(self, send_future)

        goal_handle = send_future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error('Objetivo inalcanzable o rechazado')
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)

        status = result_future.result().status
        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info('Objetivo alcanzado')
            return True
        else:
            self.get_logger().error(f'Fallo al alcanzar el objetivo (estado: {status})')
            return False

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        self.get_logger().info(
            f'Distancia restante: {feedback.distance_remaining:.2f} m',
            throttle_duration_sec=1.5
        )