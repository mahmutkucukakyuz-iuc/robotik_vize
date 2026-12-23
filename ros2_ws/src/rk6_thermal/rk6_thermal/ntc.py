#!/usr/bin/env python3
"""NTC termistor + gerilim bolucu + ADC: sicaklik <-> ADC sayisi donusumu (ROS'tan bagimsiz).

Devre (varsayilan 5 V):
    Vs (5 V) ── R_sabit (10 kOhm) ──┬── ADC girisi
                                    NTC (10 kOhm @ 25 C, B = 3950)
                                    │
                                   GND
    V_adc = Vs * R_ntc / (R_sabit + R_ntc)
    ADC   = round(V_adc / V_ref * (2^bit - 1))          (10 bit: 0..1023)

Yazilimin yaptigi (ters yon):
    R_ntc = R_sabit * ADC / (ADC_max - ADC)              (Vs = V_ref ise; degilse oranli)
    1/T   = 1/T0 + ln(R_ntc / R0) / B                    (Beta denklemi, T Kelvin)

Ayni denklemler C++ sensor eklentisinde (rk6_fingertip_thermometer) ileri yonde kullanilir.
"""
import math
from dataclasses import dataclass


@dataclass
class NtcCircuit:
    supply_v: float = 5.0      # bolucu besleme gerilimi [V]
    adc_vref: float = 5.0      # ADC referans gerilimi [V]
    adc_bits: int = 10
    r_fixed: float = 10000.0   # sabit direnc [Ohm]
    r0: float = 10000.0        # NTC'nin T0'daki direnci [Ohm]
    beta: float = 3950.0       # B sabiti [K]
    t0_c: float = 25.0         # R0'in olculdugu sicaklik [C]

    @property
    def adc_max(self):
        return (1 << self.adc_bits) - 1

    def r_ntc(self, temp_c):
        t = temp_c + 273.15
        t0 = self.t0_c + 273.15
        return self.r0 * math.exp(self.beta * (1.0 / t - 1.0 / t0))

    def adc_from_temp(self, temp_c, quantize=True):
        """Ileri yon (donanim): sicaklik -> ADC sayisi."""
        r = self.r_ntc(temp_c)
        v = self.supply_v * r / (self.r_fixed + r)
        x = v / self.adc_vref * self.adc_max
        x = min(max(x, 0.0), float(self.adc_max))
        return int(round(x)) if quantize else x

    def temp_from_adc(self, adc):
        """Ters yon (yazilim): ADC sayisi -> sicaklik [C]. Uc degerlerde (0 ya da tam olcek)
        sensor kopuk ya da kisa devre sayilir ve None doner."""
        if adc <= 0 or adc >= self.adc_max:
            return None
        v = adc / self.adc_max * self.adc_vref
        if v >= self.supply_v:
            return None
        r = self.r_fixed * v / (self.supply_v - v)
        t0 = self.t0_c + 273.15
        inv_t = 1.0 / t0 + math.log(r / self.r0) / self.beta
        return 1.0 / inv_t - 273.15

    def step_c(self, temp_c):
        """Bu sicaklikta bir ADC adiminin karsiligi [C] (cozunurluk)."""
        a = self.adc_from_temp(temp_c, quantize=False)
        lo = self.temp_from_adc(math.floor(a)) if math.floor(a) > 0 else None
        hi = self.temp_from_adc(math.floor(a) + 1) if math.floor(a) + 1 < self.adc_max else None
        return None if lo is None or hi is None else abs(hi - lo)

    def reading_std_c(self, temp_c, noise_lsb=0.5):
        """Tek sensor okumasinin bu sicakliktaki standart sapmasi [C]: ADC Gauss gurultusu
        (noise_lsb) + nicemleme (1/12 LSB^2), ADC adiminin sicaklik karsiligiyla carpilir.
        Olcek disinda (step_c None) None doner."""
        step = self.step_c(temp_c)
        if step is None:
            return None
        return math.sqrt(noise_lsb ** 2 + 1.0 / 12.0) * step
