// rk6 final projesi: Gazebo icin yeni sensor tipi "ir_thermometer".
//
// Gercek karsiligi: MLX90614 gibi tek noktali, temassiz kizilotesi (IR) termometre.
// Sensor, +x ekseni boyunca bakan dar bir gorus konisi (FOV) icindeki yuzeylerin ortalama
// sicakligini olcer. Koni icine esit dagilimli isinlar atilir; her isin sicakligi verilmis
// (gz-sim-thermal-system) en yakin nesneye carparsa o nesnenin sicakligini, carpmazsa ortam
// sicakligini alir. Olcum = isinlarin ortalamasi (nesne gorus alanini doldurmuyorsa ortamla
// karisir, gercek sensorde oldugu gibi) + gurultu, sonra cozunurluge yuvarlanir.
//
// SDF kullanimi (URDF'te <gazebo reference="..."> icinde):
//   <sensor name="gripper_ir" type="custom" gz:type="ir_thermometer">
//     <update_rate>10</update_rate>
//     <topic>gripper_ir/temperature</topic>
//     <gz:ir_thermometer>
//       <fov>0.1745</fov>             <!-- tam koni acisi [rad] (10 derece) -->
//       <rings>4</rings>              <!-- merkez + 4 halka (6, 12, 18, 24 isin) -->
//       <min_range>0.0</min_range>    <!-- [m] -->
//       <max_range>1.0</max_range>    <!-- [m] -->
//       <resolution>0.02</resolution> <!-- [C] -->
//       <ambient>293.15</ambient>     <!-- [K], verilmezse dunyanin <atmosphere> sicakligi -->
//       <noise type="gaussian"><mean>0</mean><stddev>0.1</stddev></noise>
//     </gz:ir_thermometer>
//   </sensor>
//
// Yayinlanan gz konulari:
//   <topic>            gz.msgs.Double  olculen sicaklik [C]
//   <topic>/coverage   gz.msgs.Double  isinlarin sicakligi verilmis bir nesneye carpan orani [0..1]
//   <topic>/range      gz.msgs.Double  merkez isinin nesneye uzakligi [m] (carpmazsa -1)
#ifndef RK6_IR_THERMOMETER_HH_
#define RK6_IR_THERMOMETER_HH_

#include <chrono>
#include <string>

#include <gz/sensors/Sensor.hh>
#include <gz/sensors/SensorTypes.hh>
#include <gz/transport/Node.hh>
#include <sdf/Sensor.hh>

namespace rk6
{
class IrThermometer : public gz::sensors::Sensor
{
 public:
  bool Load(const sdf::Sensor &_sdf) override;
  using gz::sensors::Sensor::Update;
  bool Update(const std::chrono::steady_clock::duration &_now) override;

  // Sistem eklentisi her olcum aninda ham sonucu verir (gurultu/yuvarlama Update'te)
  void SetMeasurement(double _tempC, double _coverage, double _range);

  double Fov() const { return this->fov; }
  int Rings() const { return this->rings; }
  double MinRange() const { return this->minRange; }
  double MaxRange() const { return this->maxRange; }
  // <ambient> verilmediyse < 0
  double AmbientK() const { return this->ambientK; }

 private:
  gz::transport::Node node;
  gz::transport::Node::Publisher pubTemp, pubCoverage, pubRange;
  gz::sensors::NoisePtr noise;
  double fov{0.1745};
  int rings{4};
  double minRange{0.0};
  double maxRange{1.0};
  double resolution{0.02};
  double ambientK{-1.0};
  double tempC{0.0};
  double coverage{0.0};
  double range{-1.0};
};
}  // namespace rk6

#endif
