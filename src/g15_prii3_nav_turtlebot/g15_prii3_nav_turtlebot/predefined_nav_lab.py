import rclpy
# Importa la clase general desde el otro archivo (ajusta el nombre de tu paquete si hace falta)
from nav_struct import Nav2ActionClient

# Coordenadas ArUcos en milímetros 
arucoAI = (600, 1400)     
arucoAD = (2400, 1400)     
ArucoBI = (600, 600)
ArucoBD = (2400, 600)

lista_arucos = [arucoAI, arucoAD, ArucoBD, ArucoBI]

def main(args=None):
    rclpy.init(args=args)
    
    # Instancia el cliente general
    nav_client = Nav2ActionClient('cliente_arucos_fijos')

    # Recorre los 4 ArUcos usando el método de la clase general
    for aruco in lista_arucos:
        nav_client.navegar_y_esperar(aruco, grados=0.0)

    nav_client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()