import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'g15_prii3_nav_turtlebot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*')),
        (os.path.join('share', package_name, 'maps'), glob('maps/*')),
        (os.path.join('share', package_name, 'config'), glob('camera/calibration/*.yml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='alexa',
    maintainer_email='avmilvil@epsa.upv.es',
    description='Navegacion autonoma y deteccion ArUco para TurtleBot3 en F1L3',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'predefined_navigation = g15_prii3_nav_turtlebot.predefined_nav:main',
            'autonomous_navigation = g15_prii3_nav_turtlebot.autonomous_navigation:main',
            'aruco_detector = g15_prii3_nav_turtlebot.aruco_detector:main',
            'autonomous_odom = g15_prii3_nav_turtlebot.autonomous_odom:main',
            'aruco_nav_lab = g15_prii3_nav_turtlebot.aruco_nav_lab:main',
            'visual_servoing = g15_prii3_nav_turtlebot.visual_servoing:main',
        ],
    },
)
