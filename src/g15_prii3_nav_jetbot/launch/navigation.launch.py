import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace, SetRemap


def generate_launch_description():
    pkg_eurobot = get_package_share_directory('eurobot_gazebo')
    eurobot_nav_launch = os.path.join(pkg_eurobot, 'launch', 'navigation.launch.py')

    # Cambia a 'aruco_nav_lab' si quieres lanzar directamente el PBI 4.3
    modo_arg = DeclareLaunchArgument(
        'nodo_nav',
        default_value='predefined_nav_lab',
        description='Ejecutable de navegacion: predefined_nav_lab (PBI 4.2) o aruco_nav_lab (PBI 4.3)'
    )

    rviz_arg = DeclareLaunchArgument(
        'rviz',
        default_value='false',
        description='Activar o desactivar RViz en la Jetson'
    )

    eurobot_nav = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(eurobot_nav_launch),
        launch_arguments={
            'use_sim_time': 'false',
            'localization': 'true',
            'rviz': LaunchConfiguration('rviz'),
        }.items(),
    )

    nav_node = Node(
        package='g15_prii3_nav_jetbot',
        executable=LaunchConfiguration('nodo_nav'),
        name='navegacion_g15',
        output='screen',
    )

    return LaunchDescription([
        modo_arg,
        rviz_arg,
        GroupAction([
            PushRosNamespace('robot15'),
            SetRemap(src='cmd_vel', dst='/robot15/cmd_vel'),
            SetRemap(src='/cmd_vel', dst='/robot15/cmd_vel'),
            eurobot_nav,
            nav_node,
        ]),
    ])