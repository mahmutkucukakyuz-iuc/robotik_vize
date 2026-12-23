#!/usr/bin/env python3
"""Soru 2 tek komut: cok odali dunya + diferansiyel robot + kopru + haritalama (+ RViz, + kesif).

Calistirilanlar:
  1. Gazebo (ros_gz_sim gz_sim.launch.py) + worlds/rk6_harita_dunyasi.sdf
  2. ros_gz_sim create: models/rk6_diffbot.sdf (baslangic pozu config/ortam.yaml'dan)
  3. ros_gz_bridge: /clock, /scan, /odom, /tf (odom->base_footprint), /cmd_vel
  4. statik TF: map->odom (birim), base_footprint->base_link, base_footprint->base_scan
  5. haritalama dugumu -> /map (config/haritalama.yaml)
  6. istege bagli: rviz2 (rviz:=true), sinir tabanli kesif (kesif:=true),
     surus kaydi (kayit:=<dizin> -> ros2 bag record /scan /odom /tf /tf_static /clock /cmd_vel)

Kullanim:
  ros2 launch rk6_mapping haritalama.launch.py                    # Gazebo penceresiyle
  ros2 launch rk6_mapping haritalama.launch.py gui:=false rviz:=true
  ros2 launch rk6_mapping haritalama.launch.py kesif:=true         # otomatik kesif (bonus)
Elle surus (ikinci terminal; tusa bir kez basmak komutu surdurur, durmak icin k):
  ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.8
Elle surusu kaydederek (parametre karsilastirmasi icin; dizin onceden var olmamali):
  ros2 launch rk6_mapping haritalama.launch.py kayit:=$HOME/elle_surus
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
import yaml


def generate_launch_description():
    share = get_package_share_directory('rk6_mapping')
    world = os.path.join(share, 'worlds', 'rk6_harita_dunyasi.sdf')
    robot = os.path.join(share, 'models', 'rk6_diffbot.sdf')
    with open(os.path.join(share, 'config', 'ortam.yaml'), encoding='utf-8') as f:
        ortam = yaml.safe_load(f)
    sx, sy, syaw = ortam['robot_baslangic']

    def gazebo(context):
        # gui:=false -> yalniz sunucu (-s); lazer yine render edilir, pencere acilmaz
        server_only = LaunchConfiguration('gui').perform(context).lower() in ('false', '0')
        return [IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])),
            launch_arguments={
                'gz_args': ['-r -v 2 ' + ('-s ' if server_only else ''), LaunchConfiguration('world')],
                'on_exit_shutdown': 'true',
            }.items())]

    def bag_record(context):
        # kayit:=<dizin> verilirse surus rosbag2 ile kaydedilir (launch kapaninca kayit da duzgun kapanir)
        out = LaunchConfiguration('kayit').perform(context).strip()
        if not out:
            return []
        return [ExecuteProcess(
            cmd=['ros2', 'bag', 'record', '-o', os.path.expanduser(out), '--topics',
                 '/scan', '/odom', '/tf', '/tf_static', '/clock', '/cmd_vel'],
            name='surus_kaydi', output='screen')]

    def static_tf(name, parent, child, x=0.0, y=0.0, z=0.0, yaw=0.0):
        return Node(package='tf2_ros', executable='static_transform_publisher', name=name,
                    arguments=['--x', str(x), '--y', str(y), '--z', str(z), '--yaw', str(yaw),
                               '--frame-id', parent, '--child-frame-id', child],
                    parameters=[{'use_sim_time': True}])

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='Gazebo penceresi'),
        DeclareLaunchArgument('rviz', default_value='false', description='RViz2 (harita + lazer)'),
        DeclareLaunchArgument('kesif', default_value='false',
                              description='Sinir tabanli otomatik kesif dugumu (bonus)'),
        DeclareLaunchArgument('kayit', default_value='',
                              description='Bos degilse surus bu dizine rosbag2 ile kaydedilir'),
        DeclareLaunchArgument('world', default_value=world, description='Dunya dosyasi'),
        DeclareLaunchArgument('robot', default_value=robot, description='Robot SDF dosyasi'),
        DeclareLaunchArgument('x', default_value=str(sx)),
        DeclareLaunchArgument('y', default_value=str(sy)),
        DeclareLaunchArgument('yaw', default_value=str(syaw)),
        DeclareLaunchArgument('harita_parametreleri',
                              default_value=os.path.join(share, 'config', 'haritalama.yaml'),
                              description='Haritalama dugumu parametre dosyasi'),
        DeclareLaunchArgument('kesif_parametreleri',
                              default_value=os.path.join(share, 'config', 'kesif.yaml')),
        OpaqueFunction(function=gazebo),
        OpaqueFunction(function=bag_record),
        Node(package='ros_gz_sim', executable='create', output='screen',
             arguments=['-file', LaunchConfiguration('robot'), '-name', 'rk6_diffbot',
                        '-x', LaunchConfiguration('x'), '-y', LaunchConfiguration('y'), '-z', '0.0',
                        '-Y', LaunchConfiguration('yaw')]),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='rk6_mapping_bridge',
             output='screen',
             parameters=[{'config_file': os.path.join(share, 'config', 'gz_kopru.yaml'),
                          'use_sim_time': True}]),
        static_tf('map_odom_tf', 'map', 'odom'),
        static_tf('base_link_tf', 'base_footprint', 'base_link', z=0.075),
        static_tf('base_scan_tf', 'base_footprint', 'base_scan', z=0.20),
        Node(package='rk6_mapping', executable='haritalama', name='haritalama', output='screen',
             parameters=[LaunchConfiguration('harita_parametreleri'), {'use_sim_time': True}]),
        Node(package='rk6_mapping', executable='kesif', name='kesif', output='screen',
             condition=IfCondition(LaunchConfiguration('kesif')),
             parameters=[LaunchConfiguration('kesif_parametreleri'), {'use_sim_time': True}]),
        Node(package='rviz2', executable='rviz2', name='rviz2', output='log',
             condition=IfCondition(LaunchConfiguration('rviz')),
             arguments=['-d', os.path.join(share, 'rviz', 'haritalama.rviz')],
             parameters=[{'use_sim_time': True}]),
    ])
