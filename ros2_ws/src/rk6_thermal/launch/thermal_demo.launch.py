#!/usr/bin/env python3
"""Tek komut: final simulasyonu + start_delay saniye sonra thermal_pick (olc, sinifla, tepki ver).

Kullanim:
  ros2 launch rk6_thermal thermal_demo.launch.py
  ros2 launch rk6_thermal thermal_demo.launch.py survey_only:=true     # yalnizca olcum tablosu
Argumanlar: rviz (false), gui (true), show_camera (true), start_delay (10.0), survey_only (false)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory('rk6_thermal')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    task = Node(
        package='rk6_thermal', executable='thermal_pick', name='thermal_pick', output='screen',
        parameters=[levels, {
            'use_sim_time': True,
            'show_camera': ParameterValue(LaunchConfiguration('show_camera'), value_type=bool),
            'survey_only': ParameterValue(LaunchConfiguration('survey_only'), value_type=bool)}])
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('show_camera', default_value='true'),
        DeclareLaunchArgument('survey_only', default_value='false'),
        DeclareLaunchArgument('start_delay', default_value='10.0'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'thermal_world.launch.py')),
            launch_arguments={'rviz': LaunchConfiguration('rviz'),
                              'gui': LaunchConfiguration('gui')}.items()),
        TimerAction(period=LaunchConfiguration('start_delay'), actions=[task]),
    ])
