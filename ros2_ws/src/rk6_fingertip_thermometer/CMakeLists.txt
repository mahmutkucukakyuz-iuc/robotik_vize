cmake_minimum_required(VERSION 3.16)
project(rk6_fingertip_thermometer)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
endif()

find_package(ament_cmake REQUIRED)
foreach(v gz_sim_vendor gz_sensors_vendor gz_plugin_vendor gz_transport_vendor gz_msgs_vendor
          gz_math_vendor sdformat_vendor)
  find_package(${v} REQUIRED)
endforeach()
find_package(gz-sim REQUIRED)
find_package(gz-sensors REQUIRED)
find_package(gz-plugin REQUIRED COMPONENTS register)
find_package(gz-transport REQUIRED)
find_package(gz-msgs REQUIRED)
find_package(gz-math REQUIRED)
find_package(sdformat REQUIRED)

# Gazebo sistem eklentisi: fingertip_thermometer tipindeki custom sensorleri olusturur ve gunceller
add_library(rk6_fingertip_thermometer_system SHARED
  src/FingertipThermometer.cc
  src/FingertipThermometerSystem.cc)
target_include_directories(rk6_fingertip_thermometer_system PRIVATE src)
target_link_libraries(rk6_fingertip_thermometer_system
  gz-sim::gz-sim
  gz-sensors::gz-sensors
  gz-plugin::register
  gz-transport::gz-transport
  gz-msgs::gz-msgs
  gz-math::gz-math
  sdformat::sdformat)

install(TARGETS rk6_fingertip_thermometer_system LIBRARY DESTINATION lib)

# Gazebo eklentiyi bulsun: GZ_SIM_SYSTEM_PLUGIN_PATH += <install>/lib
ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/hooks/${PROJECT_NAME}.dsv.in")

ament_package()
