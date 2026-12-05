// rk6 final projesi: Gazebo icin yeni sensor tipi "fingertip_thermometer".
//
// Gercek karsiligi: parmak pedine gomulu kucuk bir termistor (insan parmak ucu gibi).
// Sensor bir isil kutle olarak modellenir (tek dugum). Sicakligi su denklemle degisir:
//
//   C dT/dt = G_amb (T_ortam - T) + sum_i G_i(d_i) (T_i - T)
//
//   d_i       : sensor noktasinin, sicakligi verilmis i. nesnenin yuzeyine en kisa uzakligi
//   G_i(d)    : d <= contact_distance  -> G_temas         (iletim; parmak nesneye degiyor)
//               d <  near_range        -> G_yakin (1 - d/near_range)^2  (yakin alan: isinim + konveksiyon)
//               d >= near_range        -> 0               (uzaktaysa yalniz ortam sicakligi)
//
// Parametreler zaman sabitleriyle verilir (C = 1 alinir):
//   tau_ambient  : dokunmadan ortama donus zaman sabiti [s]   -> G_amb   = 1 / tau_ambient
//   tau_contact  : temasta nesneye yaklasma zaman sabiti [s]  -> G_temas = 1 / tau_contact - G_amb
//   near_gain    : yakin alan kazanci, G_amb'in kati (d = 0'da) -> G_yakin = near_gain * G_amb
// Denge degeri (sabit kosulda): T = (G_amb T_ortam + sum G_i T_i) / (G_amb + sum G_i)
// Temasta okuma nesneden biraz ortama dogru sapar (tau_contact / tau_ambient kadar), gercek
// termistorde oldugu gibi.
// Tum adimlarda kesin ustel guncelleme kullanilir: T += (T_denge - T)(1 - exp(-dt sum G)).
//
// Elektrik zinciri (gercek donanim gibi; sensor sicaklik degil ham ADC sayisi verir):
//   Vs (5 V) -- R_sabit (10 kOhm) --+-- ADC girisi (10 bit, Vref 5 V)
//                                   NTC: R = R0 (1 + r0_error) exp(B (1/T - 1/T0))
//                                   |
//                                  GND
//   ADC = round(Vs R / (R_sabit + R) / Vref * (2^bit - 1) + gurultu[LSB])
// Sicakliga ceviri ROS tarafinda yapilir (rk6_thermal/ntc_converter, nominal degerlerle).
//
// SDF (URDF'te <gazebo reference="parmak_linki"> icinde):
//   <sensor name="parmak_isi" type="custom" gz:type="fingertip_thermometer">
//     <update_rate>20</update_rate>
//     <topic>gripper_tip/left</topic>
//     <gz:fingertip_thermometer>
//       <tau_ambient>4</tau_ambient> <tau_contact>0.15</tau_contact>
//       <near_gain>1.9</near_gain> <near_range>0.02</near_range>
//       <contact_distance>0.0015</contact_distance>
//       <electrical>
//         <supply_v>5.0</supply_v> <adc_vref>5.0</adc_vref> <adc_bits>10</adc_bits>
//         <r_fixed>10000</r_fixed> <r0>10000</r0> <beta>3950</beta> <t0>25</t0>
//         <r0_error>0.004</r0_error>          <!-- bu parcanin sabit tolerans hatasi -->
//         <noise type="gaussian"><mean>0</mean><stddev>0.5</stddev></noise>  <!-- LSB -->
//       </electrical>
//     </gz:fingertip_thermometer>
//   </sensor>
//
// Yayinlanan gz konulari:
//   <topic>/adc                gz.msgs.Double  ham ADC sayisi (0 .. 2^bit - 1)
//   <topic>/ideal_temperature  gz.msgs.Double  sensor elemaninin gercek sicakligi [C]
//                              (yalnizca simulasyon tanilamasi; gercek donanimda yoktur)
//   <topic>/contact            gz.msgs.Double  1 = sicakligi verilmis bir nesneye temas var
//   <topic>/distance           gz.msgs.Double  en yakin sicakligi verilmis nesneye uzaklik [m]
#ifndef RK6_FINGERTIP_THERMOMETER_HH_
#define RK6_FINGERTIP_THERMOMETER_HH_

#include <chrono>
#include <string>

#include <gz/sensors/Sensor.hh>
#include <gz/sensors/SensorTypes.hh>
#include <gz/transport/Node.hh>
#include <sdf/Sensor.hh>

namespace rk6
{
class FingertipThermometer : public gz::sensors::Sensor
{
 public:
  bool Load(const sdf::Sensor &_sdf) override;
  using gz::sensors::Sensor::Update;
  bool Update(const std::chrono::steady_clock::duration &_now) override;

  // Isil durumu dt kadar ilerletir. couplingSum = sum G_i, weighted = sum G_i T_i (Kelvin)
  void Step(double _dt, double _ambientK, double _couplingSum, double _weightedK);
  void SetContact(bool _contact, double _distance);

  // Nesneye uzakliga gore baglanti katsayisi G(d) [1/s]
  double Coupling(double _d) const;
  // Sensor elemaninin sicakligindan ADC sayisi (NTC + gerilim bolucu + ADC, gurultu dahil)
  double AdcCounts(double _tempK);
  double ContactDistance() const { return this->contactDistance; }
  bool Initialized() const { return this->initialized; }
  void InitTemperature(double _tempK) { this->tempK = _tempK; this->initialized = true; }

 private:
  gz::transport::Node node;
  gz::transport::Node::Publisher pubAdc, pubTemp, pubContact, pubDistance;
  gz::sensors::NoisePtr noise;
  double tauAmbient{10.0};
  double tauContact{0.6};
  double nearGain{1.9};
  double nearRange{0.02};
  double contactDistance{0.0015};
  // elektrik: 5 V gerilim bolucu, 10 kOhm NTC (B 3950), 10 bit ADC
  double supplyV{5.0};
  double adcVref{5.0};
  int adcBits{10};
  double rFixed{10000.0};
  double r0{10000.0};
  double beta{3950.0};
  double t0K{298.15};
  double r0Error{0.0};
  double gAmb{0.1}, gContact{1.57}, gNear{0.19};
  bool initialized{false};
  double tempK{293.15};
  bool contact{false};
  double distance{-1.0};
};
}  // namespace rk6

#endif
