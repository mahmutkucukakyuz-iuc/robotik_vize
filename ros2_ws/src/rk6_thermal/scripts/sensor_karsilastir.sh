#!/bin/bash
# Soru 1: sanal sensor dugumunu Gazebo C++ eklentisiyle ayni simulasyonda karsilastirir (yerlesim_1,
# sensor_source:=gazebo, survey_only). Sonuc: ~/rk6_results/soru1_karsilastirma/karsilastirma.md
# Kullanim: bash sensor_karsilastir.sh   (ROS_DOMAIN_ID / GZ_PARTITION disaridan da verilebilir)
HERE=$(cd "$(dirname "$0")" && pwd)
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-11}; export GZ_PARTITION=${GZ_PARTITION:-rk6_q1}
source /opt/ros/lyrical/setup.bash; source ~/rt_final_ws/install/setup.bash
O=~/rk6_results/soru1_karsilastirma; mkdir -p $O; cd ~
setsid ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_1 sensor_source:=gazebo survey_only:=true gui:=false show_camera:=false exit_on_done:=true results_dir:=$O run_id:=gazebo_eklentisi > $O/launch.log 2>&1 &
PG=$!
sleep 6
LAY=$(ls -td ~/.ros/rk6_thermal/${GZ_PARTITION}_*/ | head -1)yerlesim.yaml
echo "yerlesim: $LAY"
setsid ros2 run rk6_thermal virtual_thermometer --ros-args -p use_sim_time:=true -p layout_file:=$LAY -p topic_prefix:=/gripper_tip_node -p seed:=5 > $O/vt.log 2>&1 &
VT=$!
setsid python3 "$HERE/sensor_kayit.py" $O/kayit.json > $O/kayit.log 2>&1 &
KY=$!
for i in $(seq 1 120); do sleep 5; kill -0 $PG 2>/dev/null || break; done
kill -INT $KY; sleep 3; kill -INT -$VT; sleep 2
python3 "$HERE/sensor_analiz.py" $O/kayit.json $O/karsilastirma.md
kill -INT -$PG 2>/dev/null; sleep 5; kill -KILL -$PG -$VT -$KY 2>/dev/null
ls -la $O; cat $O/soru1_kosu_gazebo_eklentisi.md
