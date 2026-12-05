// rk6 final projesi: fingertip_thermometer sensorlerini olusturan ve isil durumunu her fizik
// adiminda ilerleten Gazebo sistemi.
//
// Yukleme (URDF/SDF, model veya dunya seviyesinde):
//   <plugin filename="rk6_fingertip_thermometer_system" name="rk6::FingertipThermometerSystem"/>
//
// Her fizik adiminda (sim zamani):
//   1. Sicakligi verilmis gorseller toplanir (components::Temperature; gz-sim-thermal-system).
//      Geometri: kutu, kure, silindir.
//   2. Her sensor noktasinin her nesne yuzeyine en kisa uzakligi hesaplanir (icindeyse 0).
//   3. Uzakliga gore baglanti G(d) toplanir, isil durum kesin ustel guncellemeyle ilerletilir.
//   4. Sensorun update_rate'inde sicaklik, temas ve uzaklik yayinlanir.
#include <algorithm>
#include <cmath>
#include <limits>
#include <memory>
#include <unordered_map>
#include <vector>

#include <gz/common/Console.hh>
#include <gz/math/Pose3.hh>
#include <gz/math/Temperature.hh>
#include <gz/math/Vector3.hh>
#include <gz/plugin/Register.hh>
#include <gz/sensors/SensorFactory.hh>
#include <gz/sensors/Util.hh>
#include <gz/sim/EntityComponentManager.hh>
#include <gz/sim/System.hh>
#include <gz/sim/Util.hh>
#include <gz/sim/components/Atmosphere.hh>
#include <gz/sim/components/CustomSensor.hh>
#include <gz/sim/components/Geometry.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/ParentEntity.hh>
#include <gz/sim/components/Sensor.hh>
#include <gz/sim/components/Temperature.hh>
#include <gz/sim/components/World.hh>
#include <sdf/Box.hh>
#include <sdf/Cylinder.hh>
#include <sdf/Geometry.hh>
#include <sdf/Sphere.hh>

#include "FingertipThermometer.hh"

using namespace gz;
using namespace gz::sim;

namespace rk6
{
namespace
{
struct Target
{
  math::Pose3d pose;
  sdf::GeometryType type;
  math::Vector3d size;   // kutu: kenarlar; kure: (r); silindir: (r, L)
  double tempK;
};

// Noktanin geometri yuzeyine en kisa uzakligi (icindeyse 0)
double Distance(const Target &_t, const math::Vector3d &_p)
{
  const math::Vector3d p = _t.pose.Rot().RotateVectorReverse(_p - _t.pose.Pos());
  if (_t.type == sdf::GeometryType::BOX)
  {
    const math::Vector3d q(std::max(std::abs(p.X()) - _t.size.X() / 2, 0.0),
                           std::max(std::abs(p.Y()) - _t.size.Y() / 2, 0.0),
                           std::max(std::abs(p.Z()) - _t.size.Z() / 2, 0.0));
    return q.Length();
  }
  if (_t.type == sdf::GeometryType::SPHERE)
    return std::max(p.Length() - _t.size.X(), 0.0);
  if (_t.type == sdf::GeometryType::CYLINDER)
  {
    const double radial = std::max(std::hypot(p.X(), p.Y()) - _t.size.X(), 0.0);
    const double axial = std::max(std::abs(p.Z()) - _t.size.Y() / 2, 0.0);
    return std::hypot(radial, axial);
  }
  return std::numeric_limits<double>::infinity();
}
}  // namespace

class FingertipThermometerSystem : public System, public ISystemPreUpdate, public ISystemPostUpdate
{
 public:
  void PreUpdate(const UpdateInfo &, EntityComponentManager &_ecm) override
  {
    _ecm.Each<components::CustomSensor, components::ParentEntity>(
      [&](const Entity &_entity, const components::CustomSensor *_custom,
          const components::ParentEntity *_parent) -> bool
      {
        if (this->sensors.count(_entity) || this->failed.count(_entity))
          return true;
        sdf::Sensor data = _custom->Data();
        if (sensors::customType(data) != "fingertip_thermometer")
          return true;
        const auto name = removeParentScope(scopedName(_entity, _ecm, "::", false), "::");
        data.SetName(name);
        if (data.Topic().empty())
          data.SetTopic(scopedName(_entity, _ecm) + "/fingertip_thermometer");
        sensors::SensorFactory factory;
        auto sensor = factory.CreateSensor<FingertipThermometer>(data);
        if (!sensor)
        {
          gzerr << "fingertip_thermometer [" << name << "] olusturulamadi" << std::endl;
          this->failed.insert({_entity, true});
          return true;
        }
        auto parentName = _ecm.Component<components::Name>(_parent->Data());
        if (parentName)
          sensor->SetParent(parentName->Data());
        _ecm.CreateComponent(_entity, components::SensorTopic(sensor->Topic()));
        this->sensors.insert({_entity, std::move(sensor)});
        return true;
      });
  }

  void PostUpdate(const UpdateInfo &_info, const EntityComponentManager &_ecm) override
  {
    const double now = std::chrono::duration<double>(_info.simTime).count();
    double dt = this->lastTime < 0 ? 0.0 : now - this->lastTime;
    this->lastTime = now;
    if (_info.paused || this->sensors.empty())
      return;

    const std::vector<Target> targets = this->CollectTargets(_ecm);
    const double ambientK = this->WorldAmbientK(_ecm);
    for (auto &[entity, sensor] : this->sensors)
    {
      const math::Vector3d p = worldPose(entity, _ecm).Pos();
      double gSum = 0.0, weighted = 0.0, dMin = std::numeric_limits<double>::infinity();
      for (const auto &t : targets)
      {
        const double d = Distance(t, p);
        dMin = std::min(dMin, d);
        const double g = sensor->Coupling(d);
        gSum += g;
        weighted += g * t.tempK;
      }
      sensor->Step(dt, ambientK, gSum, weighted);
      const bool contact = dMin <= sensor->ContactDistance();
      sensor->SetContact(contact, std::isfinite(dMin) ? dMin : -1.0);
      if (sensor->NextDataUpdateTime() <= _info.simTime)
        sensor->Update(_info.simTime, false);
    }

    for (auto it = this->sensors.begin(); it != this->sensors.end();)
    {
      if (!_ecm.HasEntity(it->first))
        it = this->sensors.erase(it);
      else
        ++it;
    }
  }

 private:
  std::vector<Target> CollectTargets(const EntityComponentManager &_ecm)
  {
    std::vector<Target> out;
    _ecm.Each<components::Temperature, components::Geometry>(
      [&](const Entity &_e, const components::Temperature *_temp,
          const components::Geometry *_geom) -> bool
      {
        const sdf::Geometry &g = _geom->Data();
        Target t;
        t.type = g.Type();
        t.tempK = _temp->Data().Kelvin();
        if (g.Type() == sdf::GeometryType::BOX && g.BoxShape())
          t.size = g.BoxShape()->Size();
        else if (g.Type() == sdf::GeometryType::SPHERE && g.SphereShape())
          t.size = math::Vector3d(g.SphereShape()->Radius(), 0, 0);
        else if (g.Type() == sdf::GeometryType::CYLINDER && g.CylinderShape())
          t.size = math::Vector3d(g.CylinderShape()->Radius(), g.CylinderShape()->Length(), 0);
        else
          return true;
        t.pose = worldPose(_e, _ecm);
        out.push_back(t);
        return true;
      });
    return out;
  }

  double WorldAmbientK(const EntityComponentManager &_ecm)
  {
    const Entity world = _ecm.EntityByComponents(components::World());
    if (world != kNullEntity)
    {
      auto atm = _ecm.Component<components::Atmosphere>(world);
      if (atm)
        return atm->Data().Temperature().Kelvin();
    }
    return 288.15;
  }

  std::unordered_map<Entity, std::unique_ptr<FingertipThermometer>> sensors;
  std::unordered_map<Entity, bool> failed;
  double lastTime{-1.0};
};
}  // namespace rk6

GZ_ADD_PLUGIN(rk6::FingertipThermometerSystem, gz::sim::System,
              rk6::FingertipThermometerSystem::ISystemPreUpdate,
              rk6::FingertipThermometerSystem::ISystemPostUpdate)
