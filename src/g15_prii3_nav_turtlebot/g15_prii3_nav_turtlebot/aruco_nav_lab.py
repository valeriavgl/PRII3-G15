import rclpy
from geometry_msgs.msg import PoseStamped
from g15_prii3_nav_turtlebot.nav_struct import Nav2ActionClient

IDS_VALIDOS = [20, 21, 22, 23] 
CENTRO_TABLERO = (1.5, 1.0) 

#sprint 4
def main(args=None):
    rclpy.init(args=args)
    
    # Instancia el cliente general
    nav_client = Nav2ActionClient('cliente_arucos_topico')
    coordenadas_arucos = {}

    # Callback para guardar las coordenadas de cada tópico en metros
    def arucos_callback(msg, aruco_id):
        if aruco_id not in coordenadas_arucos:
            coordenadas_arucos[aruco_id] = (msg.pose.position.x, msg.pose.position.y)
            nav_client.get_logger().info(
                f'Recibido ArUco {aruco_id}: X={msg.pose.position.x:.2f}m, Y={msg.pose.position.y:.2f}m'
            )

    # Suscripción a los 4 tópicos globales de la cámara cenital (/overhead_camera/aruco_20..23)
    for aruco_id in IDS_VALIDOS:
        nav_client.create_subscription(
            PoseStamped,
            f'/overhead_camera/aruco_{aruco_id}',
            lambda msg, id_actual=aruco_id: arucos_callback(msg, id_actual),
            10
        )

    # Espera a recibir los datos de los 4 ArUcos
    nav_client.get_logger().info('Esperando coordenadas de los 4 ArUcos...')
    while rclpy.ok() and len(coordenadas_arucos) < len(IDS_VALIDOS):
        rclpy.spin_once(nav_client)

    # Recorre los 4 ArUcos recibidos en orden usando la clase general
    for aruco_id in IDS_VALIDOS:
        nav_client.navegar_y_esperar(coordenadas_arucos[aruco_id], grados=0.0, aruco_id=aruco_id)

    # Devuelve el robot al centro del tablero al finalizar (PBI 4.3)
    nav_client.navegar_y_esperar(CENTRO_TABLERO, grados=0.0)

    nav_client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
