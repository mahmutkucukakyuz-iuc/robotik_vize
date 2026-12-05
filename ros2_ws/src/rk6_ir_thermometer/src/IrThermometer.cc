#include "IrThermometer.hh"

#include <cmath>

#include <gz/common/Console.hh>
#include <gz/msgs/double.pb.h>
#include <gz/msgs/Utility.hh>
#include <gz/sensors/Noise.hh>
#include <gz/sensors/Util.hh>
#include <sdf/Noise.hh>

using namespace rk6;

bool IrThermometer::Load(const sdf::Sensor &_sdf)
{
  if (gz::sensors::customType(_sdf) != "ir_thermometer")
  {
    gzerr << "ir_thermometer: sensor tipi 'ir_thermometer' degil" << std::endl;
    return false;
  }
  gz::sensors::Sensor::Load(_sdf);

  this->pubTemp = this->node.Advertise<gz::msgs::Double>(this->Topic());
  this->pubCoverage = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/coverage");
  this->pubRange = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/range");

  auto root = _sdf.Element();
  if (root && root->HasElement("gz:ir_thermometer"))
  {
    auto e = root->GetElement("gz:ir_thermometer");
    this->fov = e->Get<double>("fov", this->fov).first;
    this->rings = e->Get<int>("rings", this->rings).first;
    this->minRange = e->Get<double>("min_range", this->minRange).first;
    this->maxRange = e->Get<double>("max_range", this->maxRange).first;
    this->resolution = e->Get<double>("resolution", this->resolution).first;
    this->ambientK = e->Get<double>("ambient", this->ambientK).first;
    if (e->HasElement("noise"))
    {
      sdf::Noise noiseSdf;
      noiseSdf.Load(e->GetElement("noise"));
      this->noise = gz::sensors::NoiseFactory::NewNoiseModel(noiseSdf);
    }
  }
  else
  {
    gzwarn << "ir_thermometer [" << this->Name()
           << "]: <gz:ir_thermometer> yok, varsayilanlar kullaniliyor" << std::endl;
  }
  if (this->rings < 0)
    this->rings = 0;

  gzmsg << "ir_thermometer [" << this->Name() << "] konu: " << this->Topic()
        << ", FOV " << this->fov * 180.0 / M_PI << " derece, " << this->rings
        << " halka, menzil " << this->minRange << ".." << this->maxRange << " m" << std::endl;
  return true;
}

void IrThermometer::SetMeasurement(double _tempC, double _coverage, double _range)
{
  this->tempC = _tempC;
  this->coverage = _coverage;
  this->range = _range;
}

bool IrThermometer::Update(const std::chrono::steady_clock::duration &_now)
{
  double t = this->tempC;
  if (this->noise)
    t = this->noise->Apply(t);
  if (this->resolution > 0.0)
    t = std::round(t / this->resolution) * this->resolution;

  auto publish = [&](gz::transport::Node::Publisher &_pub, double _value)
  {
    gz::msgs::Double msg;
    *msg.mutable_header()->mutable_stamp() = gz::msgs::Convert(_now);
    auto frame = msg.mutable_header()->add_data();
    frame->set_key("frame_id");
    frame->add_value(this->FrameId());
    msg.set_data(_value);
    _pub.Publish(msg);
  };
  publish(this->pubTemp, t);
  publish(this->pubCoverage, this->coverage);
  publish(this->pubRange, this->range);
  return true;
}
