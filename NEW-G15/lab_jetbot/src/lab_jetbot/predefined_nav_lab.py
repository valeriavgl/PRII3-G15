import rclpy
from lab_jetbot.nav_struct import Nav2ActionClient

# Coordenadas ArUcos en metros
aruco20 = (0.6, 1.4)     
aruco21 = (2.4, 1.4)     
aruco22 = (0.6, 0.6)
aruco23 = (2.4, 0.6)
centro_tablero = (1.5, 1.0)  # metros

lista_arucos = [aruco20, aruco21, aruco22, aruco23, centro_tablero]


def main(args=None):
    rclpy.init(args=args)
    
    # Instancia el cliente general
    nav_client = Nav2ActionClient('cliente_arucos_fijos')
    nav_client.fijar_pose_inicial_desde_camara(id_robot=57)

    try:
        # Recorre los 4 ArUcos usando el método de la clase general
        for aruco in lista_arucos:
            nav_client.navegar_y_esperar(aruco, grados=0.0)
    except KeyboardInterrupt:
        pass
    finally:
        nav_client.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()