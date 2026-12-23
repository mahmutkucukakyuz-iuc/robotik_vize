#!/usr/bin/env python3
"""Tek komut (Soru 1): simulasyon + start_delay saniye sonra thermal_pick (durum makinesi: olc,
sinifla, tepki ver).

Kullanim:
  ros2 launch rk6_thermal thermal_demo.launch.py                          # yerlesim_1
  ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_4
  ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_1 seed:=12   # rastgele konumlar
  ros2 launch rk6_thermal thermal_demo.launch.py survey_only:=true       # yalnizca olcum tablosu
  ros2 launch rk6_thermal thermal_demo.launch.py gui:=false show_camera:=false exit_on_done:=true \
      results_dir:=~/rk6_results run_id:=1                                # degerlendirme kosusu
Argumanlar: layout (yerlesim_1), seed (-1), sensor_source (node), noise_seed (-1), rviz (false),
gui (true), show_camera (true), start_delay (10.0), survey_only (false), results_dir (~/rk6_results),
run_id (bos: tarih), exit_on_done (false: true ise gorev bitince tum launch kapanir)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, OpaqueFunction,
                            RegisterEventHandler, TimerAction)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from rk6_thermal import layout as layout_mod

ARGS = [('rviz', 'false'), ('gui', 'true'), ('show_camera', 'true'), ('survey_only', 'false'),
        ('start_delay', '10.0'), ('layout', 'yerlesim_1'), ('seed', '-1'), ('sensor_source', 'node'),
        ('noise_seed', '-1'), ('results_dir', '~/rk6_results'), ('run_id', ''), ('exit_on_done', 'false')]


def _setup(context):
    share = get_package_share_directory('rk6_thermal')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    lc = lambda k: LaunchConfiguration(k).perform(context)   # noqa: E731
    # Yerlesim burada bir kez cozulur (seed dahil); dunya ve karar node'u ayni dosyayi kullanir
    lay_path, _, _ = layout_mod.prepare(lc('layout'), int(lc('seed')), share, levels)
    world = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'thermal_world.launch.py')),
        launch_arguments={'rviz': lc('rviz'), 'gui': lc('gui'), 'layout': lay_path, 'seed': '-1',
                          'sensor_source': lc('sensor_source'), 'noise_seed': lc('noise_seed')}.items())
    task = Node(
        package='rk6_thermal', executable='thermal_pick', name='thermal_pick', output='screen',
        parameters=[levels, {
            'use_sim_time': True,
            'show_camera': lc('show_camera').lower() in ('true', '1'),
            'survey_only': lc('survey_only').lower() in ('true', '1'),
            'layout_file': lay_path, 'results_dir': lc('results_dir'), 'run_id': lc('run_id')}])
    acts = [world, TimerAction(period=float(lc('start_delay')), actions=[task])]
    if lc('exit_on_done').lower() in ('true', '1'):
        acts.append(RegisterEventHandler(OnProcessExit(
            target_action=task, on_exit=[EmitEvent(event=Shutdown(reason='thermal_pick bitti'))])))
    return acts


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS] +
                             [OpaqueFunction(function=_setup)])
