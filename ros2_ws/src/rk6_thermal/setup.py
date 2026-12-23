import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'rk6_thermal'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'config', 'yerlesimler'), glob('config/yerlesimler/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mahmut',
    maintainer_email='mahmutkucukakyuz@ogr.iuc.edu.tr',
    description='rk6 final Soru 1: parmak ucu sanal sicaklik sensoru, durum makinesiyle karar ve tepki',
    license='MIT',
    entry_points={
        'console_scripts': [
            'thermal_monitor = rk6_thermal.thermal_monitor:main',
            'thermal_pick = rk6_thermal.thermal_pick:main',
            'virtual_thermometer = rk6_thermal.virtual_thermometer:main',
            'durum_diyagrami = rk6_thermal.durum_diyagrami:main',
            'soru1_degerlendir = rk6_thermal.eval_runs:main',
            'soru1_ozet = rk6_thermal.eval_runs:summarize_main',
            'soru1_esik_analizi = rk6_thermal.esik_analizi:main',
            'yerlesim = rk6_thermal.layout:main',
            'demo_recorder = rk6_thermal.demo_recorder:main',
            'ntc_converter = rk6_thermal.ntc_converter:main',
            'compose_video = rk6_thermal.compose_video:main',
            'mix_audio = rk6_thermal.mix_audio:main',
        ],
    },
)
