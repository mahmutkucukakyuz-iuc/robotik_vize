#!/usr/bin/env python3
"""Parmak ucu sicaklik sensorunun isil + elektrik modeli (ROS'tan bagimsiz).

Gazebo eklentisindeki (rk6_fingertip_thermometer/src/FingertipThermometer.*) modelin birebir Python
karsiligi; virtual_thermometer node'u bunu kullanir.

Isil model (tek dugumlu isil kutle, C = 1):
    dT/dt = G_amb (T_ortam - T) + sum_i G(d_i) (T_i - T)
    d_i : sensor noktasinin i. nesnenin yuzeyine en kisa uzakligi
    G(d): d <= contact_distance (1.5 mm)      -> G_temas = 1/tau_contact - G_amb   (temas iletimi)
          contact_distance < d < near_range   -> G_yakin (1 - d/near_range)^2       (yakin alan)
          d >= near_range (20 mm)              -> 0                                  (yalniz ortam)
    G_amb = 1/tau_ambient, G_yakin = near_gain * G_amb
    Kesin ustel guncelleme: T += (T_denge - T)(1 - exp(-dt sum G)),
    T_denge = (G_amb T_ortam + sum G_i T_i) / (G_amb + sum G_i)

Elektrik zinciri (gercek donanim gibi ham ADC sayisi):
    R   = R0 (1 + r0_error) exp(B (1/T - 1/T0))           NTC (parcanin sabit tolerans hatasi dahil)
    V   = Vs R / (R_sabit + R)                              gerilim bolucu
    ADC = clamp(round(V / Vref (2^bit - 1) + n), 0, 2^bit - 1),  n ~ N(0, sigma_lsb^2)   (Gauss)
"""
import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class ThermalParams:
    tau_ambient: float = 4.0          # dokunmadan ortama donus zaman sabiti [s]
    tau_contact: float = 0.15         # temasta nesneye yaklasma zaman sabiti [s]
    near_gain: float = 1.9            # yakin alan kazanci (G_amb'in kati, d = 0'da)
    near_range: float = 0.02          # yakin alan menzili [m]; bunun otesi yalniz ortam
    contact_distance: float = 0.0015  # temas esigi [m]

    def __post_init__(self):
        self.tau_ambient = max(self.tau_ambient, 1e-3)
        self.tau_contact = min(max(self.tau_contact, 1e-3), self.tau_ambient * 0.999)

    @property
    def g_amb(self):
        return 1.0 / self.tau_ambient

    @property
    def g_contact(self):
        return 1.0 / self.tau_contact - self.g_amb

    @property
    def g_near(self):
        return self.near_gain * self.g_amb

    def coupling(self, d):
        """Nesneye uzakliga gore baglanti katsayisi G(d) [1/s]."""
        if d <= self.contact_distance:
            return self.g_contact
        if d >= self.near_range:
            return 0.0
        s = 1.0 - d / self.near_range
        return self.g_near * s * s


@dataclass
class Electrical:
    supply_v: float = 5.0
    adc_vref: float = 5.0
    adc_bits: int = 10
    r_fixed: float = 10000.0
    r0: float = 10000.0
    beta: float = 3950.0
    t0_c: float = 25.0
    r0_error: float = 0.0             # bu parcanin sabit tolerans hatasi (orn. +0.004 = +%0.4)
    noise_lsb: float = 0.5            # ADC Gauss gurultusu standart sapmasi [LSB]

    @property
    def adc_max(self):
        return (1 << self.adc_bits) - 1

    def adc_counts(self, temp_c, rng=None):
        """Sensor elemaninin sicakligindan ham ADC sayisi (gurultu dahil, rng None ise gurultusuz)."""
        tk = temp_c + 273.15
        t0k = self.t0_c + 273.15
        r = self.r0 * (1.0 + self.r0_error) * math.exp(self.beta * (1.0 / tk - 1.0 / t0k))
        v = self.supply_v * r / (self.r_fixed + r)
        counts = v / self.adc_vref * self.adc_max
        if rng is not None and self.noise_lsb > 0:
            counts += rng.normal(0.0, self.noise_lsb)
        return float(min(max(round(counts), 0), self.adc_max))


def quat_rotate_inverse(q, v):
    """Birim kuaterniyon q = (x, y, z, w) ile v'yi ters dondurur (R^T v)."""
    x, y, z, w = q
    # R^T v = conj(q) v q
    vx, vy, vz = v
    # t = 2 * cross(-q.xyz, v)
    tx = 2.0 * (-y * vz + z * vy)
    ty = 2.0 * (-z * vx + x * vz)
    tz = 2.0 * (-x * vy + y * vx)
    return (vx + w * tx + (-y * tz + z * ty),
            vy + w * ty + (-z * tx + x * tz),
            vz + w * tz + (-x * ty + y * tx))


def box_distance(point, center, quat, size):
    """Noktanin donuk kutu yuzeyine en kisa uzakligi [m] (icindeyse 0).
    point, center: (x, y, z) dunya; quat: kutunun yonelimi (x, y, z, w); size: kenarlar (sx, sy, sz)."""
    p = quat_rotate_inverse(quat, (point[0] - center[0], point[1] - center[1], point[2] - center[2]))
    q = [max(abs(p[i]) - size[i] / 2.0, 0.0) for i in range(3)]
    return math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)


@dataclass
class FingertipSensor:
    """Bir parmak ucu sensoru: isil durum + elektrik zinciri."""
    thermal: ThermalParams = field(default_factory=ThermalParams)
    electrical: Electrical = field(default_factory=Electrical)
    temp_c: float = None              # sensor elemaninin sicakligi (ilk adimda ortama esitlenir)
    distance: float = -1.0            # en yakin nesneye uzaklik [m] (-1: nesne yok)
    contact: bool = False

    def step(self, dt, ambient_c, objects):
        """dt kadar ilerlet. objects: [(uzaklik_m, sicaklik_C), ...]."""
        if self.temp_c is None:
            self.temp_c = ambient_c
        g_sum, weighted, d_min = 0.0, 0.0, math.inf
        for d, t in objects:
            d_min = min(d_min, d)
            g = self.thermal.coupling(d)
            g_sum += g
            weighted += g * t
        self.distance = d_min if math.isfinite(d_min) else -1.0
        self.contact = math.isfinite(d_min) and d_min <= self.thermal.contact_distance
        if dt <= 0.0:
            return self.temp_c
        g_tot = self.thermal.g_amb + g_sum
        t_eq = (self.thermal.g_amb * ambient_c + weighted) / g_tot
        self.temp_c += (t_eq - self.temp_c) * (1.0 - math.exp(-dt * g_tot))
        return self.temp_c

    def adc(self, rng=None):
        return self.electrical.adc_counts(self.temp_c if self.temp_c is not None else 20.0, rng)


def equilibrium_c(thermal, ambient_c, d, obj_c):
    """Tek nesne icin sabit uzaklikta denge okumasi [C] (rapor/test icin)."""
    g = thermal.coupling(d)
    return (thermal.g_amb * ambient_c + g * obj_c) / (thermal.g_amb + g)


def make_rng(seed=None):
    return np.random.default_rng(seed)
