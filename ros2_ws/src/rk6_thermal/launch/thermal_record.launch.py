#!/usr/bin/env python3
"""Demo videosu icin kayit: video dunyasi (genel bakis kamerali) + thermal_pick + demo_recorder.

  ros2 launch rk6_thermal thermal_record.launch.py               # Gazebo penceresi acilmaz
  ros2 run rk6_thermal compose_video                              # ~/rk6_video_raw -> mp4
Argumanlar: gui (false), start_delay (12.0), out_dir (~/rk6_video_raw)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('rk6_thermal')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    world = os.path.join(share, 'worlds', 'rk6_thermal_video_world.sdf')
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('start_delay', default_value='25.0'),
        DeclareLaunchArgument('out_dir', default_value='~/rk6_video_raw'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'thermal_world.launch.py')),
            launch_arguments={'world': world, 'gui': LaunchConfiguration('gui')}.items()),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_video_bridge',
             output='screen',
             parameters=[{'config_file': os.path.join(share, 'config', 'gz_bridge_video.yaml'),
                          'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='demo_recorder', name='demo_recorder', output='screen',
             parameters=[{'use_sim_time': True, 'out_dir': LaunchConfiguration('out_dir')}]),
        TimerAction(period=LaunchConfiguration('start_delay'), actions=[
            Node(package='rk6_thermal', executable='thermal_pick', name='thermal_pick', output='screen',
                 # video dunyasi 0.4x hizda; olcum penceresi duvar saatiyle oldugu icin uzatildi
                 parameters=[levels, {'use_sim_time': True, 'show_camera': False,
                                      'settle_s': 1.2, 'measure_s': 2.5, 'min_samples': 8}])]),
    ])
