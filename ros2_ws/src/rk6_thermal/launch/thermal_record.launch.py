#!/usr/bin/env python3
"""Demo videosu icin kayit: yerlesimden uretilen dunya + genel bakis kamerasi (video:=true, 0.4x hiz)
+ thermal_pick + demo_recorder.

  ros2 launch rk6_thermal thermal_record.launch.py               # Gazebo penceresi acilmaz
  ros2 run rk6_thermal compose_video                              # ~/rk6_video_raw -> mp4
Argumanlar: gui (false), start_delay (25.0), out_dir (~/rk6_video_raw), layout (yerlesim_1: 8 kup,
85 C'lik ocak kupu acilis icin), sensor_source (node), results_dir (~/rk6_results; video kosusunun
soru1_kosu_video.* dosyalari degerlendirme kosularina karismasin diye ayri dizin verilebilir),
noise_seed (-1)
Soru 1 videosu (2026-12-13):
  ros2 launch rk6_thermal thermal_record.launch.py out_dir:=~/rk6_video_raw_soru1 \\
      results_dir:=~/rk6_video_soru1_results
  ros2 run rk6_thermal compose_video --raw ~/rk6_video_raw_soru1 --out ~/rk6_video_soru1 \\
      --results ~/rk6_video_soru1_results/soru1_kosu_video.json --summary <rapor/sonuclar/soru1_ozet.md>
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from rk6_thermal import layout as layout_mod


def _setup(context):
    share = get_package_share_directory('rk6_thermal')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    lc = lambda k: LaunchConfiguration(k).perform(context)   # noqa: E731
    lay_path, _, _ = layout_mod.prepare(lc('layout'), -1, share, levels, video=True)
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'thermal_world.launch.py')),
            launch_arguments={'layout': lay_path, 'video': 'true', 'gui': lc('gui'),
                              'sensor_source': lc('sensor_source'),
                              'noise_seed': lc('noise_seed')}.items()),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_video_bridge',
             output='screen',
             parameters=[{'config_file': os.path.join(share, 'config', 'gz_bridge_video.yaml'),
                          'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='demo_recorder', name='demo_recorder', output='screen',
             parameters=[{'use_sim_time': True, 'out_dir': lc('out_dir')}]),
        TimerAction(period=float(lc('start_delay')), actions=[
            Node(package='rk6_thermal', executable='thermal_pick', name='thermal_pick', output='screen',
                 parameters=[levels, {'use_sim_time': True, 'show_camera': False, 'layout_file': lay_path,
                                      'run_id': 'video', 'results_dir': lc('results_dir')}])]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('start_delay', default_value='25.0'),
        DeclareLaunchArgument('out_dir', default_value='~/rk6_video_raw'),
        DeclareLaunchArgument('layout', default_value='yerlesim_1'),
        DeclareLaunchArgument('sensor_source', default_value='node'),
        DeclareLaunchArgument('results_dir', default_value='~/rk6_results'),
        DeclareLaunchArgument('noise_seed', default_value='-1'),
        OpaqueFunction(function=_setup),
    ])
