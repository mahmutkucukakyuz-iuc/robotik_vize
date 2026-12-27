#!/usr/bin/env python3
"""Canli demo paneli: tarayicidan senaryo secilir, simulasyon Gazebo ve RViz pencerelerinde izlenir.

  ros2 run rk6_demo demo_paneli                 # http://localhost:8765
  ros2 run rk6_demo demo_paneli --port 8800

Ne yapar:
  * Soru 1: yerlesim (1..5), rastgele konum (seed), sensor kaynagi ve istenirse kup sicakliklari secilir;
    thermal_demo.launch.py baslatilir. Durum makinesi, uyari ve kararlar sayfada canli gorunur.
  * Soru 2: elle surus (sayfadaki ok tuslari / WASD), haritadan secilen noktaya gitme ya da otomatik kesif secilir; haritalama.launch.py
    baslatilir (elle surus kaydedilir). Ara kontrol, /map yayin olcumu ve "turu bitir" (harita kaydi +
    gercek planla karsilastirma + parametre karsilastirmasi) sayfadan calisir.
Guvenlik: yalniz 127.0.0.1'e baglanir; sayfadan gelen degerler dogrulanir ve kabuga gitmez (komutlar.py).
Ayni anda tek simulasyon; durdurma, panelin baslattigi surec grubuna SIGINT (kayit duzgun kapansin), sonra
SIGTERM / SIGKILL; kalan Gazebo surecleri yalniz bu panelin GZ_PARTITION degeriyle aranir.
Elle surus kilitlenmez: tus birakilinca, durdur dugmesinde ve sayfadan 0,4 s komut gelmezse robot durur.
Sonuclar ~/rk6_demo/<tarih_saat>/ altina yazilir; rapor klasorune yalniz "rapora yaz" secilirse yazilir.
"""
import argparse
import base64
import json
import math
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.utilities import remove_ros_args

from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid, Odometry
from sensor_msgs.msg import LaserScan, Temperature
from std_msgs.msg import String

from rk6_demo import komutlar as K
from rk6_demo.hedef import HedefSurucu, Ulasilamaz
from rk6_demo.kapsama import Kapsama

KOK = os.path.expanduser('~/rk6_demo')
SURUS_ZAMAN_ASIMI_S = 0.4
BASLIK = {'elle': 'Soru 2: elle surus haritasi - gercek plan karsilastirmasi',
          'nokta': 'Soru 2: haritadan nokta secilen tur - gercek plan karsilastirmasi'}


def _share(pkg):
    from ament_index_python.packages import get_package_share_directory
    return get_package_share_directory(pkg)


def _kuyruk(yol, n=18, bayt=6000):
    try:
        with open(yol, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - bayt))
            satir = f.read().decode('utf-8', 'replace').splitlines()
        return [s[-220:] for s in satir[-n:]]
    except OSError:
        return []


def _partition_surecleri(partition):
    """Bu panelin GZ_PARTITION degerini tasiyan surecler (baska oturumlarin Gazebo'suna dokunulmaz)."""
    out, hedef = [], f'GZ_PARTITION={partition}'.encode()
    for p in os.listdir('/proc'):
        if not p.isdigit() or int(p) == os.getpid():
            continue
        try:
            with open(f'/proc/{p}/environ', 'rb') as f:
                if hedef in f.read().split(b'\0'):
                    out.append(int(p))
        except OSError:
            pass
    return out


class Surec:
    def __init__(self, cmd, env, log_yolu):
        self.cmd = cmd
        self.log_yolu = log_yolu
        self.log = open(log_yolu, 'w', encoding='utf-8')
        self.log.write('$ ' + ' '.join(cmd) + '\n')
        self.log.flush()
        self.p = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=self.log,
                                  stderr=subprocess.STDOUT, start_new_session=True)

    def yasiyor(self):
        return self.p.poll() is None

    def grup_surecleri(self, icerik):
        """Bu surec grubunda komut satiri 'icerik' iceren surecler."""
        out = []
        for p in os.listdir('/proc'):
            if not p.isdigit():
                continue
            try:
                if os.getpgid(int(p)) != self.p.pid:
                    continue
                with open(f'/proc/{p}/cmdline', 'rb') as f:
                    if icerik.encode() in f.read().replace(b'\0', b' '):
                        out.append(int(p))
            except (OSError, ProcessLookupError):
                pass
        return out

    def kaydi_kapat(self, bekle_s=90.0):
        """Once yalniz 'ros2 bag record' surecine SIGINT: buyuk kayit diske yazilirken launch'in 5 + 10 s
        bekleme suresi yetmeyebilir ve kayit oldurulur (metadata yazilmaz). Kayit kendi bitince launch kapatilir."""
        pids = self.grup_surecleri('bag record')
        if not pids:
            return 'kayit sureci yok'
        for pid in pids:
            try:
                os.kill(pid, signal.SIGINT)
            except ProcessLookupError:
                pass
        t0 = time.monotonic()
        while time.monotonic() - t0 < bekle_s:
            if not any(os.path.exists(f'/proc/{p}') and self._zombi_degil(p) for p in pids):
                return f'kayit {time.monotonic() - t0:.1f} s icinde kapandi'
            time.sleep(0.5)
        return f'kayit {bekle_s:.0f} s icinde kapanmadi'

    @staticmethod
    def _zombi_degil(pid):
        try:
            with open(f'/proc/{pid}/stat') as f:
                return f.read().split(')')[-1].split()[0] != 'Z'
        except OSError:
            return False

    def durdur(self, partition, once_kayit=False):
        notlar = []
        if once_kayit and self.yasiyor():
            notlar.append(self.kaydi_kapat())
        if self.yasiyor():
            for sig, bekle in ((signal.SIGINT, 25.0), (signal.SIGTERM, 10.0), (signal.SIGKILL, 5.0)):
                try:
                    os.killpg(self.p.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    self.p.wait(timeout=bekle)
                    notlar.append(f'{signal.Signals(sig).name} ile kapandi')
                    break
                except subprocess.TimeoutExpired:
                    notlar.append(f'{signal.Signals(sig).name} sonrasi {bekle:.0f} s icinde kapanmadi')
        time.sleep(1.0)
        kalan = _partition_surecleri(partition)
        for sig in (signal.SIGTERM, signal.SIGKILL):
            for pid in kalan:
                try:
                    os.kill(pid, sig)
                except ProcessLookupError:
                    pass
            time.sleep(2.0)
            kalan = _partition_surecleri(partition)
            if not kalan:
                break
        if kalan:
            notlar.append(f'kalan surec: {kalan}')
        self.log.close()
        return notlar


class DemoDugumu(Node):
    def __init__(self):
        super().__init__('rk6_demo_paneli')
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.kilit = threading.Lock()
        from rk6_mapping.paths import default_layout
        self.kapsama = Kapsama(default_layout())
        self.surucu, self.surucu_kilit = HedefSurucu(), threading.RLock()
        self.harita_no = 0
        self.sifirla()
        self.create_subscription(String, '/thermal/state', self._durum, latched)
        self.create_subscription(String, '/thermal/warning', self._uyari, 10)
        self.create_subscription(String, '/thermal_pick/event', self._olay, 50)
        self.create_subscription(Temperature, '/gripper_temperature', self._sicaklik, 10)
        self.create_subscription(String, '/gripper_temperature/status', self._gecerlilik, 10)
        self.create_subscription(Odometry, '/odom', self._odom, 10)
        self.create_subscription(OccupancyGrid, '/map', self._harita, latched)
        self.create_subscription(LaserScan, '/scan', self._tarama, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.hedef_izinli = False
        self.surus_izinli = False
        self.son_komut = (0.0, 0.0)
        self.son_komut_t = 0.0
        self.create_timer(0.1, self._bekci)
        self.create_timer(0.1, self._hedefe_git)

    def sifirla(self):
        with self.kilit:
            self.s1 = {'durum': None, 'nesne': None, 'uyarilar': [], 'sicaklik': None, 'gecerli': None,
                       'gecerlilik': None, 'kararlar': [], 'bitti': False}
            self.s2 = {'poz': None, 'harita': None}
            self.izgara = self.poz = self.tarama = None     # hedefe gitme ve sayfadaki canli harita
            self.t_poz = self.t_tarama = 0.0
        with self.surucu_kilit:
            self.surucu = HedefSurucu()

    # --- Soru 1
    def _durum(self, m):
        try:
            d = json.loads(m.data)
        except ValueError:
            return
        with self.kilit:
            self.s1['durum'], self.s1['nesne'] = d.get('durum'), d.get('nesne')

    def _uyari(self, m):
        with self.kilit:
            self.s1['uyarilar'] = (self.s1['uyarilar'] + [m.data])[-6:]

    def _olay(self, m):
        try:
            d = json.loads(m.data)
        except ValueError:
            return
        with self.kilit:
            if d.get('type') == 'decision':
                self.s1['kararlar'].append({'kup': d.get('obj'), 'sicaklik': d.get('temp'),
                                            'kademe': d.get('level'), 'eylem': d.get('action')})
            elif d.get('type') == 'end':
                self.s1['bitti'] = True

    def _sicaklik(self, m):
        with self.kilit:
            self.s1['sicaklik'] = round(m.temperature, 2) if math.isfinite(m.temperature) else None
            self.s1['gecerli'] = m.variance >= 0.0

    def _gecerlilik(self, m):
        with self.kilit:
            self.s1['gecerlilik'] = m.data

    # --- Soru 2
    def _odom(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        with self.kilit:
            self.poz, self.t_poz = (p.x, p.y, yaw), time.monotonic()
            self.s2['poz'] = {'x': round(p.x, 2), 'y': round(p.y, 2), 'yaw_deg': round(math.degrees(yaw))}

    def _harita(self, m):
        o = m.info.origin.position
        oran = self.kapsama.oran(m.data, m.info.width, m.info.height, m.info.resolution, (o.x, o.y)) if m.data else None
        with self.kilit:
            self.harita_no += 1
            self.izgara = (np.array(m.data, dtype=np.int8).reshape(m.info.height, m.info.width),
                           float(m.info.resolution), (o.x, o.y))
            self.s2['harita'] = {'genislik': m.info.width, 'yukseklik': m.info.height,
                                 'cozunurluk': round(m.info.resolution, 3),
                                 'kapsama': round(oran, 4) if oran is not None else 0.0}

    def _tarama(self, m):
        with self.kilit:
            self.tarama = (np.array(m.ranges, dtype=np.float32), m.angle_min, m.angle_increment, m.range_min)
            self.t_tarama = time.monotonic()

    def canli_harita(self, son):
        """Sayfadaki harita: deger + 1 (0: bilinmeyen, 1..101: doluluk yuzdesi), satir 0 altta. Yenisi yoksa yalniz no."""
        with self.kilit:
            g, no = self.izgara, self.harita_no
        if g is None or no == son:
            return {'no': no if g is not None else -1}
        return {'no': no, 'w': g[0].shape[1], 'h': g[0].shape[0], 'res': g[1], 'ox': g[2][0], 'oy': g[2][1],
                'veri': base64.b64encode((g[0].astype(np.int16) + 1).astype(np.uint8).tobytes()).decode()}

    # --- haritadan secilen noktaya gitme (yalniz "nokta" modu)
    def hedef_ver(self, x, y, v):
        if not self.hedef_izinli:
            raise K.GecersizIstek('haritadan nokta secme yalniz Soru 2 "haritadan nokta sec" modunda calisir')
        with self.kilit:
            g, poz, tar = self.izgara, self.poz, self.tarama
        if g is None or poz is None or tar is None:
            raise K.GecersizIstek('harita henuz gelmedi, birkac saniye bekleyin')
        with self.surucu_kilit:
            try:
                self.surucu.ver(time.monotonic(), g, poz, (x, y), v)
            except Ulasilamaz as e:
                self.dur()
                raise K.GecersizIstek(str(e))

    def hedef_iptal(self, neden='iptal edildi'):
        with self.surucu_kilit:
            vardi = self.surucu.hedef is not None
            self.surucu.birak(neden)
        if vardi:
            self.dur()

    def _hedefe_git(self):
        with self.surucu_kilit:
            if self.surucu.hedef is None:
                return
            with self.kilit:
                g, poz, tar, t = self.izgara, self.poz, self.tarama, min(self.t_poz, self.t_tarama)
            simdi = time.monotonic()
            k = self.surucu.adim(simdi, g, poz, tar, simdi - t)
            if k is not None:
                self._yayinla(*k)

    # --- elle surus
    def komut(self, v, w):
        if not self.surus_izinli:
            raise K.GecersizIstek('elle surus yalniz Soru 2 "elle surus" ve "haritadan nokta sec" modlarinda calisir')
        self.hedef_iptal('tusla surus basladi' if (v, w) != (0.0, 0.0) else 'durduruldu')
        self._yayinla(v, w)

    def _yayinla(self, v, w):
        t = Twist()
        t.linear.x, t.angular.z = float(v), float(w)
        self.cmd_pub.publish(t)
        self.son_komut, self.son_komut_t = (v, w), time.monotonic()

    def dur(self):
        self._yayinla(0.0, 0.0)

    def _bekci(self):
        if self.son_komut != (0.0, 0.0) and time.monotonic() - self.son_komut_t > SURUS_ZAMAN_ASIMI_S:
            self.dur()

    def ozet(self):
        with self.surucu_kilit:
            s = self.surucu
            h = {'durum': s.durum, 'mesaj': s.mesaj, 'hedef': s.hedef, 'yol': [(round(a, 2), round(b, 2)) for a, b in s.yol]}
        with self.kilit:
            return {'hedef': h, 'soru1': json.loads(json.dumps(self.s1)), 'soru2': dict(self.s2),
                    'surus': {'v': self.son_komut[0], 'w': self.son_komut[1]}}


class Panel:
    def __init__(self, dugum, depo):
        self.d = dugum
        self.depo = depo
        self.kilit = threading.Lock()
        self.surec = None
        self.calisan = None
        self.islem = None
        self.son_durdurma = []
        self.sayac = 0

    # --- yardimcilar
    def _env(self, pencere):
        env = dict(os.environ)
        self.sayac += 1
        env['GZ_PARTITION'] = f'rk6_demo_{os.getpid()}_{self.sayac}'
        if pencere and os.path.isdir('/usr/lib/wsl/lib'):
            # WSLg: etkilesimsiz kabukta ~/.bashrc okunmadigi icin GPU ile cizim ayarlari burada verilir
            env.setdefault('GALLIUM_DRIVER', 'd3d12')
            env.setdefault('MESA_D3D12_DEFAULT_ADAPTER_NAME', 'NVIDIA')
            # RViz (Ogre) X11 penceresi ister; Wayland secilirse "Invalid parentWindowHandle" ile kapanir
            env.setdefault('QT_QPA_PLATFORM', 'xcb')
        return env

    def _yeni_oturum(self, etiket):
        ad = time.strftime('%Y%m%d_%H%M%S') + '_' + etiket
        yol = os.path.join(KOK, ad)
        os.makedirs(yol, exist_ok=False)
        return yol

    def _baslat(self, cmd, pencere, bilgi, oturum):
        env = self._env(pencere)
        self.surec = Surec(cmd, env, os.path.join(oturum, 'launch.log'))
        self.calisan = dict(bilgi, oturum=oturum, partition=env['GZ_PARTITION'], baslangic=time.time(),
                            komut=' '.join(cmd))
        self.d.surus_izinli = bilgi.get('soru') == 2 and bilgi.get('mod') in ('elle', 'nokta')
        self.d.hedef_izinli = bilgi.get('soru') == 2 and bilgi.get('mod') == 'nokta'

    # --- sayfa istekleri
    def yerlesim(self, ad):
        if ad not in K.YERLESIMLER:
            raise K.GecersizIstek('bilinmeyen yerlesim')
        from rk6_thermal import layout as L
        share = _share('rk6_thermal')
        lay = L.load(L.resolve_path(ad, share))
        return {'ad': ad, 'ortam_c': lay['ortam_c'],
                'kupler': [{'ad': o['ad'], 'sicaklik_c': o['sicaklik_c'], 'sinif': L.true_level(o)}
                           for o in lay['nesneler']],
                'sicaklik_araligi': [K.SICAKLIK_MIN, K.SICAKLIK_MAX]}

    def soru1(self, istek):
        ist = K.soru1_istegi(istek)
        from rk6_thermal import layout as L
        share = _share('rk6_thermal')
        with self.kilit:
            self._mesgul_mu()
            taban = L.load(L.resolve_path(ist['yerlesim'], share))
            lay, degisti = K.ozel_yerlesim(taban, ist['sicakliklar'], ist['cikar'])
            uyarilar = []
            oturum = self._yeni_oturum('soru1')
            if degisti:
                zones = L.load_zones(os.path.join(share, 'config', 'sicaklik_kademeleri.yaml'))
                try:
                    uyarilar = L.check(lay, zones)
                except ValueError as e:
                    raise K.GecersizIstek(str(e))
                arg = os.path.join(oturum, 'ozel_yerlesim.yaml')
                L.dump(lay, arg)
            else:
                arg = ist['yerlesim']
            self.d.sifirla()
            beklenen = [{'kup': o['ad'], 'sicaklik_c': o['sicaklik_c'], 'sinif': L.true_level(o)}
                        for o in lay['nesneler']]
            self._baslat(K.soru1_komutu(arg, ist, oturum), ist['pencere'],
                         {'soru': 1, 'yerlesim': lay['ad'], 'beklenen': beklenen, 'uyarilar': uyarilar}, oturum)
            return {'tamam': True, 'uyarilar': uyarilar}

    def soru2(self, istek):
        ist = K.soru2_istegi(istek)
        with self.kilit:
            self._mesgul_mu()
            oturum = self._yeni_oturum('soru2_' + ist['mod'])
            kayit = os.path.join(oturum, 'surus_kaydi') if ist['kayit'] else None
            self.d.sifirla()
            self._baslat(K.soru2_komutu(ist, kayit), ist['pencere'],
                         {'soru': 2, 'mod': ist['mod'], 'kayit': kayit}, oturum)
            return {'tamam': True}

    def _mesgul_mu(self):
        if self.surec is not None and self.surec.yasiyor():
            raise K.GecersizIstek('once calisan simulasyonu durdurun')
        if self.islem and self.islem.get('durum') == 'calisiyor':
            raise K.GecersizIstek('bir islem suruyor, bitmesini bekleyin')

    def durdur(self):
        with self.kilit:
            return self._durdur()

    def _durdur(self):
        self.d.surus_izinli = self.d.hedef_izinli = False
        try:
            self.d.hedef_iptal('simulasyon durduruldu')
            self.d.dur()
        except Exception:  # noqa: BLE001 - durdurmayi engellemesin
            pass
        if self.surec is None:
            return {'tamam': True, 'notlar': ['calisan simulasyon yok']}
        notlar = self.surec.durdur(self.calisan['partition'], once_kayit=bool(self.calisan.get('kayit')))
        self.calisan['bitis'] = time.time()
        self.son_durdurma = notlar
        self.surec = None
        return {'tamam': True, 'notlar': notlar}

    def surus(self, istek):
        v, w = K.surus_istegi(istek)
        self.d.komut(v, w)
        return {'tamam': True}

    def hedef(self, istek):
        h = K.hedef_istegi(istek)
        if h['iptal']:
            self.d.hedef_iptal()
        else:
            self.d.hedef_ver(h['x'], h['y'], h['v'])
        return {'tamam': True}

    # --- islemler (arka planda, tek seferde bir tane)
    def islem_baslat(self, istek):
        ist = K.islem_istegi(istek)
        with self.kilit:
            if self.islem and self.islem.get('durum') == 'calisiyor':
                raise K.GecersizIstek('bir islem zaten suruyor')
            c = self.calisan
            if not c or c.get('soru') != 2 or self.surec is None or not self.surec.yasiyor():
                raise K.GecersizIstek('once Soru 2 simulasyonunu baslatin')
            if ist['ad'] == 'turu_bitir':
                if not c.get('kayit'):
                    raise K.GecersizIstek('turu bitirmek icin surus kaydi acik baslatilmali')
                if ist['hedef'] == 'rapor' and c.get('mod') != 'elle':
                    raise K.GecersizIstek('rapora yalniz elle surulen tur yazilir')
                if ist['hedef'] == 'rapor':
                    cak = K.rapor_cakismalari(self._rapor_dizini())
                    if cak and not ist['uzerine_yaz']:
                        raise K.GecersizIstek('rapor klasorunde elle surus ciktisi zaten var: ' + ', '.join(cak))
            self.islem = {'ad': ist['ad'], 'hedef': ist['hedef'], 'durum': 'calisiyor', 'adimlar': [],
                          'dosyalar': [], 'ozet': [], 'baslangic': time.time()}
        threading.Thread(target=self._islem_calistir, args=(ist,), daemon=True).start()
        return {'tamam': True}

    def _rapor_dizini(self):
        if not self.depo:
            raise K.GecersizIstek('depo klasoru bulunamadi; rapora yazilamaz')
        return os.path.join(self.depo, 'rapor', 'sonuclar')

    def _adim(self, ad, cmd, log, cwd=None, kabul=(0,)):
        self.islem['adimlar'].append({'ad': ad, 'durum': 'calisiyor'})
        with open(log, 'a', encoding='utf-8') as f:
            f.write(f'\n$ {" ".join(cmd)}\n')
            f.flush()
            r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=cwd,
                               timeout=900)
        self.islem['adimlar'][-1]['durum'] = 'tamam' if r.returncode in kabul else f'hata ({r.returncode})'
        if r.returncode not in kabul:
            raise RuntimeError(f'{ad} basarisiz (cikis kodu {r.returncode}); ayrinti: {log}')

    def _islem_calistir(self, ist):
        c = self.calisan
        oturum = c['oturum']
        log = os.path.join(oturum, f'islem_{ist["ad"]}_{time.strftime("%H%M%S")}.log')
        self.islem['log'] = log
        try:
            if ist['ad'] == 'ara_kontrol':
                d = os.path.join(oturum, 'ara_kontrol_' + time.strftime('%H%M%S'))
                os.makedirs(d)
                self._adim('haritayi kaydet', ['ros2', 'run', 'rk6_mapping', 'harita_kaydet', '--ros-args',
                                               '-p', f'dosya:={d}/harita'], log)
                self._adim('gercek planla karsilastir', ['ros2', 'run', 'rk6_mapping', 'harita_degerlendir',
                                                         '--harita', f'{d}/harita.yaml', '--cikti', f'{d}/kontrol'],
                           log)
                self.islem['dosyalar'] = [f'{d}/kontrol_ust_uste.png']
            elif ist['ad'] == 'map_olcum':
                hedef = (os.path.join(self._rapor_dizini(), 'soru2_map_yayini.txt') if ist['hedef'] == 'rapor'
                         else os.path.join(oturum, 'soru2_map_yayini.txt'))
                self.islem['adimlar'].append({'ad': '/map yayini (30 s)', 'durum': 'calisiyor'})
                with open(hedef, 'w', encoding='utf-8') as f:
                    subprocess.run(['ros2', 'topic', 'info', '/map', '-v'], stdout=f, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, timeout=60)
                    subprocess.run(['timeout', '-s', 'INT', '30', 'ros2', 'topic', 'hz', '/map'], stdout=f,
                                   stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=60)
                self.islem['adimlar'][-1]['durum'] = 'tamam'
                self.islem['dosyalar'] = [hedef]
                with open(hedef, encoding='utf-8', errors='replace') as f:
                    self.islem['ozet'] = [s.strip() for s in f if 'average rate' in s][-2:]
            elif ist['ad'] == 'turu_bitir':
                hedef = self._rapor_dizini() if ist['hedef'] == 'rapor' else oturum
                kayit, ad = c['kayit'], 'soru2_' + c['mod']
                self.d.hedef_iptal('tur bitirildi')
                self._adim('haritayi kaydet', ['ros2', 'run', 'rk6_mapping', 'harita_kaydet', '--ros-args', '-p',
                                               f'dosya:={hedef}/{ad}_harita'], log)
                self.islem['adimlar'].append({'ad': 'simulasyonu kapat (kayit kapanir)', 'durum': 'calisiyor'})
                with self.kilit:
                    notlar = self._durdur()['notlar']
                self.islem['adimlar'][-1]['durum'] = 'tamam: ' + '; '.join(notlar)
                try:
                    self._adim('kaydi denetle', ['ros2', 'bag', 'info', kayit], log)
                except RuntimeError:
                    self._adim('kaydi onar (reindex)', ['ros2', 'bag', 'reindex', kayit], log)
                    self._adim('kaydi denetle', ['ros2', 'bag', 'info', kayit], log)
                self._adim('gercek planla karsilastir',
                           ['ros2', 'run', 'rk6_mapping', 'harita_degerlendir', '--harita',
                            f'{hedef}/{ad}_harita.yaml', '--cikti', f'{hedef}/{ad}', '--bag', kayit,
                            '--baslik', BASLIK[c['mod']]], log)
                self._adim('parametre karsilastirmasi', ['ros2', 'run', 'rk6_mapping', 'parametre_karsilastir',
                                                         '--bag', kayit, '--cikti', f'{hedef}/{ad}_param'], log)
                self.islem['dosyalar'] = [f'{hedef}/{ad}_ust_uste.png', f'{hedef}/{ad}_metrikler.md',
                                          f'{hedef}/{ad}_param_karsilastirma.png']
            if ist['ad'] in ('ara_kontrol', 'turu_bitir'):
                with open(log, encoding='utf-8', errors='replace') as f:
                    self.islem['ozet'] = [s.strip() for s in f
                                          if any(k in s for k in ('Kapsama', 'IoU', 'Dogruluk', 'dogruluk'))][-8:]
            self.islem['durum'] = 'bitti'
        except Exception as e:  # noqa: BLE001 - hata sayfada gosterilir
            self.islem['durum'] = 'hata'
            self.islem['hata'] = str(e)
        self.islem['bitis'] = time.time()

    def durum(self):
        o = self.d.ozet()
        c = dict(self.calisan) if self.calisan else None
        if c:
            c['yasiyor'] = self.surec is not None and self.surec.yasiyor()
            c['sure_s'] = round((c.get('bitis') if not c['yasiyor'] and c.get('bitis') else time.time())
                                - c['baslangic'])
            c['log'] = _kuyruk(os.path.join(c['oturum'], 'launch.log'))
            if not c['yasiyor'] and self.surec is not None:
                c['cikis_kodu'] = self.surec.p.returncode
        o.update({'calisan': c, 'islem': self.islem, 'son_durdurma': self.son_durdurma, 'depo': self.depo,
                  'surus_izinli': self.d.surus_izinli,
                  'rapor_cakisma': K.rapor_cakismalari(os.path.join(self.depo, 'rapor', 'sonuclar'))
                  if self.depo else []})
        return o

    def dosya_yolu(self, yol):
        """Yalniz ~/rk6_demo ve rapor/sonuclar altindaki gorsel ve metin dosyalari sunulur."""
        gercek = os.path.realpath(yol)
        izinli = [os.path.realpath(KOK)] + ([os.path.realpath(os.path.join(self.depo, 'rapor', 'sonuclar'))]
                                            if self.depo else [])
        if not any(gercek.startswith(k + os.sep) for k in izinli):
            raise K.GecersizIstek('izin verilmeyen yol')
        if os.path.splitext(gercek)[1].lower() not in ('.png', '.md', '.txt', '.yaml', '.log'):
            raise K.GecersizIstek('izin verilmeyen dosya turu')
        return gercek


def isleyici(panel, web_dizini):
    class Isleyici(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # sessiz (her 0,5 s durum istegi var)
            pass

        def _json(self, kod, veri):
            b = json.dumps(veri, ensure_ascii=False).encode('utf-8')
            self.send_response(kod)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _dosya(self, yol, tur):
            with open(yol, 'rb') as f:
                b = f.read()
            self.send_response(200)
            self.send_header('Content-Type', tur)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):  # noqa: N802 - http.server adi
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            try:
                if u.path in ('/', '/index.html'):
                    return self._dosya(os.path.join(web_dizini, 'index.html'), 'text/html; charset=utf-8')
                if u.path == '/api/durum':
                    return self._json(200, panel.durum())
                if u.path == '/api/harita':
                    son = q.get('son', ['-1'])[0]
                    return self._json(200, panel.d.canli_harita(int(son) if son.lstrip('-').isdigit() else -1))
                if u.path == '/api/yerlesim':
                    return self._json(200, panel.yerlesim(q.get('ad', ['yerlesim_1'])[0]))
                if u.path == '/dosya':
                    yol = panel.dosya_yolu(q.get('yol', [''])[0])
                    tur = 'image/png' if yol.endswith('.png') else 'text/plain; charset=utf-8'
                    return self._dosya(yol, tur)
                return self._json(404, {'hata': 'bulunamadi'})
            except K.GecersizIstek as e:
                return self._json(400, {'hata': str(e)})
            except FileNotFoundError:
                return self._json(404, {'hata': 'dosya yok'})

        def do_POST(self):  # noqa: N802
            n = int(self.headers.get('Content-Length') or 0)
            if n > 65536:
                return self._json(413, {'hata': 'istek cok buyuk'})
            try:
                veri = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return self._json(400, {'hata': 'gecersiz JSON'})
            yollar = {'/api/soru1': panel.soru1, '/api/soru2': panel.soru2, '/api/surus': panel.surus, '/api/hedef': panel.hedef,
                      '/api/islem': panel.islem_baslat, '/api/durdur': lambda _v: panel.durdur()}
            f = yollar.get(urllib.parse.urlparse(self.path).path)
            if f is None:
                return self._json(404, {'hata': 'bulunamadi'})
            try:
                return self._json(200, f(veri))
            except K.GecersizIstek as e:
                return self._json(400, {'hata': str(e)})
            except Exception as e:  # noqa: BLE001 - beklenmeyen hata sayfaya gitsin, sunucu dusmesin
                return self._json(500, {'hata': f'{type(e).__name__}: {e}'})

    return Isleyici


def main(argv=None):
    ap = argparse.ArgumentParser(description='rk6 canli demo paneli')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--bind', default='127.0.0.1', help='dinlenen adres (varsayilan yalniz bu makine)')
    ap.add_argument('--depo', default=None, help='depo koku (rapora yazmak icin); verilmezse kaynaktan bulunur')
    a = ap.parse_args(remove_ros_args(sys.argv)[1:] if argv is None else argv)
    os.makedirs(KOK, exist_ok=True)
    depo = a.depo or K.depo_kok(__file__)
    # rclpy'nin SIGINT isleyicisi baglami kapatir ama HTTP sunucusunu durdurmaz; sinyaller burada yakalanir
    # ki panel kapanmadan once baslattigi simulasyonu (ayri surec grubunda) durdursun.
    from rclpy.signals import SignalHandlerOptions
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    dugum = DemoDugumu()
    panel = Panel(dugum, depo)
    from rclpy.executors import MultiThreadedExecutor
    ex = MultiThreadedExecutor(num_threads=2)
    ex.add_node(dugum)
    threading.Thread(target=ex.spin, daemon=True).start()
    web = os.path.join(_share('rk6_demo'), 'web')
    sunucu = ThreadingHTTPServer((a.bind, a.port), isleyici(panel, web))
    sunucu.daemon_threads = True

    def kapat(signum, _frame):
        print(f'{signal.Signals(signum).name} alindi', flush=True)
        threading.Thread(target=sunucu.shutdown, daemon=True).start()

    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, kapat)
    print(f'rk6 demo paneli: http://127.0.0.1:{a.port}   (depo: {depo or "bulunamadi"}; ciktilar: {KOK})',
          flush=True)
    print('Kapatmak icin Ctrl+C (calisan simulasyon da kapatilir).', flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        print('Panel kapaniyor; calisan simulasyon durduruluyor...', flush=True)
        try:
            print(panel.durdur(), flush=True)
        except Exception as e:  # noqa: BLE001
            print('durdurma hatasi:', e, flush=True)
        sunucu.server_close()
        ex.shutdown()
        dugum.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
