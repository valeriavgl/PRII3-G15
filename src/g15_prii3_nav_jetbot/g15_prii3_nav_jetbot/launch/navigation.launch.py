import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import PushRosNamespace, SetRemap


def generate_launch_description():
    pkg_nav = get_package_share_directory('g15_prii3_nav_jetbot')
    pkg_eurobot = get_package_share_directory('eurobot_gazebo')
    pkg_nav2 = get_package_share_directory('nav2_bringup')

    default_map = os.path.join(pkg_nav, 'maps', 'mapa_f1l3.yaml')
    default_params = os.path.join(pkg_eurobot, 'config', 'nav2_params.yaml')
    nav2_launch = os.path.join(pkg_nav2, 'launch', 'bringup_launch.py')

    map_arg = DeclareLaunchArgument(
        'map',
        default_value=default_map,
        description='Ruta al archivo .yaml del mapa'
    )

    params_arg = DeclareLaunchArgument(
        'params_file',
        default_value=default_params,
        description='Ruta al archivo de parametros de Nav2'
    )

    nav2_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(nav2_launch),
        launch_arguments={
            'use_sim_time': 'False',
            'map': LaunchConfiguration('map'),
            'params_file': LaunchConfiguration('params_file'),
            'autostart': 'True',
        }.items(),
    )

    robot15_group = GroupAction([
        PushRosNamespace('robot15'),
        SetRemap(src='cmd_vel', dst='/robot15/cmd_vel'),
        SetRemap(src='/cmd_vel', dst='/robot15/cmd_vel'),
        nav2_cmd,
    ])

    return LaunchDescription([
        map_arg,
        params_arg,
        robot15_group,
    ])