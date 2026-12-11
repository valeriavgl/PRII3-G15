import math
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped


class Nav2ActionClient(Node):
    def __init__(self, nombre_nodo='nav2_action_client', action_name='/robot15/navigate_to_pose'):
        super().__init__(nombre_nodo)
        self.action_client = ActionClient(self, NavigateToPose, action_name)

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
            f'Surfeando al objetivo: X={goal_msg.pose.pose.position.x}m, '
            f'Y={goal_msg.pose.pose.position.y}m, Ángulo={grados}°'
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
        return True

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        self.get_logger().info(f'Distancia restante: {feedback.distance_remaining:.2f} m')