import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'rk6_mapping'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.sdf')),
        (os.path.join('share', package_name, 'models'), glob('models/*.sdf')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mahmut',
    maintainer_email='mahmutkucukakyuz@ogr.iuc.edu.tr',
    description='Soru 2: log-odds doluluk izgarasi haritalama, harita kaydi, sinir tabanli kesif, degerlendirme',
    license='MIT',
    entry_points={
        'console_scripts': [
            'haritalama = rk6_mapping.mapper_node:main',
            'harita_kaydet = rk6_mapping.map_saver:main',
            'kesif = rk6_mapping.explorer:main',
            'dunya_uret = rk6_mapping.dunya_uret:main',
            'harita_degerlendir = rk6_mapping.evaluate:main',
            'bagdan_harita = rk6_mapping.bag_mapper:main',
            'parametre_karsilastir = rk6_mapping.param_sweep:main',
            'lazer_dogrula = rk6_mapping.scan_check:main',
            'lazer_dogrula_bag = rk6_mapping.scan_check:main_bag',
            'gazebo_goruntu = rk6_mapping.gazebo_goruntu:main',
            'video_kaydedici = rk6_mapping.video_kaydedici:main',
            'video_kurgu = rk6_mapping.video_kurgu:main',
            'video_ses = rk6_mapping.video_ses:main',
        ],
    },
)
