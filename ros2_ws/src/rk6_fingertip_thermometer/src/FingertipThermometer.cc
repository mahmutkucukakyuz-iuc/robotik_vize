#include "FingertipThermometer.hh"

#include <algorithm>
#include <cmath>

#include <gz/common/Console.hh>
#include <gz/msgs/double.pb.h>
#include <gz/msgs/Utility.hh>
#include <gz/sensors/Noise.hh>
#include <gz/sensors/Util.hh>
#include <sdf/Noise.hh>

using namespace rk6;

bool FingertipThermometer::Load(const sdf::Sensor &_sdf)
{
  if (gz::sensors::customType(_sdf) != "fingertip_thermometer")
  {
    gzerr << "fingertip_thermometer: sensor tipi 'fingertip_thermometer' degil" << std::endl;
    return false;
  }
  gz::sensors::Sensor::Load(_sdf);
  this->pubAdc = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/adc");
  this->pubTemp = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/ideal_temperature");
  this->pubContact = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/contact");
  this->pubDistance = this->node.Advertise<gz::msgs::Double>(this->Topic() + "/distance");

  auto root = _sdf.Element();
  if (root && root->HasElement("gz:fingertip_thermometer"))
  {
    auto e = root->GetElement("gz:fingertip_thermometer");
    this->tauAmbient = e->Get<double>("tau_ambient", this->tauAmbient).first;
    this->tauContact = e->Get<double>("tau_contact", this->tauContact).first;
    this->nearGain = e->Get<double>("near_gain", this->nearGain).first;
    this->nearRange = e->Get<double>("near_range", this->nearRange).first;
    this->contactDistance = e->Get<double>("contact_distance", this->contactDistance).first;
    if (e->HasElement("electrical"))
    {
      auto el = e->GetElement("electrical");
      this->supplyV = el->Get<double>("supply_v", this->supplyV).first;
      this->adcVref = el->Get<double>("adc_vref", this->adcVref).first;
      this->adcBits = el->Get<int>("adc_bits", this->adcBits).first;
      this->rFixed = el->Get<double>("r_fixed", this->rFixed).first;
      this->r0 = el->Get<double>("r0", this->r0).first;
      this->beta = el->Get<double>("beta", this->beta).first;
      this->t0K = el->Get<double>("t0", this->t0K - 273.15).first + 273.15;
      this->r0Error = el->Get<double>("r0_error", this->r0Error).first;
      if (el->HasElement("noise"))
      {
        sdf::Noise noiseSdf;
        noiseSdf.Load(el->GetElement("noise"));
        this->noise = gz::sensors::NoiseFactory::NewNoiseModel(noiseSdf);
      }
    }
  }
  this->adcBits = std::clamp(this->adcBits, 1, 24);
  this->tauAmbient = std::max(this->tauAmbient, 1e-3);
  this->tauContact = std::clamp(this->tauContact, 1e-3, this->tauAmbient * 0.999);
  this->gAmb = 1.0 / this->tauAmbient;
  this->gContact = 1.0 / this->tauContact - this->gAmb;
  this->gNear = this->nearGain * this->gAmb;

  gzmsg << "fingertip_thermometer [" << this->Name() << "] konu: " << this->Topic()
        << ", tau ortam " << this->tauAmbient << " s, tau temas " << this->tauContact
        << " s, yakin alan " << this->nearRange * 1000 << " mm, temas <= "
        << this->contactDistance * 1000 << " mm; devre " << this->supplyV << " V, R_sabit "
        << this->rFixed << " Ohm, NTC " << this->r0 << " Ohm (hata " << this->r0Error * 100
        << " %), B " << this->beta << ", ADC " << this->adcBits << " bit / " << this->adcVref
        << " V" << std::endl;
  return true;
}

double FingertipThermometer::Coupling(double _d) const
{
  if (_d <= this->contactDistance)
    return this->gContact;
  if (_d >= this->nearRange)
    return 0.0;
  const double s = 1.0 - _d / this->nearRange;
  return this->gNear * s * s;
}

void FingertipThermometer::Step(double _dt, double _ambientK, double _couplingSum,
                                double _weightedK)
{
  if (!this->initialized)
    this->InitTemperature(_ambientK);
  if (_dt <= 0.0)
    return;
  const double gSum = this->gAmb + _couplingSum;
  const double tEq = (this->gAmb * _ambientK + _weightedK) / gSum;
  this->tempK += (tEq - this->tempK) * (1.0 - std::exp(-_dt * gSum));
}

void FingertipThermometer::SetContact(bool _contact, double _distance)
{
  this->contact = _contact;
  this->distance = _distance;
}

double FingertipThermometer::AdcCounts(double _tempK)
{
  // NTC direnci (Beta modeli; bu parcanin sabit tolerans hatasi dahil)
  const double r = this->r0 * (1.0 + this->r0Error) *
                   std::exp(this->beta * (1.0 / _tempK - 1.0 / this->t0K));
  // gerilim bolucu: Vs -- R_sabit -- (olcum) -- NTC -- GND
  const double v = this->supplyV * r / (this->rFixed + r);
  const double adcMax = std::ldexp(1.0, this->adcBits) - 1.0;
  double counts = v / this->adcVref * adcMax;
  if (this->noise)
    counts = this->noise->Apply(counts);       // ADC gurultusu [LSB]
  return std::clamp(std::round(counts), 0.0, adcMax);
}

bool FingertipThermometer::Update(const std::chrono::steady_clock::duration &_now)
{
  const double t = this->tempK - 273.15;
  const double adc = this->AdcCounts(this->tempK);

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
  publish(this->pubAdc, adc);
  publish(this->pubTemp, t);
  publish(this->pubContact, this->contact ? 1.0 : 0.0);
  publish(this->pubDistance, this->distance);
  return true;
}
