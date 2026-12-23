import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'rk6_demo'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'web'), glob('web/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mahmut',
    maintainer_email='mahmutkucukakyuz@ogr.iuc.edu.tr',
    description='Canli demo paneli: tarayicidan senaryo secimi, elle surus, harita kaydi',
    license='MIT',
    entry_points={
        'console_scripts': [
            'demo_paneli = rk6_demo.panel:main',
        ],
    },
)
