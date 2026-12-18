import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, GroupAction, IncludeLaunchDescription,
                            TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace

# Todo el robot dentro del namespace del grupo: /robot15/cmd_vel, /robot15/tf,
# /robot15/navigate_to_pose...
NAMESPACE = 'robot15'
# Segundos que se espera a que Nav2 esté activo antes de lanzar predefined_nav_lab
ESPERA_NAV2 = 15.0


def generate_launch_description():
    pkg = get_package_share_directory('lab_jetbot')
    nav2_bringup = get_package_share_directory('nav2_bringup')
    use_sim_time = LaunchConfiguration('use_sim_time')

    return LaunchDescription([
        DeclareLaunchArgument('x', default_value='1.5',
                              description='Pose inicial X en el tablero (m)'),
        DeclareLaunchArgument('y', default_value='1.0',
                              description='Pose inicial Y en el tablero (m)'),
        DeclareLaunchArgument('yaw', default_value='0.0',
                              description='Orientacion inicial Yaw (rad)'),
        DeclareLaunchArgument('map', default_value=os.path.join(pkg, 'maps', 'eurobot.yaml'),
                              description='Mapa del tablero Eurobot'),
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(pkg, 'config', 'nav2_odom_params.yaml'),
                              description='Parametros de Nav2'),
        DeclareLaunchArgument('bringup', default_value='true',
                              description='Arrancar driver fisico del JetBot y EKF'),
        DeclareLaunchArgument('autostart', default_value='true',
                              description='Activar nodos de Nav2 automaticamente'),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('predefined', default_value='true',
                              description='Lanzar predefined_nav_lab (PBI 4.2)'),

        # Driver fisico del JetBot, EKF (/robot15/odom) y TF fijas, ya con namespace
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(pkg, 'launch', 'jetbot15.launch.py')),
            launch_arguments={'aruco_nav': 'false'}.items(),   # aquí no: es el PBI 4.3
            condition=IfCondition(LaunchConfiguration('bringup')),
        ),

        GroupAction([
            PushRosNamespace(NAMESPACE),

            # Servidor del mapa (/robot15/map)
            Node(
                package='nav2_map_server', executable='map_server', name='map_server',
                output='screen',
                parameters=[{'yaml_filename': LaunchConfiguration('map'),
                             'use_sim_time': use_sim_time}],
            ),
            Node(
                package='nav2_lifecycle_manager', executable='lifecycle_manager',
                name='lifecycle_manager_map', output='screen',
                parameters=[{'use_sim_time': use_sim_time,
                             'autostart': LaunchConfiguration('autostart'),
                             'node_names': ['map_server']}],
            ),

            # Transformada fija map -> odom en la posicion inicial del robot (/robot15/tf_static)
            Node(
                package='tf2_ros', executable='static_transform_publisher',
                name='map_to_odom', output='screen',
                arguments=['--x', LaunchConfiguration('x'), '--y', LaunchConfiguration('y'),
                           '--yaw', LaunchConfiguration('yaw'),
                           '--frame-id', 'map', '--child-frame-id', 'odom'],
                parameters=[{'use_sim_time': use_sim_time}],
                remappings=[('/tf', 'tf'), ('/tf_static', 'tf_static')],
            ),

            # Navegacion Nav2 (namespace tambien para que lea bien el fichero de parametros)
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(nav2_bringup, 'launch', 'navigation_launch.py')),
                launch_arguments={
                    'namespace': NAMESPACE,
                    'use_sim_time': use_sim_time,
                    'params_file': LaunchConfiguration('params_file'),
                    'autostart': LaunchConfiguration('autostart'),
                }.items(),
            ),

            # PBI 4.2: recorrido por odometría, cuando Nav2 ya está activo
            TimerAction(
                period=ESPERA_NAV2,
                actions=[Node(
                    package='lab_jetbot', executable='predefined_nav_lab',
                    name='predefined_nav_lab', output='screen',
                )],
                condition=IfCondition(LaunchConfiguration('predefined')),
            ),
        ]),
    ])

