@echo off
rem rk6 canli demo paneli (Windows + WSL). Cift tikla: panel WSL'de baslar, tarayici 127.0.0.1:8765'i acar.
rem Kapatmak icin bu pencerede Ctrl+C (calisan simulasyon da kapanir). Dagitim adi farkliysa RK6_WSL ile verin.
chcp 65001 >nul
if "%RK6_WSL%"=="" set RK6_WSL=Ubuntu-26.04
echo rk6 canli demo paneli baslatiliyor (WSL: %RK6_WSL%) ...
start "" /min cmd /c "timeout /t 6 /nobreak >nul & start "" http://127.0.0.1:8765"
wsl -d %RK6_WSL% -- bash -lc "source /opt/ros/lyrical/setup.bash && source ~/rt_final_ws/install/setup.bash && ros2 run rk6_demo demo_paneli"
echo.
echo Panel kapandi.
pause
