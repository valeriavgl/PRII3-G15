import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    modo_arg = DeclareLaunchArgument(
        'modo',
        default_value='autonomous_odom',
        description='Modo de navegacion: autonomous_odom o visual_servoing',
    )
    modo = LaunchConfiguration('modo')

    pkg_nav = get_package_share_directory('g15_prii3_nav_turtlebot')
    pkg_eurobot_gazebo = get_package_share_directory('eurobot_gazebo')

    gazebo_launch = os.path.join(pkg_eurobot_gazebo, 'launch', 'eurobot_world.launch.py')
    nav_launch = os.path.join(pkg_eurobot_gazebo, 'launch', 'navigation.launch.py')
    map_file = os.path.join(pkg_nav, 'maps', 'eurobot.yaml')

    # Siempre se abre gazebo, pero la navegación y los nodos dependen del modo seleccionado
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch)
    )

    # Solo en autonomous_odom: navegacion/RViz (navigation.launch.py) y autonomous_odom
    nav_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(nav_launch),
        condition=IfCondition(PythonExpression(["'", modo, "' == 'autonomous_odom'"])),
        launch_arguments={
            'use_sim_time': 'True',
            'map': map_file,
        }.items(),
    )

    autonomous_odom_node = Node(
        package='g15_prii3_nav_turtlebot',
        executable='autonomous_odom',
        name='autonomous_odom',
        output='screen',
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(PythonExpression(["'", modo, "' == 'autonomous_odom'"])),
    )

    # Solo en visual_servoing: aruco_detector y visual_servoing
    aruco_node = Node(
        package='g15_prii3_nav_turtlebot',
        executable='aruco_detector',
        name='aruco_detector',
        output='screen',
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(PythonExpression(["'", modo, "' == 'visual_servoing'"])),
    )

    visual_servoing_node = Node(
        package='g15_prii3_nav_turtlebot',
        executable='visual_servoing',
        name='visual_servoing',
        output='screen',
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(PythonExpression(["'", modo, "' == 'visual_servoing'"])),
    )

    return LaunchDescription([
        modo_arg,
        gazebo,
        nav_cmd,
        autonomous_odom_node,
        aruco_node,
        visual_servoing_node,
    ])