#!/usr/bin/env python3
"""Final projesi simulasyonu: rk6 + gripper IR termometresi + sicakliklari farkli kupler.

Calistirilanlar:
  1. rk6_description/gazebo.launch.py  (thermal:=true, dunya: worlds/rk6_thermal_world.sdf)
  2. ros_gz_bridge: /gripper_ir/temperature (+ coverage, range)  (config/gz_bridge_thermal.yaml)
  3. ntc_converter: parmak ucu sensorlerinin ham ADC sayisini sicakliga cevirir (config/ntc_5v.yaml)
  4. thermal_monitor: /gripper_temperature (sensor_msgs/Temperature) ve canli kademe

Kullanim:
  ros2 launch rk6_thermal thermal_world.launch.py            # rviz:=true istege bagli
Ikinci terminalde:
  ros2 run rk6_thermal thermal_pick --ros-args -p use_sim_time:=true \
      --params-file $(ros2 pkg prefix rk6_thermal)/share/rk6_thermal/config/sicaklik_kademeleri.yaml
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('rk6_thermal')
    world = os.path.join(share, 'worlds', 'rk6_thermal_world.sdf')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    gazebo_launch = os.path.join(get_package_share_directory('rk6_description'), 'launch',
                                 'gazebo.launch.py')
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='false', description='RViz acilsin mi'),
        DeclareLaunchArgument('gui', default_value='true', description='Gazebo penceresi'),
        DeclareLaunchArgument('world', default_value=world, description='Dunya dosyasi'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gazebo_launch),
            launch_arguments={'world': LaunchConfiguration('world'), 'thermal': 'true',
                              'gui': LaunchConfiguration('gui'), 'rviz': LaunchConfiguration('rviz')}.items()),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_thermal_bridge',
             output='screen',
             parameters=[{'config_file': os.path.join(share, 'config', 'gz_bridge_thermal.yaml'),
                          'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='ntc_converter', name='ntc_converter',
             output='screen', parameters=[os.path.join(share, 'config', 'ntc_5v.yaml'),
                                          {'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='thermal_monitor', name='thermal_monitor',
             output='screen', parameters=[levels, {'use_sim_time': True}]),
    ])
