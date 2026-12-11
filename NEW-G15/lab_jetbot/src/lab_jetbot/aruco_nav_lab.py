import json
import rclpy
from std_msgs.msg import String
from lab_jetbot.nav_struct import Nav2ActionClient

IDS_VALIDOS = [20, 21, 22, 23]
CENTRO_TABLERO = (1.5, 1.0)


def main(args=None):
    rclpy.init(args=args)

    nav_client = Nav2ActionClient('cliente_arucos_topico')
    nav_client.fijar_pose_inicial_desde_camara(id_robot=57)
    coordenadas_arucos = {}

    def arucos_callback(msg, aruco_id):
        try:
            datos = json.loads(msg.data)
            coordenadas_arucos[aruco_id] = (float(datos['x']), float(datos['y']))
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            nav_client.get_logger().warn(f'Error JSON en ArUco {aruco_id}: {e}')

    for aruco_id in IDS_VALIDOS:
        nav_client.create_subscription(
            String,
            f'/overhead_camera/aruco_{aruco_id}',
            lambda msg, id_actual=aruco_id: arucos_callback(msg, id_actual),
            10
        )

    nav_client.get_logger().info('Esperando coordenadas de los 4 ArUcos...')
    while rclpy.ok() and len(coordenadas_arucos) < len(IDS_VALIDOS):
        rclpy.spin_once(nav_client, timeout_sec=0.1)

    try:
        for aruco_id in IDS_VALIDOS:
            rclpy.spin_once(nav_client, timeout_sec=0.05)
            nav_client.navegar_y_esperar(coordenadas_arucos[aruco_id], grados=0.0)

        nav_client.navegar_y_esperar(CENTRO_TABLERO, grados=0.0)
    except KeyboardInterrupt:
        pass
    finally:
        nav_client.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
