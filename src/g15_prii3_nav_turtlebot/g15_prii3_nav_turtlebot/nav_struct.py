import math
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped

class Nav2ActionClient(Node):
    def __init__(self, nombre_nodo='nav2_action_client'):
        super().__init__(nombre_nodo)
        # Cliente de acción para enviar objetivos de navegación a Nav2
        self.action_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')

    def crear_posicion(self, x_mm, y_mm, grados=0.0):
        # Conversión de milímetros a metros 
        x_m = float(x_mm) / 1000.0
        y_m = float(y_mm) / 1000.0

        # Conversión de grados a radianes para la orientación (yaw)
        yaw = math.radians(grados)

        # Inicia la orientación y coordenadas en formato para ROS 2
        pose = PoseStamped()
        
        # Sistema de referencia X,Y en ROS
        pose.header.frame_id = 'map'
        
        # Marca de tiempo actual del nodo para sincronizar las transformaciones 
        pose.header.stamp = self.get_clock().now().to_msg()

        pose.pose.position.x = x_m
        pose.pose.position.y = y_m
        pose.pose.position.z = 0.0

        # Cuaternión para rotación en el eje Z 
        pose.pose.orientation.x = 0.0
        pose.pose.orientation.y = 0.0
        pose.pose.orientation.z = math.sin(yaw / 2.0)
        pose.pose.orientation.w = math.cos(yaw / 2.0)

        return pose

    def send_goal(self, coords_mm, grados=0.0):
        # Se crea el Goal y se le asigna la Pose convertida a metros
        goal_msg = NavigateToPose.Goal()
        # Crea la posición y la asigna al mensaje de objetivo
        goal_msg.pose = self.crear_posicion(coords_mm[0], coords_mm[1], grados)

        # Mensaje de terminal
        self.get_logger().info(
            f'Surfeando al objetivo: X={goal_msg.pose.pose.position.x}m, '
            f'Y={goal_msg.pose.pose.position.y}m, Ángulo={grados}°'
        )

        # Espera a que el servidor de acción esté disponible antes de enviar el objetivo
        self.action_client.wait_for_server()
        
        # Envía el objetivo de navegación al servidor de acción y registra un callback
        future = self.action_client.send_goal_async(
            goal_msg, 
            feedback_callback=self.feedback_callback
        )
        return future

    def navegar_y_esperar(self, coords_mm, grados=0.0):
        # Envía el objetivo y bloquea hasta que Nav2 lo acepte y el robot llegue
        send_future = self.send_goal(coords_mm, grados)
        rclpy.spin_until_future_complete(self, send_future)

        goal_handle = send_future.result()
        if not goal_handle.accepted:
            self.get_logger().error('Objetivo inalcanzable')
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        return True

    def feedback_callback(self, feedback_msg):
        # Callback para recibir el progreso de la navegación
        feedback = feedback_msg.feedback
        self.get_logger().info(f'Distancia restante: {feedback.distance_remaining:.2f} m')