#!/usr/bin/env python3
"""Final projesi (Soru 1) simulasyonu: rk6 + parmak ucu sicaklik sensorleri + yerlesim dosyasindaki
sicakliklari farkli kupler.

Calistirilanlar:
  0. yerlesim: layout (YAML) okunur, istenirse seed ile rastgele konumlara dagitilir, dogrulanir;
     cozulmus yerlesim + dunya SDF'i + poz koprusu ayari ~/.ros/rk6_thermal/<GZ_PARTITION>_<pid>/
     altina yazilir
     (rk6_thermal/layout.py). Nesne sicakliklari YALNIZ yerlesim YAML'inda (Celsius) yazilir.
  1. rk6_description/gazebo.launch.py  (thermal:=true, thermal_source, uretilen dunya)
  2. ros_gz_bridge: nesnelerin canli pozlari -> /thermal/object_poses (her kupun PosePublisher'i;
     kopru ayari yerlesimden uretilir: layout.bridge_yaml)
  3. sensor kaynagi (sensor_source):
       node   (varsayilan): virtual_thermometer node'u (TF + nesne pozlari -> isil model -> ADC)
       gazebo: Gazebo C++ eklentisi + ros_gz_bridge (config/gz_bridge_thermal.yaml)
     Ikisi ayni anda calismaz (ayni /gripper_tip/<side>/adc konusuna iki yayinci olmasin).
  4. ntc_converter: ham ADC sayisi -> sicaklik (config/ntc_5v.yaml)
  5. thermal_monitor: /gripper_temperature (iki parmak ortalamasi), gecerlilik, canli kademe

Kullanim:
  ros2 launch rk6_thermal thermal_world.launch.py                         # yerlesim_1, node sensoru
  ros2 launch rk6_thermal thermal_world.launch.py layout:=yerlesim_3 gui:=false
  ros2 launch rk6_thermal thermal_world.launch.py layout:=yerlesim_1 seed:=7   # rastgele konumlar
  ros2 launch rk6_thermal thermal_world.launch.py sensor_source:=gazebo        # C++ eklentisi
Argumanlar: layout (yerlesim_1 | yol), seed (-1), sensor_source (node), gui (true), rviz (false),
            video (false: genel bakis kamerasi + 0.4x hiz), world (bos: yerlesimden uret)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, LogInfo, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from rk6_thermal import layout as layout_mod


def _setup(context):
    share = get_package_share_directory('rk6_thermal')
    levels = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    lc = lambda k: LaunchConfiguration(k).perform(context)   # noqa: E731
    source = lc('sensor_source').lower()
    if source not in ('node', 'gazebo'):
        raise RuntimeError(f'sensor_source node ya da gazebo olmali, verilen: {source}')
    video = lc('video').lower() in ('true', '1')
    lay_path, world, warns = layout_mod.prepare(lc('layout'), int(lc('seed')), share, levels, video=video)
    if lc('world'):
        world = lc('world')        # elle verilmis dunya (nesneleri yerlesimle ayni olmali)
    lay = layout_mod.load(lay_path)
    info = [LogInfo(msg=f'[rk6_thermal] yerlesim {lay["ad"]}: ' + ', '.join(
        f'{o["ad"]} {o["sicaklik_c"]:g} C' for o in lay['nesneler']) + f' | sensor: {source} | {lay_path}')]
    info += [LogInfo(msg=f'[rk6_thermal] UYARI: {w}') for w in warns]
    gazebo_launch = os.path.join(get_package_share_directory('rk6_description'), 'launch', 'gazebo.launch.py')
    acts = info + [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gazebo_launch),
            launch_arguments={'world': world, 'thermal': 'true', 'thermal_source': source,
                              'gui': lc('gui'), 'rviz': lc('rviz')}.items()),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_object_pose_bridge',
             output='screen',
             parameters=[{'config_file': layout_mod.bridge_path(lay_path), 'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='ntc_converter', name='ntc_converter',
             output='screen', parameters=[os.path.join(share, 'config', 'ntc_5v.yaml'),
                                          {'use_sim_time': True}]),
        Node(package='rk6_thermal', executable='thermal_monitor', name='thermal_monitor',
             output='screen', parameters=[os.path.join(share, 'config', 'ntc_5v.yaml'), levels,
                                          {'use_sim_time': True}]),
    ]
    if source == 'gazebo':
        acts.append(Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_thermal_bridge',
                         output='screen',
                         parameters=[{'config_file': os.path.join(share, 'config', 'gz_bridge_thermal.yaml'),
                                      'use_sim_time': True}]))
    else:
        acts.append(Node(package='rk6_thermal', executable='virtual_thermometer', name='virtual_thermometer',
                         output='screen',
                         parameters=[os.path.join(share, 'config', 'ntc_5v.yaml'), levels,
                                     {'use_sim_time': True, 'layout_file': lay_path,
                                      'seed': int(lc('noise_seed'))}]))
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='false', description='RViz acilsin mi'),
        DeclareLaunchArgument('gui', default_value='true', description='Gazebo penceresi'),
        DeclareLaunchArgument('layout', default_value='yerlesim_1',
                              description='yerlesim adi (config/yerlesimler/<ad>.yaml) ya da YAML yolu'),
        DeclareLaunchArgument('seed', default_value='-1',
                              description='>= 0 ise nesneler bu tohumla rastgele yuvalara dagitilir'),
        DeclareLaunchArgument('sensor_source', default_value='node',
                              description='node: virtual_thermometer | gazebo: C++ sensor eklentisi'),
        DeclareLaunchArgument('noise_seed', default_value='-1',
                              description='sanal sensor gurultu tohumu (-1: rastgele)'),
        DeclareLaunchArgument('video', default_value='false',
                              description='genel bakis kamerasi + 0.4x hiz (demo videosu)'),
        DeclareLaunchArgument('world', default_value='',
                              description='bos: dunya yerlesimden uretilir; dolu: bu SDF kullanilir'),
        OpaqueFunction(function=_setup),
    ])
