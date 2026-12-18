import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node

def generate_launch_description():
    modo = LaunchConfiguration('modo')

    pkg_eurobot = get_package_share_directory('eurobot_gazebo')
    gazebo_launch = os.path.join(pkg_eurobot, 'launch', 'eurobot_world.launch.py')
    nav_launch = os.path.join(pkg_eurobot, 'launch', 'navigation.launch.py')
    map_file = os.path.join(pkg_eurobot, 'maps', 'eurobot.yaml')
    params_file = os.path.join(pkg_eurobot, 'config', 'nav2_params.yaml')

    modo_es_odom = IfCondition(PythonExpression(["'", modo, "' == 'autonomous_odom'"]))
    modo_es_visual = IfCondition(PythonExpression(["'", modo, "' == 'visual_servoing'"]))

    # --- MODO autonomous_odom: Gazebo normal -> RViz/Nav2 -> autonomous_odom ---
    gazebo_odom = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch),
        condition=modo_es_odom,
    )

    nav_cmd = TimerAction(
        period=6.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(nav_launch),
                condition=modo_es_odom,
                launch_arguments={
                    'use_sim_time': 'true',
                    'map': map_file,
                    'params_file': params_file,
                    'localization': 'true',
                    'rviz': 'true',
                }.items(),
            )
        ],
    )

    autonomous_odom_node = TimerAction(
        period=16.0,
        actions=[
            Node(
                package='g15_prii3_nav_turtlebot',
                executable='autonomous_odom',
                name='autonomous_odom',
                output='screen',
                parameters=[{'use_sim_time': True}],
                condition=modo_es_odom,
            )
        ],
    )

    # --- MODO visual_servoing: Gazebo (aruco:=57) -> aruco_detector -> visual_servoing ---
    gazebo_visual = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch),
        condition=modo_es_visual,
        launch_arguments={'aruco': '57'}.items(),
    )

    aruco_node = TimerAction(
        period=4.0,
        actions=[
            Node(
                package='g15_prii3_nav_turtlebot',
                executable='aruco_detector',
                name='aruco_detector',
                output='screen',
                arguments=['-c', '/overhead_camera/image_raw'],
                parameters=[{'use_sim_time': True}],
                condition=modo_es_visual,
            )
        ],
    )

    visual_servoing_node = TimerAction(
        period=10.0,
        actions=[
            Node(
                package='g15_prii3_nav_turtlebot',
                executable='visual_servoing',
                name='visual_servoing',
                output='screen',
                parameters=[{'use_sim_time': True}],
                condition=modo_es_visual,
            )
        ],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'modo',
            default_value='autonomous_odom',
            description='Modo: autonomous_odom o visual_servoing',
        ),
        gazebo_odom,
        nav_cmd,
        autonomous_odom_node,
        gazebo_visual,
        aruco_node,
        visual_servoing_node,
    ])