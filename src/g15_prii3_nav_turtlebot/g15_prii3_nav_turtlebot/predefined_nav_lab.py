import math
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped

# Coordenadas Arucos en milímetros 
arucoAI = (600, 1400)     
arucoAD = (2400, 1400)     
ArucoBI = (600, 600)
ArucoBD = (2400, 600)

# Lista con los 4 ArUcos a recorrer
lista_arucos = [arucoAI, arucoAD, ArucoBD, ArucoBI]

class Nav2ActionClient(Node):
    def __init__(self):
        super().__init__('nav2_action_client')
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
            f'Enviando objetivo: X={goal_msg.pose.pose.position.x}m, '
            f'Y={goal_msg.pose.pose.position.y}m, Ángulo={grados}°'
        )

        # Espera a que el servidor de acción esté disponible antes de enviar el objetivo
        self.action_client.wait_for_server()
        
        # Envía el objetivo de navegación al servidor de acción y registra un callback para recibir actualizaciones de progreso
        future = self.action_client.send_goal_async(
            goal_msg, 
            feedback_callback=self.feedback_callback
        )
        return future

    def feedback_callback(self, feedback_msg):
        # Callback para recibir el progreso de la navegación
        feedback = feedback_msg.feedback
        self.get_logger().info(f'Distancia restante: {feedback.distance_remaining:.2f} m')


def main(args=None):
    # Inicializa la comunicación de ROS 2
    rclpy.init(args=args)
    
    # Crea la instancia del nodo cliente
    nav_client = Nav2ActionClient()

    # Bucle for para enviar el robot a cada uno de los ArUcos
    for aruco in lista_arucos:
        # Envía el objetivo al servidor y espera a que sea aceptado
        send_future = nav_client.send_goal(aruco, grados=0.0)
        rclpy.spin_until_future_complete(nav_client, send_future)

        # Espera a que el robot llegue al destino antes de pasar al siguiente ArUco
        goal_handle = send_future.result()
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(nav_client, result_future)

    # Cierra el nodo y finaliza ROS 2 al terminar los 4 puntos
    nav_client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()