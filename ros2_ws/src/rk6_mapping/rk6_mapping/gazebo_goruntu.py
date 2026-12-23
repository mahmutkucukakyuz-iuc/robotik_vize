"""Calisan Gazebo dunyasinin goruntusunu alir (ortamin goruntusu, rapor icin).

Pencere acmaz: dunyaya sonradan statik bir kamera modeli eklenir (ros_gz_sim create), kamera
goruntusu ros_gz_bridge ile ROS'a aktarilir ve PNG olarak kaydedilir. Yalniz sunucu kipinde
(gui:=false, gz sim -s) calisir; lazer gibi kamera da ogre2 ile render edilir.
(Not: bu makinede 'gz sim --headless-rendering' kamerada cokuyor; -s kipinde sorun yok.)

  ros2 launch rk6_mapping haritalama.launch.py gui:=false        # terminal 1
  ros2 run rk6_mapping gazebo_goruntu --cikti ~/soru2_gazebo     # terminal 2
Uretilenler: <cikti>_ust.png (ustten), <cikti>_egik.png (egik perspektif)
"""
import argparse
import math
import os
import subprocess
import time

import numpy as np

# (ad, kamera pozu x y z roll pitch yaw, yatay gorus acisi [rad], genislik, yukseklik)
# Gazebo kamerasi +x yonune bakar; pitch = +pi/2 asagi baktirir, yaw = +pi/2 ile goruntunun
# sagi +x, ustu +y olur (harita ile ayni yonelim).
VIEWS = {
    'ust': ((7.0, 5.0, 30.0, 0.0, math.pi / 2, math.pi / 2), 2 * math.atan(7.9 / 30.0), 1600, 1200),
    'egik': ((7.0, -7.0, 9.0, 0.0, 0.66, math.pi / 2), 1.25, 1600, 1000),
}


def camera_sdf(name, pose, hfov, w, h, topic):
    p = ' '.join(f'{v:.6f}' for v in pose)
    # kamera pozu sensor <pose>'unda: 'create' modelin pozunu kendi -x/-y/-z argumanlariyla ezer
    return (f'<?xml version="1.0"?><sdf version="1.10"><model name="{name}"><static>true</static>'
            f'<link name="link"><sensor name="kamera" type="camera"><pose>{p}</pose>'
            f'<always_on>1</always_on><update_rate>2</update_rate><topic>{topic}</topic>'
            f'<camera><horizontal_fov>{hfov:.6f}</horizontal_fov>'
            f'<image><width>{w}</width><height>{h}</height><format>R8G8B8</format></image>'
            f'<clip><near>0.5</near><far>80</far></clip></camera></sensor></link></model></sdf>')


def grab(topic, n_skip=3, timeout=30.0):
    """topic'ten (sensor_msgs/Image) n_skip kare atlayip bir kare dondurur (RGB uint8)."""
    import rclpy
    from sensor_msgs.msg import Image
    node = rclpy.create_node('gazebo_goruntu_' + topic.strip('/').replace('/', '_'))
    frames = []
    node.create_subscription(Image, topic, frames.append, 10)
    t0 = time.time()
    while len(frames) <= n_skip and time.time() - t0 < timeout:
        rclpy.spin_once(node, timeout_sec=0.5)
    node.destroy_node()
    if len(frames) <= n_skip:
        return None
    m = frames[-1]
    a = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)[:, :, :3]
    return a if m.encoding.lower().startswith('rgb') else a[:, :, ::-1]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cikti', required=True, help='cikti on eki (orn. rapor/sonuclar/soru2_gazebo)')
    ap.add_argument('--dunya', default='rk6_harita', help='Gazebo dunya adi')
    ap.add_argument('--gorunum', nargs='*', default=list(VIEWS), choices=list(VIEWS))
    a = ap.parse_args(argv)

    import cv2
    import rclpy
    rclpy.init()
    os.makedirs(os.path.dirname(os.path.abspath(a.cikti)) or '.', exist_ok=True)
    ok = True
    for v in a.gorunum:
        pose, hfov, w, h = VIEWS[v]
        name, topic = f'rk6_goruntu_kamerasi_{v}', f'/rk6_goruntu/{v}'
        r = subprocess.run(['ros2', 'run', 'ros_gz_sim', 'create', '-world', a.dunya, '-name', name,
                            '-string', camera_sdf(name, pose, hfov, w, h, topic)],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            print(f'[{v}] kamera eklenemedi:\n{r.stdout}\n{r.stderr}')
            ok = False
            continue
        br = subprocess.Popen(['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge',
                               f'{topic}@sensor_msgs/msg/Image[gz.msgs.Image'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            img = grab(topic)
        finally:
            br.terminate()
            try:
                br.wait(timeout=10)
            except subprocess.TimeoutExpired:
                br.kill()
        # kamerayi dunyadan kaldir (sonraki gorunumde gorunmesin; goruntusu zaten yok)
        subprocess.run(['gz', 'service', '-s', f'/world/{a.dunya}/remove',
                        '--reqtype', 'gz.msgs.Entity', '--reptype', 'gz.msgs.Boolean', '--timeout', '3000',
                        '--req', f'name: "{name}" type: MODEL'], capture_output=True, text=True)
        if img is None:
            print(f'[{v}] goruntu alinamadi ({topic})')
            ok = False
            continue
        path = f'{a.cikti}_{v}.png'
        cv2.imwrite(path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        print(f'[{v}] yazildi: {path} ({img.shape[1]}x{img.shape[0]}, ortalama parlaklik {img.mean():.1f})')
    rclpy.shutdown()
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
