#!/usr/bin/env python3
"""Soru 1 nesne yerlesimi: TEK kaynak (ROS'tan bagimsiz).

Nesnelerin adi, sicakligi [C] ve konumu yalniz bir yerlesim YAML'inda yazilir
(config/yerlesimler/yerlesim_<n>.yaml). Bu moduldeki fonksiyonlar:
  load(yol)                 YAML'i okur ve dogrular
  randomize(lay, seed)      ayni nesneleri, erisilebilir YUVALAR arasindan rastgele konumlara dagitir
  world_sdf(lay, zones)     Gazebo dunya SDF'ini uretir (Kelvin burada hesaplanir; elle yazilmaz)
  prepare(...)              launch'in kullandigi hepsi bir arada: cozulmus yerlesim + dunya dosyasi
Dunya SDF'i, sanal sensor node'u (virtual_thermometer) ve karar node'u (thermal_pick) ayni
cozulmus yerlesim dosyasini okur; boylece sicaklik/konum tek yerde degisir.

Yerlesim YAML bicimi:
  ad: yerlesim_1
  ortam_c: 20.0                 # ortam (oda) sicakligi
  kup_kenar_m: 0.03
  nesneler:
    - {ad: buz, sicaklik_c: -18.0, x: 0.10, y: -0.28, yaw_deg: 0.0}
    ...
Konumlar base_link (= world) cercevesinde, zeminde duran kup merkezinin x, y'si.
Test icin "bos: true" isaretli kayit: robot o konuma gider ama orada nesne YOKTUR (dunyaya ve
sensore eklenmez); dogru karar "gecersiz" olcumdur (gecersiz_testi.yaml).
"""
import math
import os
import random

import yaml

from rk6_thermal.levels import classify

# Kol icin dik asagi kavramada erisilebilir aday yuvalar (IK ile denendi, README "Yerlesimler").
# (yaricap m, aci derece). Robotun on tarafi (-45..45 derece, r 0.20..0.26) birakma bolgelerine
# ayrildi; yuvalar iki yay uzerinde sasirtmali: ayni yaricapta 20, yaylar arasi 10 derece kayik.
YUVALAR_RA = ([(0.27, a) for a in (-115, -95, -75, -55, 55, 75, 95, 115)] +
              [(0.32, a) for a in (-105, -85, -65, 65, 85, 105)])

MIN_ARALIK_M = 0.06       # iki nesne / nesne-bolge arasi en az merkez uzakligi
R_MIN, R_MAX = 0.22, 0.34  # kabul edilen yaricap araligi (dik asagi kavrama erisimi)
ACI_MAX = 125.0           # |atan2(y, x)| siniri [derece]: J1 +-135 derece; IK taramasinda 140'ta cozum yok

LEVELS_DEFAULT = ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']
EDGES_DEFAULT = [0.0, 15.0, 30.0, 50.0]


def yuvalar():
    return [(round(r * math.cos(math.radians(a)), 4), round(r * math.sin(math.radians(a)), 4))
            for r, a in YUVALAR_RA]


def load(path):
    with open(os.path.expanduser(path), encoding='utf-8') as f:
        lay = yaml.safe_load(f)
    return normalize(lay, name=os.path.splitext(os.path.basename(path))[0])


def normalize(lay, name='yerlesim'):
    lay = dict(lay or {})
    lay.setdefault('ad', name)
    lay['ortam_c'] = float(lay.get('ortam_c', 20.0))
    lay['kup_kenar_m'] = float(lay.get('kup_kenar_m', 0.03))
    objs = []
    for i, o in enumerate(lay.get('nesneler') or []):
        bos = bool(o.get('bos', False))
        d = {'ad': str(o.get('ad', f'nesne{i + 1}')),
             'sicaklik_c': float(o['sicaklik_c']) if not bos else float(o.get('sicaklik_c', 'nan')),
             'x': float(o['x']), 'y': float(o['y']),
             'yaw_deg': float(o.get('yaw_deg', 0.0))}
        if bos:
            d['bos'] = True
        objs.append(d)
    if not objs:
        raise ValueError('yerlesimde nesne yok')
    names = [o['ad'] for o in objs]
    if len(set(names)) != len(names):
        raise ValueError(f'nesne adlari benzersiz olmali: {names}')
    lay['nesneler'] = objs
    return lay


def model_name(obj):
    """Gazebo'daki model adi (poz koprusu bu adla eslesir)."""
    return f'nesne_{obj["ad"]}'


def true_level(obj, edges=EDGES_DEFAULT, names=LEVELS_DEFAULT):
    if obj.get('bos'):
        return 'gecersiz'
    return names[classify(obj['sicaklik_c'], edges)]


def real_objects(lay):
    """Dunyada gercekten bulunan nesneler (bos test kayitlari haric)."""
    return [o for o in lay['nesneler'] if not o.get('bos')]


def contact_reading_c(temp_c, ambient_c=20.0, tau_contact=0.15, tau_ambient=4.0):
    """Temasta dengede beklenen HAM okuma: nesneden ortama dogru tau_contact/tau_ambient kadar sapar
    (karar node'u bunu temas kaybi duzeltmesiyle geri cevirir: state_machine.OlcumFiltresi)."""
    return ambient_c + (temp_c - ambient_c) * (1.0 - tau_contact / tau_ambient)


def check(lay, zones=None, edges=EDGES_DEFAULT, margin_c=0.5):
    """Yerlesimi dogrular. Doner: uyari listesi (bos = sorun yok). Ciddi hata -> ValueError.
    Uyari: nesne sicakligi bir esige margin_c'den (karar node'unun 0.5 C esik bandi) yakin; karar
    node'u bu durumda olcumu uzatir, ama siniflama yine de belirsiz olabilir (esik_testi.yaml)."""
    warn = []
    objs = lay['nesneler']
    for o in objs:
        r = math.hypot(o['x'], o['y'])
        if not (R_MIN <= r <= R_MAX):
            raise ValueError(f'{o["ad"]}: r = {r:.3f} m erisim araliginin ({R_MIN}..{R_MAX}) disinda')
        a = math.degrees(math.atan2(o['y'], o['x']))
        if abs(a) > ACI_MAX:
            raise ValueError(f'{o["ad"]}: aci {a:.0f} derece erisim disinda (|aci| <= {ACI_MAX:.0f})')
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
            if d < MIN_ARALIK_M:
                raise ValueError(f'{a["ad"]} ile {b["ad"]} cok yakin ({d:.3f} m < {MIN_ARALIK_M})')
    for zname, slots in (zones or {}).items():
        for (zx, zy) in slots:
            for o in objs:
                d = math.hypot(o['x'] - zx, o['y'] - zy)
                if d < MIN_ARALIK_M:
                    raise ValueError(f'{o["ad"]} {zname} bolgesi yuvasina cok yakin ({d:.3f} m)')
    for o in real_objects(lay):
        for e in edges:
            if abs(o['sicaklik_c'] - e) < margin_c:
                rd = contact_reading_c(o['sicaklik_c'], lay['ortam_c'])
                warn.append(f'{o["ad"]}: {o["sicaklik_c"]} C, {e} C sinirina {margin_c} C den yakin '
                            f'(ham temas okumasi ~{rd:.2f} C; siniflama belirsiz olabilir)')
    return warn


def randomize(lay, seed):
    """Ayni nesneler (ad, sicaklik) icin rastgele konum + yaw (seed ile tekrarlanabilir)."""
    rng = random.Random(int(seed))
    slots = yuvalar()
    if len(lay['nesneler']) > len(slots):
        raise ValueError(f'{len(lay["nesneler"])} nesne icin yalniz {len(slots)} yuva var')
    for _ in range(200):
        pick = rng.sample(slots, len(lay['nesneler']))
        ok = all(math.hypot(a[0] - b[0], a[1] - b[1]) >= MIN_ARALIK_M
                 for i, a in enumerate(pick) for b in pick[i + 1:])
        if ok:
            break
    out = dict(lay)
    out['ad'] = f'{lay["ad"]}_seed{seed}'
    out['nesneler'] = [dict(o, x=p[0], y=p[1], yaw_deg=float(rng.randint(-25, 25)))
                       for o, p in zip(lay['nesneler'], pick)]
    return out


def dump(lay, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = {'ad': lay['ad'], 'ortam_c': lay['ortam_c'], 'kup_kenar_m': lay['kup_kenar_m'],
            'nesneler': [dict(o) for o in lay['nesneler']]}
    with open(path, 'w', encoding='utf-8') as f:
        f.write('# Otomatik uretildi (rk6_thermal.layout): cozulmus yerlesim\n')
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def load_zones(levels_yaml):
    """sicaklik_kademeleri.yaml'daki zone_<ad> yuvalari: {ad: [(x, y), ...]}."""
    with open(levels_yaml, encoding='utf-8') as f:
        data = yaml.safe_load(f)
    params = next(iter(data.values()))['ros__parameters']
    zones = {}
    for k, v in params.items():
        if k.startswith('zone_'):
            zones[k[5:]] = [(float(v[i]), float(v[i + 1])) for i in range(0, len(v) - 1, 2)]
    return zones


def temp_color(t):
    """Gorsel ipucu rengi (karar rengi KULLANMAZ): soguk mavi, ilik gri, sicak kirmizi."""
    stops = [(-20, (0.75, 0.9, 1.0)), (5, (0.2, 0.5, 0.95)), (20, (0.6, 0.6, 0.6)),
             (40, (0.95, 0.55, 0.1)), (85, (0.85, 0.1, 0.05))]
    if t <= stops[0][0]:
        return stops[0][1]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            s = (t - t0) / (t1 - t0)
            return tuple(a + s * (b - a) for a, b in zip(c0, c1))
    return stops[-1][1]


ZONE_COLORS = {'soguk': (0.3, 0.55, 1.0), 'normal': (0.55, 0.55, 0.55), 'sicak': (1.0, 0.45, 0.1)}

_WORLD_HEAD = """<?xml version="1.0" ?>
<!-- OTOMATIK URETILDI (rk6_thermal.layout.world_sdf). Elle duzenlemeyin; yerlesim YAML'ini degistirin.
     Yerlesim: {ad} | nesne sicakliklari YAML'da Celsius, burada Kelvin'e cevrildi. -->
<sdf version="1.10">
  <world name="rk6_world">
    <physics name="1ms" type="ignored">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>{rtf}</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <gravity>0 0 -9.81</gravity>
    <!-- Ortam sicakligi: sicakligi verilmemis her yuzey (zemin, robot) bu sicakliktadir -->
    <atmosphere type="adiabatic">
      <temperature>{amb_k:.2f}</temperature>
      <temperature_gradient>0</temperature_gradient>
    </atmosphere>
    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.8 0.8 0.8 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.5 0.1 -0.9</direction>
    </light>
    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry>
        </collision>
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry>
          <material><ambient>0.8 0.8 0.8 1</ambient><diffuse>0.8 0.8 0.8 1</diffuse></material>
        </visual>
      </link>
    </model>
"""

_CUBE = """    <!-- {ad}: {t_c:.1f} C ({level}) -->
    <model name="{model}">
      <pose>{x:.4f} {y:.4f} {z:.4f} 0 0 {yaw:.4f}</pose>
      <link name="link">
        <inertial><mass>0.03</mass>
          <inertia><ixx>4.5e-6</ixx><iyy>4.5e-6</iyy><izz>4.5e-6</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia>
        </inertial>
        <collision name="c">
          <geometry><box><size>{s} {s} {s}</size></box></geometry>
          <surface>
            <friction><ode><mu>1.5</mu><mu2>1.5</mu2></ode></friction>
            <contact><ode><kp>1e6</kp><kd>100</kd><min_depth>0.001</min_depth><max_vel>0.1</max_vel></ode></contact>
          </surface>
        </collision>
        <visual name="v">
          <geometry><box><size>{s} {s} {s}</size></box></geometry>
          <material><ambient>{r:.2f} {g:.2f} {b:.2f} 1</ambient><diffuse>{r:.2f} {g:.2f} {b:.2f} 1</diffuse></material>
          <plugin filename="gz-sim-thermal-system" name="gz::sim::systems::Thermal">
            <temperature>{t_k:.2f}</temperature>
          </plugin>
        </visual>
      </link>
      <!-- canli poz: gz /model/{model}/pose -> ROS /thermal/object_poses (child_frame_id = model adi) -->
      <plugin filename="gz-sim-pose-publisher-system" name="gz::sim::systems::PosePublisher">
        <publish_link_pose>false</publish_link_pose>
        <publish_model_pose>true</publish_model_pose>
        <use_pose_vector_msg>true</use_pose_vector_msg>
        <update_frequency>50</update_frequency>
      </plugin>
    </model>
"""

_ZONE = """    <model name="bolge_{zone}_{k}"><static>true</static><pose>{x:.4f} {y:.4f} 0.0005 0 0 0</pose><link name="l">
      <visual name="v"><geometry><box><size>0.05 0.05 0.001</size></box></geometry>
        <material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse></material></visual></link></model>
"""

_VIDEO_CAMERA = """    <!-- Yalnizca video kaydi icin sabit genel bakis kamerasi (rk6_thermal demo_recorder) -->
    <model name="video_kamerasi">
      <static>true</static>
      <pose>1.15 -0.55 0.75 0 0.4344 2.6591</pose>
      <link name="link">
        <sensor name="overview_camera" type="camera">
          <always_on>1</always_on>
          <update_rate>15</update_rate>
          <topic>overview_camera/image</topic>
          <camera>
            <horizontal_fov>1.0</horizontal_fov>
            <image><width>1280</width><height>720</height><format>R8G8B8</format></image>
            <clip><near>0.05</near><far>20</far></clip>
          </camera>
        </sensor>
      </link>
    </model>
"""


def world_sdf(lay, zones=None, video=False, edges=EDGES_DEFAULT, names=LEVELS_DEFAULT):
    s = lay['kup_kenar_m']
    out = [_WORLD_HEAD.format(ad=lay['ad'], rtf='0.4' if video else '1.0',
                              amb_k=lay['ortam_c'] + 273.15)]
    for o in real_objects(lay):
        r, g, b = temp_color(o['sicaklik_c'])
        out.append(_CUBE.format(ad=o['ad'], model=model_name(o), t_c=o['sicaklik_c'],
                                level=true_level(o, edges, names), x=o['x'], y=o['y'], z=s / 2,
                                yaw=math.radians(o['yaw_deg']), s=s, r=r, g=g, b=b,
                                t_k=o['sicaklik_c'] + 273.15))
    for zone, slots in (zones or {}).items():
        r, g, b = ZONE_COLORS.get(zone, (0.5, 0.5, 0.5))
        for k, (x, y) in enumerate(slots):
            out.append(_ZONE.format(zone=zone, k=k, x=x, y=y, r=r, g=g, b=b))
    if video:
        out.append(_VIDEO_CAMERA)
    out.append('  </world>\n</sdf>\n')
    return ''.join(out)


def resolve_path(arg, share_dir):
    """'yerlesim_3' ya da 'yerlesim_3.yaml' -> paket icindeki dosya; yol verilmisse o yol."""
    p = os.path.expanduser(arg)
    if os.path.isfile(p):
        return os.path.abspath(p)
    cand = os.path.join(share_dir, 'config', 'yerlesimler', arg if arg.endswith('.yaml') else arg + '.yaml')
    if os.path.isfile(cand):
        return cand
    raise FileNotFoundError(f'yerlesim bulunamadi: {arg} (ne yol ne de {cand})')


def bridge_yaml(lay):
    """Nesne pozu koprusu: her kupun PosePublisher'i (gz /model/<model>/pose, Pose_V) -> ROS
    /thermal/object_poses (tf2_msgs/TFMessage; child_frame_id = model adi). /tf'e yayinlanmaz."""
    lines = ['# Otomatik uretildi (rk6_thermal.layout.bridge_yaml): nesnelerin canli pozlari']
    for o in real_objects(lay):
        lines += [f'- ros_topic_name: "/thermal/object_poses"',
                  f'  gz_topic_name: "/model/{model_name(o)}/pose"',
                  '  ros_type_name: "tf2_msgs/msg/TFMessage"',
                  '  gz_type_name: "gz.msgs.Pose_V"',
                  '  direction: GZ_TO_ROS']
    return '\n'.join(lines) + '\n'


def bridge_path(lay_path):
    return os.path.join(os.path.dirname(lay_path), 'gz_bridge_objects.yaml')


def prepare(layout_arg, seed, share_dir, levels_yaml, video=False, out_dir=None):
    """Launch icin: yerlesimi coz (istenirse rastgele), dogrula, cozulmus YAML + dunya SDF'i +
    nesne pozu kopru ayarini (bridge_path) yaz. Doner: (yerlesim_yaml_yolu, dunya_sdf_yolu, uyarilar)."""
    lay = load(resolve_path(layout_arg, share_dir))
    if seed is not None and int(seed) >= 0:
        lay = randomize(lay, seed)
    zones = load_zones(levels_yaml)
    warns = check(lay, zones)
    if out_dir is None:
        part = os.environ.get('GZ_PARTITION', '') or 'varsayilan'
        out_dir = os.path.join(os.path.expanduser('~/.ros/rk6_thermal'), f'{part}_{os.getpid()}')
    os.makedirs(out_dir, exist_ok=True)
    lay_path = os.path.join(out_dir, 'yerlesim.yaml')
    world_path = os.path.join(out_dir, 'rk6_thermal_world.sdf')
    dump(lay, lay_path)
    with open(world_path, 'w', encoding='utf-8') as f:
        f.write(world_sdf(lay, zones, video=video))
    with open(bridge_path(lay_path), 'w', encoding='utf-8') as f:
        f.write(bridge_yaml(lay))
    return lay_path, world_path, warns


def main():
    """Komut satiri: python3 -m rk6_thermal.layout <yerlesim.yaml> [--seed N] [--sdf cikis.sdf]."""
    import argparse
    ap = argparse.ArgumentParser(description='Yerlesimi dogrula / dunya SDF uret')
    ap.add_argument('yerlesim')
    ap.add_argument('--seed', type=int, default=-1)
    ap.add_argument('--kademeler', default=None, help='sicaklik_kademeleri.yaml (bolgeler icin)')
    ap.add_argument('--sdf', default=None)
    a = ap.parse_args()
    lay = load(a.yerlesim)
    if a.seed >= 0:
        lay = randomize(lay, a.seed)
    zones = load_zones(a.kademeler) if a.kademeler else {}
    for w in check(lay, zones):
        print('UYARI:', w)
    for o in lay['nesneler']:
        print(f'{o["ad"]:>10} {o["sicaklik_c"]:7.1f} C  {true_level(o):>10}  '
              f'({o["x"]:+.3f}, {o["y"]:+.3f})  r={math.hypot(o["x"], o["y"]):.3f}')
    if a.sdf:
        with open(a.sdf, 'w', encoding='utf-8') as f:
            f.write(world_sdf(lay, zones))
        print('SDF:', a.sdf)


if __name__ == '__main__':
    main()
