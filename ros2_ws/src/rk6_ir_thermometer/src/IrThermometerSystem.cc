// rk6 final projesi: ir_thermometer sensorlerini olusturan ve olcumu hesaplayan Gazebo sistemi.
//
// Yukleme (URDF/SDF, model veya dunya seviyesinde):
//   <plugin filename="rk6_ir_thermometer_system" name="rk6::IrThermometerSystem"/>
//
// Her olcum aninda (sensorun update_rate'i):
//   1. Sicakligi verilmis gorseller toplanir: components::Temperature tasiyan gorsel varliklar
//      (dunya dosyasinda <visual> icindeki gz-sim-thermal-system eklentisi). Geometri: kutu,
//      kure, silindir (diger geometriler yok sayilir).
//   2. Sensor pozundan (+x bakis) FOV konisine esit dagilimli isinlar atilir
//      (merkez + halka k'da 6k isin; isin sayisi yaricapla orantili -> alana gore esit dagilim).
//   3. Her isin menzil icindeki en yakin sicak/soguk nesnenin sicakligini, yoksa ortam
//      sicakligini alir. Sonuc isinlarin ortalamasidir.
// Sinir: sicakligi verilmemis nesneler (or. robotun kendisi) isini kesmez.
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

#include "IrThermometer.hh"

using namespace gz;
using namespace gz::sim;

namespace rk6
{
namespace
{
constexpr double kInf = std::numeric_limits<double>::infinity();

struct Target
{
  math::Pose3d pose;          // gorselin dunya pozu
  sdf::GeometryType type;
  math::Vector3d size;        // kutu: kenarlar; kure: (r, -, -); silindir: (r, L, -)
  double tempK;
};

// Yerel cercevede (o, d) isininin geometriye ilk giris mesafesi; carpmazsa kInf
double IntersectLocal(const Target &_t, const math::Vector3d &_o, const math::Vector3d &_d)
{
  if (_t.type == sdf::GeometryType::BOX)
  {
    double tmin = -kInf, tmax = kInf;
    for (int i = 0; i < 3; ++i)
    {
      const double h = _t.size[i] / 2.0;
      if (std::abs(_d[i]) < 1e-12)
      {
        if (_o[i] < -h || _o[i] > h)
          return kInf;
        continue;
      }
      double t1 = (-h - _o[i]) / _d[i], t2 = (h - _o[i]) / _d[i];
      if (t1 > t2)
        std::swap(t1, t2);
      tmin = std::max(tmin, t1);
      tmax = std::min(tmax, t2);
      if (tmin > tmax)
        return kInf;
    }
    if (tmax < 0)
      return kInf;
    return tmin >= 0 ? tmin : 0.0;   // isin kaynagi kutunun icindeyse 0
  }
  if (_t.type == sdf::GeometryType::SPHERE)
  {
    const double r = _t.size.X();
    const double b = _o.Dot(_d), c = _o.Dot(_o) - r * r;
    const double disc = b * b - c;
    if (disc < 0)
      return kInf;
    const double s = std::sqrt(disc);
    if (-b + s < 0)
      return kInf;
    return (-b - s) >= 0 ? (-b - s) : 0.0;
  }
  if (_t.type == sdf::GeometryType::CYLINDER)
  {
    const double r = _t.size.X(), h = _t.size.Y() / 2.0;
    double best = kInf;
    // yan yuzey (z ekseni boyunca silindir)
    const double a = _d.X() * _d.X() + _d.Y() * _d.Y();
    if (a > 1e-12)
    {
      const double b = _o.X() * _d.X() + _o.Y() * _d.Y();
      const double c = _o.X() * _o.X() + _o.Y() * _o.Y() - r * r;
      const double disc = b * b - a * c;
      if (disc >= 0)
      {
        for (double t : {(-b - std::sqrt(disc)) / a, (-b + std::sqrt(disc)) / a})
        {
          const double z = _o.Z() + t * _d.Z();
          if (t >= 0 && std::abs(z) <= h)
            best = std::min(best, t);
        }
      }
    }
    // kapaklar
    if (std::abs(_d.Z()) > 1e-12)
    {
      for (double zc : {-h, h})
      {
        const double t = (zc - _o.Z()) / _d.Z();
        const double x = _o.X() + t * _d.X(), y = _o.Y() + t * _d.Y();
        if (t >= 0 && x * x + y * y <= r * r)
          best = std::min(best, t);
      }
    }
    return best;
  }
  return kInf;
}

double Intersect(const Target &_t, const math::Vector3d &_o, const math::Vector3d &_d)
{
  const math::Vector3d o = _t.pose.Rot().RotateVectorReverse(_o - _t.pose.Pos());
  const math::Vector3d d = _t.pose.Rot().RotateVectorReverse(_d);
  return IntersectLocal(_t, o, d);
}
}  // namespace

class IrThermometerSystem : public System, public ISystemPreUpdate, public ISystemPostUpdate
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
        if (sensors::customType(data) != "ir_thermometer")
          return true;
        const auto name = removeParentScope(scopedName(_entity, _ecm, "::", false), "::");
        data.SetName(name);
        if (data.Topic().empty())
          data.SetTopic(scopedName(_entity, _ecm) + "/ir_thermometer");

        sensors::SensorFactory factory;
        auto sensor = factory.CreateSensor<IrThermometer>(data);
        if (!sensor)
        {
          gzerr << "ir_thermometer [" << name << "] olusturulamadi" << std::endl;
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
    if (_info.paused || this->sensors.empty())
      return;

    bool collected = false;
    std::vector<Target> targets;
    for (auto &[entity, sensor] : this->sensors)
    {
      if (sensor->NextDataUpdateTime() > _info.simTime)
        continue;
      if (!collected)
      {
        targets = this->CollectTargets(_ecm);
        collected = true;
      }
      double ambientK = sensor->AmbientK();
      if (ambientK <= 0)
        ambientK = this->WorldAmbientK(_ecm);

      const math::Pose3d sp = worldPose(entity, _ecm);
      const double half = sensor->Fov() / 2.0;
      const int rings = sensor->Rings();
      double sum = 0.0, rangeCenter = -1.0;
      int n = 0, hits = 0;
      for (int k = 0; k <= rings; ++k)
      {
        const int m = (k == 0) ? 1 : 6 * k;
        const double a = (rings == 0) ? 0.0 : half * k / rings;
        for (int j = 0; j < m; ++j)
        {
          const double phi = 2.0 * M_PI * j / m;
          const math::Vector3d dl(std::cos(a), std::sin(a) * std::cos(phi),
                                  std::sin(a) * std::sin(phi));
          const math::Vector3d d = sp.Rot().RotateVector(dl);
          double best = kInf, temp = ambientK;
          for (const auto &t : targets)
          {
            const double dist = Intersect(t, sp.Pos(), d);
            if (dist >= sensor->MinRange() && dist <= sensor->MaxRange() && dist < best)
            {
              best = dist;
              temp = t.tempK;
            }
          }
          if (best < kInf)
            ++hits;
          if (k == 0 && best < kInf)
            rangeCenter = best;
          sum += temp;
          ++n;
        }
      }
      sensor->SetMeasurement(sum / n - 273.15, static_cast<double>(hits) / n, rangeCenter);
      sensor->Update(_info.simTime, false);
    }

    // silinen sensorleri birak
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

  std::unordered_map<Entity, std::unique_ptr<IrThermometer>> sensors;
  std::unordered_map<Entity, bool> failed;
};
}  // namespace rk6

GZ_ADD_PLUGIN(rk6::IrThermometerSystem, gz::sim::System,
              rk6::IrThermometerSystem::ISystemPreUpdate,
              rk6::IrThermometerSystem::ISystemPostUpdate)
