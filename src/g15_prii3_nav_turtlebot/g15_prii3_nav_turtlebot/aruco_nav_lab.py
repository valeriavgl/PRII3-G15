import rclpy
from geometry_msgs.msg import PoseArray
# Importa la misma clase general
from nav_struct import Nav2ActionClient

def main(args=None):
    rclpy.init(args=args)
    
    # Instancia el cliente general
    nav_client = Nav2ActionClient('cliente_arucos_topico')
    
    lista_arucos = []
    datos_recibidos = False

    # Callback  para guardar las coordenadas del tópico
    def arucos_callback(msg):
        nonlocal datos_recibidos
        if not datos_recibidos:
            for pose in msg.poses:
                lista_arucos.append((pose.position.x, pose.position.y))
            datos_recibidos = True
            nav_client.get_logger().info(f'Recibidos {len(lista_arucos)} ArUcos del tópico.')

    # Añade la suscripción sobre el nodo que detectar Arucos 
    nav_client.create_subscription(
        PoseArray,
        '/arucos',
        arucos_callback,
        10
    )

    # Espera a recibir los datos del tópico
    nav_client.get_logger().info('Esperando coordenadas...')
    while rclpy.ok() and not datos_recibidos:
        rclpy.spin_once(nav_client)

    # Recorre los ArUcos recibidos usando la clase general
    for aruco in lista_arucos:
        nav_client.navegar_y_esperar(aruco, grados=0.0)

    nav_client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()