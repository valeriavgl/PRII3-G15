"""Driver del JetBot dentro del namespace del grupo (/robot15/...).

Mismos nodos y parámetros que jetbot_pro_ros2/launch/jetbot.py (driver, EKF y TF fijas),
pero con todos los topics bajo /robot15 para no interferir con otros robots:
/robot15/cmd_vel, /robot15/odom, /robot15/tf...
No se lanzan la cámara del robot ni el lidar: no se usan en el PBI 4.

PBI 4.3 (driver + navegación guiada por visión):
    ros2 launch lab_jetbot jetbot15.launch.py
Solo el driver (lo usa nav2_odom.launch.py):
    ros2 launch lab_jetbot jetbot15.launch.py aruco_nav:=false
"""
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace

NAMESPACE = 'robot15'

# Los nombres que empiezan por '/' no reciben el namespace: se pasan a relativos.
REMAPS = [('/tf', 'tf'), ('/tf_static', 'tf_static'),
          ('/cmd_vel', 'cmd_vel'), ('/wheel/odometry', 'wheel/odometry'),
          ('/imu/data', 'imu/data')]


def calibracion_robot():
    # Misma calibración que jetbot.py (config/robots/$JETBOT_ROBOT.yaml). Se lee como dict
    # porque el yaml usa la clave 'jetbot' sin namespace y dentro de robot15 no se aplicaría.
    robots = os.path.join(get_package_share_directory('jetbot_pro_ros2'), 'config', 'robots')
    path = os.path.join(robots, f"{os.environ.get('JETBOT_ROBOT') or 'default'}.yaml")
    if not os.path.isfile(path):
        path = os.path.join(robots, 'default.yaml')
    print(f'[jetbot15] Calibración: {path}')
    with open(path) as f:
        return yaml.safe_load(f)['jetbot']['ros__parameters']


def tf_fija(nombre, z, padre, hijo):
    return Node(
        package='tf2_ros', executable='static_transform_publisher', name=nombre,
        arguments=['--z', z, '--frame-id', padre, '--child-frame-id', hijo],
        remappings=REMAPS,
    )


def generate_launch_description():
    return LaunchDescription([
      DeclareLaunchArgument('aruco_nav', default_value='true',
                            description='Lanzar aruco_nav_lab (PBI 4.3)'),
      GroupAction([
        PushRosNamespace(NAMESPACE),

        # PBI 4.3: navegación guiada por la cámara cenital (publica /robot15/cmd_vel)
        Node(
            package='lab_jetbot', executable='aruco_nav_lab', name='aruco_nav_lab',
            output='screen',
            condition=IfCondition(LaunchConfiguration('aruco_nav')),
        ),

        Node(
            package='jetbot_pro_ros2', executable='jetbot', name='jetbot',
            parameters=[{
                'serial_port': '/dev/ttyACM0',
                'odom_from_encoders': True,
                'cmd_vel_timeout': 0.5,          # sin cmd_vel en 0,5 s el robot se para
                'publish_odom_transform': False,
                'gyro_z_covariance': 1e-4,
            }, calibracion_robot()],
            remappings=REMAPS,
            output='screen',
        ),

        Node(
            package='robot_localization', executable='ekf_node', name='ekf_filter_node',
            output='screen',
            remappings=REMAPS + [('odometry/filtered', 'odom')],
            parameters=[{
                'frequency': 30.0,
                'sensor_timeout': 0.1,
                'two_d_mode': True,
                'transform_time_offset': 0.0,
                'transform_timeout': 0.1,
                'print_diagnostics': True,
                'debug': False,
                'map_frame': 'map',
                'odom_frame': 'odom',
                'base_link_frame': 'base_footprint',
                'world_frame': 'odom',
                'publish_tf': True,
                'use_control': False,
                # Topics relativos: dentro del namespace (/robot15/wheel/odometry...)
                'odom0': 'wheel/odometry',
                'odom0_config': [False, False, False,
                                 False, False, False,
                                 True, True, False,
                                 False, False, True,
                                 False, False, False],
                'odom0_queue_size': 10,
                'odom0_nodelay': True,
                'odom0_differential': False,
                'odom0_relative': False,
                'imu0': 'imu/data',
                'imu0_config': [False, False, False,
                                False, False, False,
                                False, False, False,
                                False, False, True,
                                False, False, False],
                'imu0_nodelay': False,
                'imu0_differential': False,
                'imu0_relative': True,
                'imu0_queue_size': 10,
                'imu0_remove_gravitational_acceleration': True,
            }],
        ),

        tf_fija('base_footprint_broadcaster', '0.07', 'base_footprint', 'base_link'),
        tf_fija('base_link_to_imu', '0.07', 'base_link', 'base_imu_link'),
    ])])
