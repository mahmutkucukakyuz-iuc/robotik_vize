#!/usr/bin/env python3
"""thermal_pick: Soru 1 KARAR node'u. Sensor node'undan (virtual_thermometer -> ntc_converter ->
thermal_monitor) AYRI calisir; yalniz /gripper_temperature (+ gecerlilik) konusunu okur.

Karar mekanizmasi acik bir DURUM MAKINESI'dir (rk6_thermal/state_machine.py):
  durumlar Durum enum'u, gecisler GECISLER tablosu; her durumun isleyicisi bir Olay dondurur,
  sonraki durum yalniz tablodan okunur. O anki durum /thermal/state konusunda yayinlanir.

  BASLA -> SEC -> YAKLAS -> DOKUN_OLC -> SINIFLANDIR -> TEPKI_* -> SEC ... -> EVE_DON -> BITTI
                                 |-> GECERSIZ -> (YAKLAS tekrar | SEC atla)
  Tepkiler (gozle ayirt edilir):
    cok_soguk -> TEPKI_SOGUK_UYARI: birak, yavasca kalk, kol SOLA soguk uyari pozu, /thermal/warning
    soguk     -> TEPKI_TASI: soguk bolgesine tasi (1.0x)
    ilik      -> TEPKI_TASI: normal bolgeye tasi (1.0x)
    sicak     -> TEPKI_TASI: sicak bolgesine HIZLI tasi (1.6x)
    cok_sicak -> TEPKI_SICAK_UYARI: hemen birak, HIZLI geri cekil (hiz carpani 2.0; eklem hiz
                 siniri payi yuzunden komut tepe eklem hizi en fazla 1.0 rad/s), kol SAGA sicak
                 uyari pozu, /thermal/warning

Eklem hiz siniri payi (rk6_thermal/hiz_siniri.py): kola giden her yorungenin suresi, konum komutunun
tepe eklem hizi joint_peak_speed_max'i (hizli tepkilerde fast_joint_peak_speed_max'i) asmayacak
sekilde uzatilir. URDF siniri 2 rad/s; pay, kontrolcu guncelleme araligi yuk altinda uzadiginda
"out of limits" hatasi cikmasin diye birakilir. Hareket kodu (rk6_manipulation) degismez.

Zaman asimi: yorunge sonucu DUVAR saatiyle beklenir, yorunge suresi ise simulasyon zamanidir.
Kameralar acikken simulasyon yavaslar (video kaydinda olculen oran 0.22); kol ve gripper
hareketlerinin zaman asimi bu yuzden sure / min_sim_rate + move_timeout_margin_s olarak verilir
(hiz_siniri.duvar_zaman_asimi). Basarisiz bir kol hareketinden sonra (zaman asimi, iptal, hata kodu)
kolun durmasi beklenir ve planlanan eklem durumu (self.q) gercek konumdan (/joint_states) tazelenir;
sonraki hareket (HATA durumundaki guvenli birakma dahil) gercek konumdan planlanir.

Gurultu dayanikliligi: iki parmak ortalamasi + yalniz gecerli (temasli) ornekler + 0.5 s kayan
pencere ortalamasi + oturma kosulu (|dT/dt| < 0.15 C/s) + temas kaybi duzeltmesi (kalibrasyon) +
esik etrafinda 0.5 C bant: tahmin sinira bu kadar yakinsa olcum 2 s ortalamaya uzatilir.
Oda sicakligi (duzeltme icin) gorev basinda, hicbir nesneye dokunmadan olculur (ambient_c ile
sabitlenebilir). Ayrintilar: rk6_thermal/state_machine.py OlcumFiltresi.

Nesneler (ad, gercek sicaklik, konum) layout_file'dan (cozulmus yerlesim YAML) okunur; gercek
sicaklik YALNIZ degerlendirme (dogru siniflandirma orani) icindir, karar olculen degerle verilir.
Nesneler robot etrafinda aci sirasiyla islenir. Nesne pozlari /thermal/object_poses'tan
(Gazebo) okunur; alma (nesne kalkti mi) ve birakma (bolgeye dustu mu) basarisi buradan olculur.

Sonuc: <results_dir>/soru1_kosu_<run_id>.csv / .md / .json (dogru orani, gorev suresi: simulasyon
ve duvar saati, basarisiz alma/birakma sayisi).

Parametreler (config/sicaklik_kademeleri.yaml + launch): layout_file, results_dir (~/rk6_results),
run_id, survey_only, level_*, zone_*, warn_pose_*, avg_window_s, settle_*, touch_*_s, hysteresis_c
(esik bandi), edge_window_s (2.0), contact_loss (0.0375), ambient_c (-999 = gorev basinda olc),
invalid_retries, near_s (2.0), joint_peak_speed_max (0.8), fast_joint_peak_speed_max (1.0),
min_sim_rate (0.1), move_timeout_margin_s (15.0).
Ortak hareket parametreleri: rk6_manipulation/manipulator.py.
"""
import csv
import glob
import hashlib
import json
import math
import os
import threading
import time
from datetime import datetime

import cv2
import numpy as np
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import Temperature
from std_msgs.msg import Bool, String
from tf2_msgs.msg import TFMessage

from rk6_control.kinematics import HOME, JOINT_NAMES
from rk6_manipulation.manipulator import Manipulator, TaskAborted, run_node
from rk6_thermal import layout as layout_mod
from rk6_thermal.hiz_siniri import DurmaIzleyici, HizSinirliKol, ZamanAsimliIstemci, duvar_zaman_asimi
from rk6_thermal.levels import check_edges, classify
from rk6_thermal.state_machine import KADEME_OLAYI, Durum, Olay, OlcumFiltresi, sonraki

# Kademe renkleri (BGR), soguktan sicaga
LEVEL_COLORS = [(255, 200, 120), (230, 120, 30), (150, 150, 150), (30, 140, 255), (20, 20, 220)]

# Basarisiz kol hareketinden sonra (zaman asimi, iptal, hata kodu) kolun durmasini bekleme
DURMA_HIZI = 0.02       # [rad/s] butun kol eklemlerinin hizi bunun altinda
DURMA_ORNEK = 10        # art arda /joint_states ornegi (100 Hz'de 0.1 s simulasyon)
DURMA_EN_COK_S = 3.0    # [s, simulasyon] en fazla bekleme; duvar saati ust siniri = bu / min_sim_rate
HAZIRLIK_EN_COK_S = 60.0    # [s, duvar] ilk /joint_states icin ek bekleme (wait_ready'nin 15 s'sinden once)


class ThermalPick(Manipulator):
    durma = None        # on_joint, __init__ bitmeden cagrilsa da calissin

    def __init__(self):
        super().__init__('thermal_pick')
        p = self.declare_parameter
        self.names = list(p('level_names', ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']).value)
        n = len(self.names)
        self.labels = list(p('level_labels', [s.upper() for s in self.names]).value)
        self.edges = check_edges(p('level_edges_c', [0.0, 15.0, 30.0, 50.0]).value, n)
        self.level_zones = list(p('level_zones', ['', 'soguk', 'normal', 'sicak', '']).value)
        self.level_speed = [float(v) for v in p('level_speed', [1.0, 1.0, 1.0, 1.6, 2.0]).value]
        for name, lst in (('level_labels', self.labels), ('level_zones', self.level_zones),
                          ('level_speed', self.level_speed)):
            if len(lst) != n:
                raise ValueError(f'{name} {n} eleman olmali')
        missing = set(self.names) - set(KADEME_OLAYI)
        if missing:
            raise ValueError(f'durum makinesinde olayi olmayan kademe: {missing}')
        self.zones = {}
        for z in set(self.level_zones) - {''}:
            flat = list(p(f'zone_{z}', [0.23, 0.0]).value)
            self.zones[z] = [tuple(flat[i:i + 2]) for i in range(0, len(flat) - 1, 2)]
        self.zone_used = {z: 0 for z in self.zones}
        self.warn_cold = [float(v) for v in p('warn_pose_cold', [1.0, 0.3, 0.6, 0.0, 0.7, 0.0]).value]
        self.warn_hot = [float(v) for v in p('warn_pose_hot', [-1.0, 0.3, 0.6, 0.0, 0.7, 0.0]).value]
        self.warn_hold_s = float(p('warn_hold_s', 1.5).value)

        lay_path = str(p('layout_file', '').value)
        if not lay_path:
            raise RuntimeError('layout_file parametresi gerekli (launch: layout:=yerlesim_1)')
        self.lay = layout_mod.load(lay_path)
        self.cube = self.lay['kup_kenar_m']
        # robot etrafinda aci sirasiyla (gereksiz J1 donusu olmasin)
        self.objects = sorted(self.lay['nesneler'], key=lambda o: math.atan2(o['y'], o['x']))
        self.survey_only = bool(p('survey_only', False).value)
        self.near_s = float(p('near_s', 2.0).value)
        self.flt_kw = dict(
            pencere_s=float(p('avg_window_s', 0.5).value), oturma_hizi=float(p('settle_rate', 0.15).value),
            oturma_pencere_s=float(p('settle_window_s', 0.5).value),
            min_temas_s=float(p('touch_min_s', 1.0).value), sinir_bandi_c=float(p('hysteresis_c', 0.5).value),
            temas_kaybi=float(p('contact_loss', 0.0375).value),
            uzun_pencere_s=float(p('edge_window_s', 2.0).value))
        self.ambient_param = float(p('ambient_c', -999.0).value)    # -999: gorev basinda olc
        self.ambient_c = None
        # Eklem hiz siniri payi (hiz_siniri.py): kola giden her yorungenin suresi, konum komutunun
        # tepe eklem hizi bu siniri asmayacak sekilde uzatilir (normal hareket / hizli tepki).
        self.peak_speed_max = float(p('joint_peak_speed_max', 0.8).value)
        self.fast_peak_speed_max = float(p('fast_joint_peak_speed_max', 1.0).value)
        if not 0.0 < self.peak_speed_max <= self.fast_peak_speed_max:
            raise ValueError('0 < joint_peak_speed_max <= fast_joint_peak_speed_max olmali')
        self.peak_speed = self.peak_speed_max       # o an gecerli sinir (with_speed degistirir)
        # Zaman asimi: yorunge sonucu duvar saatiyle beklenir, sure simulasyon zamanidir. Simulasyon /
        # duvar saati orani min_sim_rate'in altina dusmedikce hareket zaman asimina dusmez.
        self.min_sim_rate = float(p('min_sim_rate', 0.1).value)
        self.timeout_margin_s = float(p('move_timeout_margin_s', 15.0).value)
        duvar_zaman_asimi(1.0, self.min_sim_rate, self.timeout_margin_s)    # gecersizse ValueError
        self.durma = None       # basarisiz hareketten sonra kolun durmasini izleyen DurmaIzleyici
        self.grip_hedef = None  # son gripper komutu [m] (holding icin)
        self.arm = HizSinirliKol(self.arm, lambda: self.q, lambda: self.peak_speed,
                                 self.hareket_zaman_asimi, self.kol_hareketi_basarisiz)
        self.grip = ZamanAsimliIstemci(self.grip, self.hareket_zaman_asimi)
        self.touch_max_s = float(p('touch_max_s', 8.0).value)
        self.invalid_retries = int(p('invalid_retries', 1).value)
        self.results_dir = os.path.expanduser(str(p('results_dir', '~/rk6_results').value))
        self.run_id = str(p('run_id', '').value) or datetime.now().strftime('%Y%m%d_%H%M%S')

        self.t_lock = threading.Lock()
        self.readings = []      # (sim zamani s, C, gecerli)
        self.last_temp = None
        self.last_valid = False
        self.contact = False
        self.filtre = None      # o anki dokunusun OlcumFiltresi
        self.poses = {}         # model adi -> (x, y, z)
        self.tip_state = {}
        self.create_subscription(Temperature, '/gripper_temperature', self.on_temp, 10)
        self.create_subscription(Bool, '/gripper_contact', self.on_contact, 10)
        self.create_subscription(String, '/gripper_tip/state', self.on_tip_state, 10)
        self.create_subscription(TFMessage, '/thermal/object_poses', self.on_poses, 10)
        self.results = []
        # Video/izleme icin olaylar (JSON): /thermal_pick/event
        self.event_pub = self.create_publisher(String, '/thermal_pick/event', 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.state_pub = self.create_publisher(String, '/thermal/state', latched)
        self.warn_pub = self.create_publisher(String, '/thermal/warning', 10)
        self.durum = Durum.BASLA
        self.gecis_log = []     # (sim s, durum, olay, yeni durum)

        self.handlers = {
            Durum.BASLA: self.st_basla, Durum.SEC: self.st_sec, Durum.YAKLAS: self.st_yaklas,
            Durum.DOKUN_OLC: self.st_dokun_olc, Durum.GECERSIZ: self.st_gecersiz,
            Durum.SINIFLANDIR: self.st_siniflandir, Durum.TEPKI_TASI: self.st_tepki_tasi,
            Durum.TEPKI_SOGUK_UYARI: self.st_soguk_uyari, Durum.TEPKI_SICAK_UYARI: self.st_sicak_uyari,
            Durum.HATA: self.st_hata, Durum.EVE_DON: self.st_eve_don}
        self.idx = -1
        self.cur = None         # o anki nesne
        self.row = None
        self.retries = 0
        self.lv = None

    def event(self, kind, **kw):
        kw['type'] = kind
        self.event_pub.publish(String(data=json.dumps(kw, ensure_ascii=False)))

    def warn(self, text):
        self.warn_pub.publish(String(data=text))
        self.get_logger().warning(f'UYARI: {text}')
        self.event('warning', text=text, obj=self.cur['ad'] if self.cur else None)

    # ---------------- sensor / poz ----------------
    def on_temp(self, msg):
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        valid = msg.variance >= 0.0          # thermal_monitor: variance -1 = olcum gecersiz
        with self.t_lock:
            self.readings.append((t, float(msg.temperature), valid))
            self.readings = self.readings[-2000:]
            self.last_temp = float(msg.temperature)
            self.last_valid = valid
            if self.filtre is not None:
                self.filtre.ekle(t, float(msg.temperature), valid)

    def on_contact(self, msg):
        self.contact = bool(msg.data)

    def on_tip_state(self, msg):
        self.tip_state = json.loads(msg.data)

    def on_poses(self, msg):
        for tr in msg.transforms:
            t = tr.transform.translation
            self.poses[tr.child_frame_id.split('::')[-1]] = (t.x, t.y, t.z)

    def obj_pose(self, obj):
        return self.poses.get(layout_mod.model_name(obj))

    def on_joint(self, msg):
        """Manipulator eklem konumlarini saklar; burada ayrica, basarisiz bir hareketten sonra kol
        durdu mu diye eklem hizlari izlenir (yalniz self.durma kuruluyken)."""
        super().on_joint(msg)
        izl = self.durma
        if izl is None or len(msg.velocity) < len(msg.name):
            return
        idx = {n: i for i, n in enumerate(msg.name)}
        if all(n in idx for n in JOINT_NAMES):
            t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            izl.ekle(t, [msg.velocity[idx[n]] for n in JOINT_NAMES])

    # ---------------- zaman asimi / basarisiz hareket ----------------
    def hareket_zaman_asimi(self, sure_s):
        """Yorunge sonucu icin duvar saati zaman asimi [s] (sure_s simulasyon zamani)."""
        return duvar_zaman_asimi(sure_s, self.min_sim_rate, self.timeout_margin_s)

    def kol_hareketi_basarisiz(self, msg):
        """Basarisiz her kol hareketinden sonra (HizSinirliKol cagirir): kolun durmasini bekle,
        sonra planlanan eklem durumunu (self.q) gercek konumdan tazele.

        Hareket kodu self.q'yu yalniz basarida gunceller; iptal edilen yorungeden sonra self.q
        hareketin BASLADIGI yerde kalir, kol ise yolun ortasindadir. Sonraki yorunge o eski degerden
        planlanirsa sure uzatilmaz ve komut sicrar (olculen: 2.4-2.8 rad, "out of limits").
        Bekleme sinirlidir: DURMA_EN_COK_S simulasyon zamani, duvar saatiyle bunun 1 / min_sim_rate kati.
        """
        if not rclpy.ok():
            return
        t0 = self.sim_now()
        izl = DurmaIzleyici(DURMA_HIZI, DURMA_ORNEK, t_baslangic=t0)
        self.durma = izl
        t_duvar = time.monotonic() + DURMA_EN_COK_S / self.min_sim_rate
        try:
            while (rclpy.ok() and not izl.durdu and self.sim_now() - t0 < DURMA_EN_COK_S
                   and time.monotonic() < t_duvar):
                time.sleep(0.02)
        finally:
            self.durma = None
        with self.lock:
            q = None if self.q_arm is None else self.q_arm.copy()
        if q is None:
            return
        sapma = float(np.max(np.abs(q - np.asarray(self.q)))) if self.q is not None else float('nan')
        self.q = q
        hiz = float('nan') if izl.son_hiz is None else izl.son_hiz
        self.get_logger().warning(
            f'  kol hareketi basarisiz ({msg}); kol {"durdu" if izl.durdu else "DURMADI"} '
            f'({self.sim_now() - t0:.2f} s sim, {izl.ornek} ornek, son hiz {hiz:.3f} rad/s); eklem durumu '
            f'gercek konumdan tazelendi (plandan sapma {sapma:.3f} rad)')

    def gripper(self, pos, label, duration=1.5):
        super().gripper(pos, label, duration)
        self.grip_hedef = float(pos)

    def holding(self):
        """Elde nesne var mi. Manipulator yalniz parmak acikligina bakar (held_min'den genis);
        ACIK parmaklar da bundan genistir. Son gripper komutu acma idiyse ve basardiysa elde nesne
        yoktur: HATA durumundaki guvenli birakma, kolun durdugu yerden yere inmeye calismaz."""
        acildi = (self.grip_hedef is not None and self.grip_hedef >= self.held_min
                  and self.grip.son_basarili)
        return (not acildi) and super().holding()

    def go_home(self):
        """Manipulator.go_home hareket basarisiz olsa da self.q'ya HOME yazar; basarisizsa gercek
        konum geri yazilir (kol_hareketi_basarisiz kolun durmasini zaten bekledi)."""
        super().go_home()
        if not self.arm.son_basarili:
            with self.lock:
                if self.q_arm is not None:
                    self.q = self.q_arm.copy()

    def tip_distance_mm(self):
        """Iki parmak sensorunun en yakin nesneye uzakligi [mm] (sol, sag)."""
        st = self.tip_state
        return tuple(round(st.get(k, {}).get('distance', -1.0) * 1000, 1) for k in ('left', 'right'))

    def sim_now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def wait_sim(self, seconds):
        t_end = self.sim_now() + seconds
        while self.sim_now() < t_end:
            self._alive()
            time.sleep(0.02)

    def mean_last(self, span=0.3):
        """Gecerliligine bakmadan son okumalarin ortalamasi (yalniz tablo: uzak / yakin okuma)."""
        now = self.sim_now()
        with self.t_lock:
            vals = [v for t, v, _ in self.readings if now - span <= t <= now]
        if not vals:
            raise RuntimeError('sicaklik olcumu yok; /gripper_temperature yayinlaniyor mu?')
        return float(np.mean(vals))

    def with_speed(self, factor):
        """Hareket hizini gecici olarak factor kat artirir (geri almak icin dondurulen fonksiyon).
        Sureler factor'e bolunur; factor > 1 iken komut tepe hizi siniri hizli tepki sinirina
        (fast_joint_peak_speed_max) cikar. Uzun eklem hareketlerinde sureyi bu sinir belirler."""
        saved = (self.segment_s, self.linear_s, self.peak_speed)
        self.segment_s /= factor
        self.linear_s /= factor
        if factor > 1.0:
            self.peak_speed = self.fast_peak_speed_max

        def restore():
            self.segment_s, self.linear_s, self.peak_speed = saved
        return restore

    def retreat_up(self, x, y, z_up, label, duration=None):
        """Dik yukari geri cekil: once yaklasma yuksekliginin 3 cm ustu, IK yoksa yaklasma yuksekligi."""
        for extra in (0.03, 0.0):
            try:
                self.linear([x, y, z_up + extra], label, duration=duration)
                return
            except RuntimeError as ex:
                self.get_logger().warning(f'  {label}: +{extra * 100:.0f} cm olmadi ({ex})')
        raise RuntimeError(f'{label}: geri cekilme icin IK yok')

    def goto_joints(self, q, label):
        self._alive()
        self.status = label
        ok, msg = self.arm.move(q, self.move_time(q))
        self.get_logger().info(f'  {label}: {msg}')
        if not ok:
            raise RuntimeError(f'{label}: hareket basarisiz ({msg})')
        self.q = np.array(q, dtype=float)

    # ---------------- durum makinesi ----------------
    def set_state(self, durum):
        self.durum = durum
        ad = self.cur['ad'] if self.cur else ''
        self.state_pub.publish(String(data=json.dumps(
            {'durum': durum.value, 'nesne': ad, 't': round(self.sim_now(), 3)}, ensure_ascii=False)))
        self.event('state', state=durum.value, obj=ad)

    def run(self):
        self.t0_sim = self.t0_wall = None
        self.set_state(Durum.BASLA)
        try:
            while self.durum != Durum.BITTI:
                olay = self.handlers[self.durum]()
                yeni = sonraki(self.durum, olay)
                self.gecis_log.append((round(self.sim_now(), 3), self.durum.value, olay.value, yeni.value))
                self.get_logger().info(f'[durum] {self.durum.value} --{olay.value}--> {yeni.value}')
                self.set_state(yeni)
        except Exception:  # noqa: BLE001  (yalniz baglam kapandiysa TaskAborted'e cevrilir)
            # Ctrl+C: baglam kapandiktan sonraki yayin (durum / olay konusu) RCLError verir. Bu bir
            # kapanistir (run_node TaskAborted'i sessizce gecer); baglam gecerliyse gercek hatadir.
            if rclpy.ok():
                raise
            raise TaskAborted() from None
        finally:
            self.save_results()
        return True

    def st_basla(self):
        # wait_ready /joint_states'i 15 s (duvar saati) bekler; simulasyon gec acilirsa (pencere,
        # kameralar) gorev baslamadan dusmesin diye once burada beklenir
        t_end = time.monotonic() + HAZIRLIK_EN_COK_S
        while self.q_arm is None and rclpy.ok() and time.monotonic() < t_end:
            time.sleep(0.05)
        if not self.wait_ready():
            return Olay.HAZIR_DEGIL
        t_end = time.monotonic() + 30.0
        while self.sim_now() <= 0.0 and time.monotonic() < t_end:   # /clock gelmeden sure olculmesin
            time.sleep(0.05)
        self.t0_sim, self.t0_wall = self.sim_now(), time.monotonic()
        self.measure_ambient()
        mode = 'yalnizca olcum' if self.survey_only else 'olc, sinifla, tepki ver'
        self.get_logger().info(f'{len(self.objects)} nesne ({self.lay["ad"]}), mod: {mode}; '
                               f'sinirlar {self.edges} C')
        # ("zaman asimi" sozu bilerek yok: loglarda bu soz yalniz gercek zaman asiminda gecsin)
        self.get_logger().info(f'hareket sonucu en cok sure / {self.min_sim_rate:g} + '
                               f'{self.timeout_margin_s:g} s (duvar saati) beklenir; komut tepe hizi '
                               f'en cok {self.peak_speed_max:g} / {self.fast_peak_speed_max:g} rad/s')
        self.event('start', n=len(self.objects), edges=self.edges, survey_only=self.survey_only,
                   layout=self.lay['ad'])
        return Olay.HAZIR

    def measure_ambient(self):
        """Temas kaybi duzeltmesi icin oda sicakligi: gorev basinda, parmaklar hicbir nesneye
        yakin degilken 1 s ortalama (ambient_c parametresi verilmisse o kullanilir)."""
        lay_amb = self.lay['ortam_c']
        if self.ambient_param > -273.0:
            self.ambient_c, src = self.ambient_param, 'parametre'
        else:
            try:
                self.wait_sim(1.0)
                self.ambient_c, src = self.mean_last(1.0), 'olculdu (1 s, temassiz)'
            except RuntimeError as ex:
                self.ambient_c, src = lay_amb, f'yerlesim dosyasi ({ex})'
        if abs(self.ambient_c - lay_amb) > 3.0:
            self.get_logger().warning(f'olculen oda sicakligi {self.ambient_c:.2f} C, yerlesimdeki '
                                      f'{lay_amb:.1f} C den cok farkli')
        self.flt_kw['ortam_c'] = self.ambient_c
        self.get_logger().info(f'oda sicakligi {self.ambient_c:.2f} C ({src}); temas kaybi k = '
                               f'{self.flt_kw["temas_kaybi"]}')

    def st_sec(self):
        if self.row is not None:
            self.finish_row()
        self.idx += 1
        if self.idx >= len(self.objects):
            self.cur = None
            return Olay.NESNE_KALMADI
        o = self.objects[self.idx]
        self.cur, self.retries, self.lv = o, 0, None
        self.row = {'nesne': o['ad'], 'gercek_C': o['sicaklik_c'], 'gercek_sinif': layout_mod.true_level(
            o, self.edges, self.names), 'x': o['x'], 'y': o['y'], 'alma_hata': 0, 'birakma_hata': 0,
            '_t0': self.sim_now()}
        return Olay.NESNE_VAR

    def st_yaklas(self):
        o, row = self.cur, self.row
        x, y, yaw = o['x'], o['y'], math.radians(o['yaw_deg'])
        live = self.obj_pose(o)
        if live is not None:                # nesne biraz kaymis olabilir: canli konum
            x, y = live[0], live[1]
        try:
            self.set_status(f'[{o["ad"]}] ustune gidiliyor')
            self.event('approach', obj=o['ad'], i=self.idx)
            z_up, q_up = self.approach_height(x, y, yaw)
            self.gripper(self.g_open, 'ac')
            self.goto(x, y, z_up, yaw, f'{o["ad"]} ustu', n_sym=4, q=q_up)
            row.setdefault('uzak_C', self.mean_last())
            # parmaklar acik, nesnenin iki yaninda (dokunmadan): yakin alan (karar icin kullanilmaz)
            self.event('near', obj=o['ad'], i=self.idx)
            self.linear([x, y, self.ground_z + self.grasp_h], 'parmaklar nesnenin yaninda')
            self.wait_sim(self.near_s)
            row.setdefault('yakin_C', self.mean_last())
            row.setdefault('yakin_mm', self.tip_distance_mm())
            self.cxy = (x, y, yaw, z_up)
        except RuntimeError as ex:
            row['hata'] = str(ex)
            return Olay.HAREKET_HATASI
        return Olay.YAKLASILDI

    def st_dokun_olc(self):
        o, row = self.cur, self.row
        self.event('touch', obj=o['ad'], i=self.idx)
        flt = OlcumFiltresi(self.edges, **self.flt_kw)
        with self.t_lock:
            self.filtre = flt
        try:
            self.gripper(self.g_close, 'kapat (dokun)', duration=1.0)
        except RuntimeError as ex:
            row['hata'] = str(ex)
            return Olay.HAREKET_HATASI
        t_start = self.sim_now()
        while True:
            self._alive()
            now = self.sim_now()
            with self.t_lock:
                settled = flt.oturdu(now) and not flt.uzat_gerekli(now)   # sinirdaysa 2 s'ye uzat
                started = flt.t_ilk_gecerli
            if settled or now - t_start > self.touch_max_s or (
                    started is None and now - t_start > self.touch_max_s / 2):
                break
            time.sleep(0.02)
        now = self.sim_now()
        with self.t_lock:
            self.filtre = None
            dec = flt.karar(now)
            # gecersiz/gecerli ornek sayilari TUM dokunus denemeleri boyunca biriktirilir
            row['n_gecerli'] = row.get('n_gecerli', 0) + len(flt.gecerli)
            row['n_gecersiz'] = row.get('n_gecersiz', 0) + flt.n_gecersiz
            row.setdefault('denemeler', []).append(
                {'n_gecerli': len(flt.gecerli), 'n_gecersiz': flt.n_gecersiz, 'temas_mm': self.tip_distance_mm()})
            row.update(oturdu=flt.t_oturma is not None,
                       oturma_s=(flt.t_oturma - flt.t_ilk_gecerli) if flt.t_oturma else float('nan'),
                       olcum_s=(now - flt.t_ilk_gecerli) if flt.t_ilk_gecerli else float('nan'),
                       karar_pencere_s=dec[4] if dec else None,
                       std_C=flt.std(now, dec[4] if dec else None), temas_mm=self.tip_distance_mm())
        if dec is None:
            return Olay.OLCUM_GECERSIZ
        self.decision = dec
        return Olay.OLCUM_GECERLI

    def st_gecersiz(self):
        o, row = self.cur, self.row
        x, y, _, z_up = self.cxy
        self.warn(f'{o["ad"]}: olcum GECERSIZ (algilama alaninda nesne yok / iki parmak temas etmedi; '
                  f'parmak uzakligi {self.tip_distance_mm()} mm)')
        row['gecersiz_sayisi'] = row.get('gecersiz_sayisi', 0) + 1
        try:
            self.gripper(self.g_open, 'ac')
            self.linear([x, y, z_up], 'geri cekil')
        except RuntimeError as ex:
            self.get_logger().error(str(ex))
        if self.retries < self.invalid_retries:
            self.retries += 1
            return Olay.TEKRAR_DENE
        row.update(karar_sinif='gecersiz', tepki='atla', sonuc='olcum gecersiz, nesne atlandi')
        return Olay.ATLA

    def st_siniflandir(self):
        o, row = self.cur, self.row
        lv, temp, sinirda, raw, _ = self.decision
        self.lv = lv
        name = self.names[lv]
        row.update(temas_C=raw, tahmin_C=temp, karar_sinif=name, sinirda=sinirda)
        self.set_status(f'[{o["ad"]}] {temp:.2f} C -> {self.labels[lv]}')
        self.event('decision', obj=o['ad'], i=self.idx, temp=temp, near=row.get('yakin_C'),
                   far=row.get('uzak_C'), settle=row.get('oturma_s'), level=name, level_i=lv,
                   action={Durum.TEPKI_TASI: 'al'}.get(sonraki(Durum.SINIFLANDIR, KADEME_OLAYI[name]),
                                                      'reddet'),
                   zone=self.level_zones[lv])
        return KADEME_OLAYI[name]

    def _survey_release(self):
        x, y, _, z_up = self.cxy
        self.gripper(self.g_open, 'ac (yalnizca olcum)', duration=0.6)
        self.retreat_up(x, y, z_up, 'eli cek')
        self.row.update(tepki='olcum', sonuc='yalnizca olcum')

    def st_tepki_tasi(self):
        o, row, lv = self.cur, self.row, self.lv
        x, y, _, z_up = self.cxy
        try:
            if self.survey_only:
                self._survey_release()
                return Olay.TEPKI_BITTI
            zone = self.level_zones[lv]
            slots = self.zones[zone]
            k = self.zone_used[zone]
            if k >= len(slots):
                self.warn(f'{o["ad"]}: {zone} bolgesi dolu, nesne yerinde birakiliyor')
                self.gripper(self.g_open, 'ac')
                self.linear([x, y, z_up], 'geri cekil')
                row.update(tepki=f'tasi:{zone}', sonuc=f'{zone} bolgesi dolu')
                return Olay.TEPKI_BITTI
            lx, ly = slots[k]
            speed = self.level_speed[lv]
            row.update(tepki=f'tasi:{zone} ({speed:.1f}x)', hedef_x=lx, hedef_y=ly)
            self.event('carry', obj=o['ad'], i=self.idx, zone=zone, speed=speed)
            restore = self.with_speed(speed)
            try:
                self.linear([x, y, z_up], 'kaldir')
                held = self.lifted(o)
                if not held:
                    row['alma_hata'] = 1
                    self.warn(f'{o["ad"]}: ALMA BASARISIZ (nesne kalkmadi), birakiliyor')
                    self.gripper(self.g_open, 'ac')
                    row['sonuc'] = 'alma basarisiz'
                    return Olay.TEPKI_BITTI
                lz_up, lq_up = self.approach_height(lx, ly, 0.0)
                self.goto(lx, ly, lz_up, 0.0, f'{zone} bolgesi ustu', n_sym=4, q=lq_up)
                self.linear([lx, ly, self.ground_z + self.grasp_h + 0.005], 'birakma inisi')
                self.gripper(self.g_open, 'ac (birak)')
                self.event('released', obj=o['ad'], i=self.idx, zone=zone)
                self.linear([lx, ly, lz_up], 'geri cekil')
            finally:
                restore()
            self.zone_used[zone] += 1
            self.wait_sim(0.5)
            ok, err_mm, pos = self.placed_ok(o, lx, ly)
            row.update(konum_hata_mm=err_mm, son_x=pos[0] if pos else None, son_y=pos[1] if pos else None)
            if not ok:
                row['birakma_hata'] = 1
                self.warn(f'{o["ad"]}: BIRAKMA BASARISIZ (hedefe {err_mm} mm)')
            row['sonuc'] = f'{zone} bolgesine birakildi ({lx:.3f}, {ly:.3f})' + ('' if ok else ' [hedef disi]')
        except RuntimeError as ex:
            row['hata'] = str(ex)
            return Olay.HAREKET_HATASI
        return Olay.TEPKI_BITTI

    def lifted(self, o):
        """Kaldirdiktan sonra nesne gercekten kalkti mi: Gazebo pozu (yoksa parmak acikligi)."""
        self.wait_sim(0.3)
        pos = self.obj_pose(o)
        if pos is None:
            return self.check_held()
        up = pos[2] > self.ground_z + self.cube / 2 + 0.02
        self.get_logger().info(f'  nesne z = {pos[2]:.3f} m -> {"kalkti" if up else "KALKMADI"}')
        return up

    def placed_ok(self, o, lx, ly, tol=0.02):
        pos = self.obj_pose(o)
        if pos is None:
            return True, None, None
        err = math.hypot(pos[0] - lx, pos[1] - ly)
        on_ground = pos[2] < self.ground_z + self.cube
        return err <= tol and on_ground, round(err * 1000, 1), pos

    def _stayed(self, o):
        pos = self.obj_pose(o)
        if pos is None:
            return None
        return round(math.hypot(pos[0] - o['x'], pos[1] - o['y']) * 1000, 1)

    def st_soguk_uyari(self):
        """cok soguk: kavramayi birak, YAVASCA kalk, kol SOLA soguk uyari pozu, uyari mesaji."""
        o, row = self.cur, self.row
        x, y, _, z_up = self.cxy
        temp = row['tahmin_C']
        try:
            if self.survey_only:
                self._survey_release()
                return Olay.TEPKI_BITTI
            self.event('reject', obj=o['ad'], i=self.idx)
            self.gripper(self.g_open, 'ac (birak)', duration=1.0)
            self.retreat_up(x, y, z_up, 'yavasca kalk', duration=self.linear_s * 1.5)
            self.warn(f'COK SOGUK: {o["ad"]} {temp:.1f} C (< {self.edges[0]:.0f} C), dokunulmuyor')
            self.goto_joints(self.warn_cold, 'soguk uyari pozu (sol)')
            self.wait_sim(self.warn_hold_s)
            self.goto_joints(HOME, 'home')
            row.update(tepki='uyar_soguk', yer_degisimi_mm=self._stayed(o),
                       sonuc='birakildi, soguk uyari pozu (sol)')
        except RuntimeError as ex:
            row['hata'] = str(ex)
            return Olay.HAREKET_HATASI
        return Olay.TEPKI_BITTI

    def st_sicak_uyari(self):
        """cok sicak: HEMEN birak, HIZLA geri cekil, kol SAGA sicak uyari pozu, uyari mesaji."""
        o, row = self.cur, self.row
        x, y, _, z_up = self.cxy
        temp = row['tahmin_C']
        try:
            if self.survey_only:
                self._survey_release()
                return Olay.TEPKI_BITTI
            self.event('reject', obj=o['ad'], i=self.idx)
            # 0.6 s: parmak komutunun tepe hizi 1.5 x 17.5 mm / 0.6 s = 0.044 m/s (sinir 0.1 m/s);
            # 0.4 s ile 0.066 m/s idi (16 ms'lik guncelleme araliginda limit asilirdi)
            self.gripper(self.g_open, 'ac (hemen)', duration=0.6)
            restore = self.with_speed(self.level_speed[self.lv])
            try:
                self.retreat_up(x, y, z_up, 'hizla geri cekil')
                self.warn(f'COK SICAK: {o["ad"]} {temp:.1f} C (>= {self.edges[-1]:.0f} C), el cekildi')
                self.goto_joints(self.warn_hot, 'sicak uyari pozu (sag)')
            finally:
                restore()
            self.wait_sim(self.warn_hold_s)
            self.goto_joints(HOME, 'home')
            row.update(tepki='uyar_sicak', yer_degisimi_mm=self._stayed(o),
                       sonuc='birakildi, hizla geri cekildi, sicak uyari pozu (sag)')
        except RuntimeError as ex:
            row['hata'] = str(ex)
            return Olay.HAREKET_HATASI
        return Olay.TEPKI_BITTI

    def st_hata(self):
        self.get_logger().error(f'[{self.cur["ad"] if self.cur else "-"}] {self.row.get("hata")}')
        try:
            self.release_safely()
        except RuntimeError as ex:
            self.get_logger().error(f'guvenli birakma: {ex}')
        self.row['sonuc'] = f'HATA: {self.row.get("hata")}'
        self.row.setdefault('karar_sinif', '-')
        return Olay.ATLA

    def st_eve_don(self):
        self.event('home')
        try:
            self.go_home()
            self.gripper(0.0, 'kapat (home)')
        except RuntimeError as ex:
            self.get_logger().error(str(ex))
        self.t1_sim, self.t1_wall = self.sim_now(), time.monotonic()
        self.get_logger().info(
            f'en uzun kol yorungesi {self.arm.en_uzun_sure:.2f} s (sonucu en cok '
            f'{self.hareket_zaman_asimi(self.arm.en_uzun_sure):.1f} s duvar saati beklenir), en uzun '
            f'gripper yorungesi {self.grip.en_uzun_sure:.2f} s')
        self.event('end')
        return Olay.EVDE

    def finish_row(self):
        r = self.row
        r['sure_sim_s'] = round(self.sim_now() - r.pop('_t0'), 2)
        r.setdefault('karar_sinif', '-')
        r['dogru'] = int(r['karar_sinif'] == r['gercek_sinif'])
        self.results.append(r)
        self.row = None

    # ---------------- sonuc tablosu ----------------
    @staticmethod
    def code_hash():
        """rk6_thermal paketindeki Python kaynaklarinin ozeti (sonuc hangi kodla uretildi)."""
        h = hashlib.sha256()
        here = os.path.dirname(os.path.realpath(__file__))
        for f in sorted(glob.glob(os.path.join(here, '*.py'))):
            with open(f, 'rb') as fh:
                h.update(os.path.basename(f).encode() + b'\0' + fh.read())
        return h.hexdigest()[:12]

    def summary(self):
        n = len(self.objects)
        n_ok = sum(r.get('dogru', 0) for r in self.results)
        kup = [r for r in self.results if r.get('gercek_sinif') != 'gecersiz']
        bos = [r for r in self.results if r.get('gercek_sinif') == 'gecersiz']
        t1s = getattr(self, 't1_sim', None) or self.sim_now()
        t1w = getattr(self, 't1_wall', None) or time.monotonic()
        return {
            'run_id': self.run_id, 'yerlesim': self.lay['ad'], 'nesne_sayisi': n,
            'islenen': len(self.results), 'dogru': n_ok, 'dogru_orani': round(n_ok / n, 4) if n else None,
            'kup_sayisi': len(kup), 'kup_dogru': sum(r.get('dogru', 0) for r in kup),
            'bos_hedef_sayisi': len(bos), 'gecersiz_tespit': sum(r.get('dogru', 0) for r in bos),
            'ortam_olculen_C': round(self.ambient_c, 3) if self.ambient_c is not None else None,
            'temas_kaybi_k': self.flt_kw['temas_kaybi'], 'kod_ozeti': self.code_hash(),
            'tarih': datetime.now().isoformat(timespec='seconds'),
            'sure_sim_s': round(t1s - self.t0_sim, 2) if self.t0_sim is not None else None,
            'sure_duvar_s': round(t1w - self.t0_wall, 2) if self.t0_wall is not None else None,
            'alma_hata': sum(r.get('alma_hata', 0) for r in self.results),
            'birakma_hata': sum(r.get('birakma_hata', 0) for r in self.results),
            'gecersiz_olcum': sum(r.get('gecersiz_sayisi', 0) for r in self.results),
            'hareket_hatasi': sum(1 for r in self.results if str(r.get('sonuc', '')).startswith('HATA')),
            'tamamlandi': self.durum == Durum.BITTI or getattr(self, 't1_sim', None) is not None,
            'survey_only': self.survey_only,
        }

    def save_results(self):
        if self.row is not None:
            self.finish_row()
        if not self.results:
            return
        os.makedirs(self.results_dir, exist_ok=True)
        base = os.path.join(self.results_dir, f'soru1_kosu_{self.run_id}')
        cols = ['nesne', 'gercek_C', 'gercek_sinif', 'x', 'y', 'uzak_C', 'yakin_C', 'yakin_mm', 'temas_C',
                'tahmin_C', 'std_C', 'n_gecerli', 'n_gecersiz', 'oturma_s', 'olcum_s', 'karar_pencere_s',
                'oturdu', 'sinirda', 'karar_sinif', 'dogru',
                'tepki', 'alma_hata', 'birakma_hata', 'hedef_x', 'hedef_y', 'son_x', 'son_y',
                'konum_hata_mm', 'yer_degisimi_mm', 'gecersiz_sayisi', 'sure_sim_s', 'sonuc']
        with open(base + '.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
            w.writeheader()
            w.writerows(self.results)
        s = self.summary()
        with open(base + '.json', 'w', encoding='utf-8') as f:
            json.dump({'ozet': s, 'nesneler': self.results, 'gecisler': self.gecis_log}, f,
                      ensure_ascii=False, indent=1, default=str)

        def fmt(v, spec):
            return format(v, spec) if isinstance(v, (int, float)) and not (
                isinstance(v, float) and math.isnan(v)) else ('-' if v in (None, '') else str(v))

        lines = [f'# Soru 1 kosusu {self.run_id} (yerlesim: {self.lay["ad"]})', '',
                 f'Sinirlar [C]: {self.edges}; mod: {"yalnizca olcum" if self.survey_only else "tepkili"}', '',
                 f'- Dogru siniflandirma: **{s["dogru"]}/{s["nesne_sayisi"]}** '
                 f'({fmt(100 * (s["dogru_orani"] or 0), ".1f")} %); kup siniflama {s["kup_dogru"]}/'
                 f'{s["kup_sayisi"]}' + (f', gecersiz olcum tespiti (bos hedef) {s["gecersiz_tespit"]}/'
                                         f'{s["bos_hedef_sayisi"]}' if s['bos_hedef_sayisi'] else ''),
                 f'- Oda sicakligi (duzeltme icin, gorev basinda olculdu): {fmt(s["ortam_olculen_C"], ".2f")} C; '
                 f'temas kaybi k = {s["temas_kaybi_k"]}; kod ozeti {s["kod_ozeti"]}',
                 f'- Gorev suresi: simulasyon {fmt(s["sure_sim_s"], ".1f")} s, duvar saati '
                 f'{fmt(s["sure_duvar_s"], ".1f")} s',
                 f'- Basarisiz alma: {s["alma_hata"]}, basarisiz birakma: {s["birakma_hata"]}, '
                 f'gecersiz olcum: {s["gecersiz_olcum"]}, hareket hatasi: {s["hareket_hatasi"]}', '',
                 '| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | '
                 'Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |',
                 '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        for r in self.results:
            lines.append(f"| {r.get('nesne')} | {fmt(r.get('gercek_C'), '.1f')} | {r.get('gercek_sinif')} | "
                         f"{fmt(r.get('uzak_C'), '.2f')} | {fmt(r.get('yakin_C'), '.2f')} | "
                         f"{fmt(r.get('temas_C'), '.2f')} | {fmt(r.get('tahmin_C'), '.2f')} | "
                         f"{fmt(r.get('oturma_s'), '.2f')} | {fmt(r.get('karar_pencere_s'), '.1f')} | "
                         f"{r.get('karar_sinif', '-')} | {'evet' if r.get('dogru') else 'HAYIR'} | "
                         f"{r.get('tepki', '-')} | {fmt(r.get('sure_sim_s'), '.1f')} | {r.get('sonuc', '-')} |")
        with open(base + '.md', 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        self.get_logger().info('\n' + '\n'.join(lines))
        self.get_logger().info(f'Sonuclar: {base}.csv / .md / .json')

    # ---------------- pencere ----------------
    def camera_frame(self):
        img = super().camera_frame()
        with self.t_lock:
            t, valid = self.last_temp, self.last_valid
        h = img.shape[0]
        cv2.rectangle(img, (0, h - 34), (img.shape[1], h), (0, 0, 0), -1)
        if t is None:
            txt, col = 'parmak ucu sicaklik: bekleniyor', (255, 255, 255)
        else:
            lv = classify(t, self.edges)
            tc = ' TEMAS' if valid else ' (gecersiz)'
            txt, col = f'{self.durum.value} | {t:6.2f} C  {self.labels[lv]}{tc}', LEVEL_COLORS[lv % 5]
        cv2.putText(img, txt, (8, h - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 2)
        return img


def main(args=None):
    rclpy.init(args=args)
    run_node(ThermalPick())


if __name__ == '__main__':
    main()
