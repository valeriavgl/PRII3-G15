import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'g15_prii3_sprint4'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'maps'), glob('maps/*')),
        (os.path.join('share', package_name, 'config'), glob('config/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='G15',
    maintainer_email='g15@todo.todo',
    description='Sprint 4 G15: ArUco, navegación por odometría y por visión (simulación y JetBot)',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'aruco_detector = g15_prii3_sprint4.aruco_detector:main',      # PBI 4.1
            'autonomous_odom = g15_prii3_sprint4.autonomous_odom:main',    # PBI 4.2
            'visual_servoing = g15_prii3_sprint4.visual_servoing:main',    # PBI 4.3
        ],
    },
)
