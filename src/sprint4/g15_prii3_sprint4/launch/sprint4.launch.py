"""Sprint 4 (G15): un solo launch para simulación y robot físico.

    ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim    modo:=odom
    ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim    modo:=vision
    ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=odom
    ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=vision

entorno:=sim     Gazebo (eurobot_gazebo), sin namespace, use_sim_time = true.
entorno:=fisico  JetBot real, todo bajo /robot15 (regla del profesor), reloj real.
modo:=odom       PBI 4.2: Nav2 + mapa + odometría -> nodo autonomous_odom.
modo:=vision     PBI 4.3: visual servoing con la cámara cenital -> nodo visual_servoing.

Los nodos (.py) son los mismos en los dos entornos: lo que cambia es solo cómo se lanzan.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, GroupAction, IncludeLaunchDescription,
                            OpaqueFunction, TimerAction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace

PAQUETE = 'g15_prii3_sprint4'
NAMESPACE = 'robot15'


def incluir(ruta, argumentos=None):
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(ruta),
        launch_arguments=(argumentos or {}).items(),
    )


def nodo(ejecutable, **opciones):
    return Node(package=PAQUETE, executable=ejecutable, name=ejecutable,
                output='screen', **opciones)


# ----------------------------------------------------------------------------- simulación
def simulacion(modo, detector):
    eurobot = get_package_share_directory('eurobot_gazebo')
    gazebo = os.path.join(eurobot, 'launch', 'eurobot_world.launch.py')
    sim_time = [{'use_sim_time': True}]

    if modo == 'odom':
        # Gazebo -> (6 s) Nav2 + mapa + RViz -> (16 s) autonomous_odom
        return [
            incluir(gazebo),
            TimerAction(period=6.0, actions=[incluir(
                os.path.join(eurobot, 'launch', 'navigation.launch.py'), {
                    'use_sim_time': 'true',
                    'map': os.path.join(eurobot, 'maps', 'eurobot.yaml'),
                    'params_file': os.path.join(eurobot, 'config', 'nav2_params.yaml'),
                    'localization': 'true',
                    'rviz': 'true',
                })]),
            TimerAction(period=16.0, actions=[nodo('autonomous_odom', parameters=sim_time)]),
        ]

    # modo vision: Gazebo con el ArUco 57 encima del robot -> (10 s) visual_servoing
    acciones = [
        incluir(gazebo, {'aruco': '57'}),
        TimerAction(period=10.0, actions=[nodo('visual_servoing', parameters=sim_time)]),
    ]
    if detector:
        # PBI 4.1 (opcional): publica /overhead_camera/aruco_<ID>; visual_servoing no lo necesita
        acciones.append(TimerAction(period=4.0, actions=[nodo(
            'aruco_detector', arguments=['-c', '/overhead_camera/image_raw'],
            parameters=sim_time)]))
    return acciones


# ----------------------------------------------------------------------------- robot físico
def fisico(modo, context):
    pkg = get_package_share_directory(PAQUETE)
    nav2_bringup = get_package_share_directory('nav2_bringup')

    # Driver del JetBot + EKF (/robot15/odom) + TF fijas, ya con namespace
    driver = incluir(os.path.join(pkg, 'launch', 'jetbot15.launch.py'))

    if modo == 'odom':
        x, y, yaw = (LaunchConfiguration(a).perform(context) for a in ('x', 'y', 'yaw'))
        return [driver, GroupAction([
            PushRosNamespace(NAMESPACE),

            # Mapa del tablero (/robot15/map)
            Node(package='nav2_map_server', executable='map_server', name='map_server',
                 output='screen',
                 parameters=[{'yaml_filename': os.path.join(pkg, 'maps', 'eurobot.yaml')}]),
            Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                 name='lifecycle_manager_map', output='screen',
                 parameters=[{'autostart': True, 'node_names': ['map_server']}]),

            # map -> odom fija en la posición inicial del robot (sin AMCL)
            Node(package='tf2_ros', executable='static_transform_publisher',
                 name='map_to_odom', output='screen',
                 arguments=['--x', x, '--y', y, '--yaw', yaw,
                            '--frame-id', 'map', '--child-frame-id', 'odom'],
                 remappings=[('/tf', 'tf'), ('/tf_static', 'tf_static')]),

            # Nav2 (/robot15/navigate_to_pose)
            incluir(os.path.join(nav2_bringup, 'launch', 'navigation_launch.py'), {
                'namespace': NAMESPACE,
                'use_sim_time': 'false',
                'params_file': os.path.join(pkg, 'config', 'nav2_odom_params.yaml'),
                'autostart': 'true',
            }),

            # PBI 4.2, cuando Nav2 ya está activo
            TimerAction(period=15.0, actions=[nodo('autonomous_odom')]),
        ])]

    # modo vision: visual_servoing dentro de /robot15. El nodo publica en '/cmd_vel' y lee
    # '/overhead_camera/image_raw' (nombres absolutos): se redirigen aquí, sin tocar el código.
    camara = LaunchConfiguration('camara').perform(context)
    return [driver, GroupAction([
        PushRosNamespace(NAMESPACE),
        nodo('visual_servoing', remappings=[
            ('/cmd_vel', f'/{NAMESPACE}/cmd_vel'),
            ('/overhead_camera/image_raw', camara),
        ]),
    ])]


def lanzar(context):
    entorno = LaunchConfiguration('entorno').perform(context)
    modo = LaunchConfiguration('modo').perform(context)
    detector = LaunchConfiguration('detector').perform(context) == 'true'
    print(f'[sprint4] entorno={entorno} modo={modo}')
    if entorno == 'sim':
        return simulacion(modo, detector)
    return fisico(modo, context)


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('entorno', default_value='sim', choices=['sim', 'fisico'],
                              description='sim (Gazebo) o fisico (JetBot, /robot15)'),
        DeclareLaunchArgument('modo', default_value='odom', choices=['odom', 'vision'],
                              description='odom (PBI 4.2, Nav2) o vision (PBI 4.3)'),
        # Solo físico + odom: pose inicial del robot en el tablero (TF map -> odom)
        DeclareLaunchArgument('x', default_value='1.5', description='Pose inicial X (m)'),
        DeclareLaunchArgument('y', default_value='1.0', description='Pose inicial Y (m)'),
        DeclareLaunchArgument('yaw', default_value='0.0', description='Pose inicial yaw (rad)'),
        # Solo físico + vision: topic de imagen de la cámara cenital del lab
        DeclareLaunchArgument('camara', default_value='/overhead_camera/image_raw',
                              description='Topic de imagen de la cámara cenital'),
        # Solo sim + vision: lanzar también aruco_detector (PBI 4.1)
        DeclareLaunchArgument('detector', default_value='false', choices=['true', 'false'],
                              description='Lanzar aruco_detector en simulación'),
        OpaqueFunction(function=lanzar),
    ])
