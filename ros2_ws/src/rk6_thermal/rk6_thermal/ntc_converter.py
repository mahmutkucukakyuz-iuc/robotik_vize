#!/usr/bin/env python3
"""ntc_converter: parmak ucu sensorlerinin ham ADC sayisini sicakliga cevirir (yazilim tarafi).

Gercek donanimda mikrodenetleyicinin yapacagi isi yapar: ADC sayisi -> NTC direnci -> Beta
denklemiyle sicaklik. Yalnizca parcanin NOMINAL degerlerini bilir (config/ntc_5v.yaml); parcanin
gercek tolerans hatasini bilmez, bu yuzden kucuk bir sapma kalir (gercekte oldugu gibi).

Abone:  /gripper_tip/<side>/adc            std_msgs/Float64  ham ADC sayisi
Yayin:  /gripper_tip/<side>/temperature    std_msgs/Float64  sicaklik [C]
        /gripper_tip/<side>/ntc_ohm        std_msgs/Float64  hesaplanan NTC direnci [Ohm]
Gecersiz okuma (ADC 0 ya da tam olcek: sensor kopuk ya da kisa devre) yayinlanmaz, uyari verilir.

Parametreler (config/ntc_5v.yaml): supply_v, adc_vref, adc_bits, r_fixed, r0, beta, t0_c, sides
"""
import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import Float64

from rk6_thermal.ntc import NtcCircuit


class NtcConverter(Node):
    def __init__(self):
        super().__init__('ntc_converter')
        p = self.declare_parameter
        self.c = NtcCircuit(
            supply_v=float(p('supply_v', 5.0).value), adc_vref=float(p('adc_vref', 5.0).value),
            adc_bits=int(p('adc_bits', 10).value), r_fixed=float(p('r_fixed', 10000.0).value),
            r0=float(p('r0', 10000.0).value), beta=float(p('beta', 3950.0).value),
            t0_c=float(p('t0_c', 25.0).value))
        sides = list(p('sides', ['left', 'right']).value)
        self.pubs = {}
        for s in sides:
            self.pubs[s] = (self.create_publisher(Float64, f'/gripper_tip/{s}/temperature', 10),
                            self.create_publisher(Float64, f'/gripper_tip/{s}/ntc_ohm', 10))
            self.create_subscription(Float64, f'/gripper_tip/{s}/adc', self._cb(s), qos_profile_sensor_data)
        self.bad = {s: 0 for s in sides}
        c = self.c
        self.get_logger().info(
            f'NTC cevirici: {c.supply_v} V bolucu, R_sabit {c.r_fixed:.0f} Ohm, NTC {c.r0:.0f} Ohm @ '
            f'{c.t0_c} C, B {c.beta:.0f}, ADC {c.adc_bits} bit / {c.adc_vref} V; '
            f'cozunurluk 25 C: {c.step_c(25.0):.3f} C, 85 C: {c.step_c(85.0):.3f} C')

    def _cb(self, side):
        def cb(msg):
            adc = int(round(msg.data))
            t = self.c.temp_from_adc(adc)
            if t is None:
                self.bad[side] += 1
                if self.bad[side] % 40 == 1:
                    self.get_logger().warning(f'{side}: ADC {adc} gecersiz (sensor kopuk ya da kisa devre?)')
                return
            v = adc / self.c.adc_max * self.c.adc_vref
            r = self.c.r_fixed * v / (self.c.supply_v - v)
            pt, pr = self.pubs[side]
            pt.publish(Float64(data=t))
            pr.publish(Float64(data=r if math.isfinite(r) else -1.0))
        return cb


def main(args=None):
    rclpy.init(args=args)
    node = NtcConverter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
