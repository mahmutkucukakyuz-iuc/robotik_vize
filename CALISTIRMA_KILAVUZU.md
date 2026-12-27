# rk6 Çalıştırma Kılavuzu

Bu kılavuz iki senaryonun nasıl çalıştırılacağını ve çalışırken ikinci bir terminalden nelerin kontrol edilebileceğini anlatır.

| Senaryo | Ne gösterir | Paketler |
|---|---|---|
| **1. Ödevin istedikleri** | Kol modeli, sensörler (kamera, IMU), gripper, topic/action ile kontrol, FK hata analizi, Home → K1 → K2 → K3 → Home demosu | `rk6_description`, `rk6_control` |
| **2. Ekstra** | Ters kinematik, bilek kamerasıyla küp bulma, al-bırak, küpleri üst üste dizme | `rk6_manipulation` (+ yukarıdakiler) |

İki senaryo **aynı anda çalıştırılmaz**: birini kapatıp (Ctrl+C) diğerini başlatın. Ödev senaryosu ekstra pakete bağlı değildir.

**Final projesi:** Soru 1 (parmak ucu sıcaklık sensörü) [§5](#5-final--soru-1-parmak-ucu-sıcaklık-sensörü-ve-durum-makinesi), Soru 2 (2B haritalama) [§6](#6-final--soru-2-2b-doluluk-ızgarası-haritalama). İkisi de ayrı bir çalışma alanında (`~/rt_final_ws`) derlenir: [§0.1](#01-final-çalışma-alanı-rt_final_ws).

---

## 0. Hazırlık

Kurulum ve ilk derleme için: [README — Kurulum](README.md#kurulum).

### Terminaller
Komutlar Ubuntu terminalinde çalıştırılır (WSL2 kullanıyorsanız PowerShell'de `wsl -d Ubuntu-26.04`). Her senaryo için **en az iki** terminal gerekir:

- **Terminal 1:** simülasyon (Gazebo) — sürekli açık kalır
- **Terminal 2:** demo, analiz ve kontrol komutları

`kurulum_wsl.sh` ile kurulum yapıldıysa `~/.bashrc` ROS ortamını, çalışma alanını (`~/rt_ws`) ve ekran kartı ayarlarını her yeni terminalde otomatik yükler. Ayarlar yüklenmemiş görünüyorsa:

```bash
source ~/.bashrc
```

### Kodda değişiklikten sonra yeniden derlemek

```bash
source /opt/ros/lyrical/setup.bash && cd ~/rt_ws && colcon build --symlink-install && source install/setup.bash
```

Depo `~/rt_ws/src` dışında bir klasördeyse (`kurulum_wsl.sh` paketleri oradan `~/rt_ws/src`'ye kopyalar), derlemeden önce paketleri yeniden kopyalayın (`DEPO` deponun yolu, §0.1):

```bash
rsync -a --delete "$DEPO/ros2_ws/src/" ~/rt_ws/src/
```

Vize dalında (`main`) derleme sonunda `Summary: 3 packages finished` görünür. Bu dalda (`final-isi-sensoru`) `ros2_ws/src` altında 8 paket var; final soruları için `~/rt_ws` yerine §0.1'deki `~/rt_final_ws` kullanılır. Yeni bir paket eklendiyse yeni terminal açın.

### 0.1 Final çalışma alanı (`~/rt_final_ws`)

Final paketleri vize alanından (`~/rt_ws`) ayrı bir çalışma alanında derlenir. `src`, deponun `ros2_ws/src` klasörüne sembolik bağdır; kodda yapılan değişiklik yeniden kopyalamadan görülür. Bir kez yapılır:

```bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu (başka makinede kendi yolunuz)
source /opt/ros/lyrical/setup.bash
mkdir -p ~/rt_final_ws
[ -e ~/rt_final_ws/src ] || ln -s "$DEPO/ros2_ws/src" ~/rt_final_ws/src
cd ~/rt_final_ws
colcon build --symlink-install --packages-up-to rk6_thermal    # Soru 1: Summary: 5 packages finished
colcon build --symlink-install --packages-up-to rk6_mapping    # Soru 2: Summary: 1 package finished
source ~/rt_final_ws/install/setup.bash
```

`--packages-up-to`, paketin bağımlılıklarını da derler: `rk6_thermal` için `rk6_description`, `rk6_control`, `rk6_manipulation`, `rk6_fingertip_thermometer` (C++ Gazebo eklentisi). `rk6_mapping` diğer `rk6_*` paketlerine bağlı değildir. Boş bir çalışma alanında ilk derlemede `rk6_description` için bir `CMake Deprecation Warning` (stderr) çıkar; zararsızdır. Yol tırnak içinde yazılmalı: klasör adında boşluk var (`Robotik dersi`). `DEPO` değişkeni yalnız tanımlandığı terminalde geçerlidir; komutlarda `$DEPO` kullanılan her yeni terminalde yeniden tanımlayın. Final için gereken ek sistem paketleri `kurulum_wsl.sh`'nin listesinde yoktur: [README — Gereksinimler](README.md#gereksinimler).

Depo makinede yoksa klonlanabilir. Paketler o zaman `~/rt_final_ws/src/ros2_ws/src` altında olur; colcon onları kendisi bulur (bu düzen 2026-12-13'te, commit'ten önce bütün dosyaların yerel bir kopyasıyla denendi: 5 + 1 paket derlendi, kopyada o günkü 88 + 40 birim testi geçti (bugün 138 + 43; kopya denemesi yeni testlerle tekrarlanmadı); GitHub'dan gerçek `git clone` denenmedi).

> **Not:** Final kodunun tamamı bu kılavuzu da içeren commit ile gelir. `a95e3c0` ve öncesi commit'lerde `rk6_mapping` paketi, `rk6_thermal`'ın yeni dosyaları (`state_machine.py`, `virtual_thermometer.py`, `layout.py` vb.), `rapor/sonuclar` altındaki `soru1_*` ve `soru2_*` sonuç dosyaları ve iki teslim videosu (`rk6_final_soru1_demo.mp4`, `rk6_final_soru2_demo.mp4`) yoktur; klonda `ros2_ws/src/rk6_mapping` klasörü yoksa eski sürümdesiniz (Soru 2 kurulmaz, Soru 1 çalışmaz).

```bash
mkdir -p ~/rt_final_ws
git clone -b final-isi-sensoru https://github.com/mahmutkucukakyuz-iuc/robotik_vize.git ~/rt_final_ws/src
DEPO=~/rt_final_ws/src
# sonra yukarıdaki iki colcon build satırı
```

`~/.bashrc` her terminalde vize alanını (`~/rt_ws`) yükler. Final komutlarından önce **her yeni terminalde**:

```bash
source ~/rt_final_ws/install/setup.bash
```

Sonra yüklenen alan öncelik kazanır: `ros2 pkg prefix rk6_thermal` çıktısı `~/rt_final_ws/install/...` olmalı.

---

## 1. Senaryo 1 — Ödevin istedikleri

### 1.1 (İsteğe bağlı) Sadece modeli görmek: RViz
Gazebo olmadan, kaydırıcılarla eklemleri oynatarak modeli kontrol etmek için:

```bash
ros2 launch rk6_description display.launch.py
```

Açılan **Joint State Publisher** penceresinde kaydırıcıları oynatınca RViz'deki kol hareket eder. Kapatmak için Ctrl+C.

### 1.2 Simülasyonu başlatmak (Terminal 1)

```bash
ros2 launch rk6_description gazebo.launch.py rviz:=true
```

Gazebo ve RViz pencereleri açılır. Dünyada kol ve kolun erişemeyeceği uzaklıkta, kameranın görebileceği renkli nesneler vardır (küp yoktur).

Argümanlar:

| Argüman | Varsayılan | Anlamı |
|---|---|---|
| `rviz` | `false` | `true` ise RViz de açılır |
| `ee_pose` | `false` | `true` ise `/ee_pose` yayıncısı da başlar (demo/analiz launch'ları zaten başlatır; ikisini birlikte kullanmayın) |
| `world` | vize dünyası | Başka bir dünya dosyası |

### 1.3 Simülasyonun hazır olduğunu kontrol etmek (Terminal 2)

```bash
ros2 control list_controllers
```

Üç kontrolcü de **active** olmalı:

```
gripper_controller      joint_trajectory_controller/JointTrajectoryController  active
arm_controller          joint_trajectory_controller/JointTrajectoryController  active
joint_state_broadcaster joint_state_broadcaster/JointStateBroadcaster          active
```

### 1.4 Hareket demosu: Home → K1 → K2 → K3 → Home (Terminal 2)

```bash
ros2 launch rk6_control demo.launch.py
```

Bu tek komut üç node başlatır:

| Node | Görevi |
|---|---|
| `ee_pose_publisher` | Uç efektörün tabana göre konumunu `/ee_pose`'a yayınlar |
| `visualizer` | **İki pencere açar:** eklem açılarının canlı grafiği ve bilek kamerası görüntüsü; grafiğin altında uç efektör konumu yazar |
| `motion_sequence` | 5 saniye sonra kolu sırayla K1, K2, K3'e götürüp home'a döndürür; her durakta gripper açılıp kapanır |

Argümanlar: `motion_delay:=5.0` (hareket başlamadan bekleme), `show_camera:=false` (kamera penceresini kapatır). Demo bitince pencereler açık kalır; Ctrl+C ile kapatın.

### 1.5 FK hata analizi: T1–T10 (Terminal 2)

```bash
ros2 launch rk6_control fk_analysis.launch.py
```

Kol 10 test konfigürasyonunu sırayla dolaşır. Her birinde DH ile hesaplanan konum, ROS'tan (`/ee_pose`) ve Gazebo'dan (`/gz_link_poses`) okunan konumla karşılaştırılır. Sonunda tablo, ortalama ve standart sapma ekrana basılır ve şuraya kaydedilir:

```
~/rk6_results/fk_error_<tarih>.csv
~/rk6_results/fk_error_<tarih>.md
```

Analiz bitince launch kendiliğinden kapanmaz; tabloyu gördükten sonra Ctrl+C ile kapatın (kapanırken çıkan uyarılar zararsızdır).

### 1.6 Eklemleri komut satırından hareket ettirmek (Terminal 2)

Kol, **action** ile (sonucu bekler, geri bildirim verir). Örnek K3 = (0°, −20°, 100°, 0°, 70°, 0°):

```bash
ros2 action send_goal /arm_controller/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [joint1, joint2, joint3, joint4, joint5, joint6], points: [{positions: [0.0, -0.3491, 1.7453, 0.0, 1.2217, 0.0], time_from_start: {sec: 3}}]}}" --feedback
```

Kol, **topic** ile. Örnek K1 = (45°, 30°, 60°, 0°, 60°, 0°):

```bash
ros2 topic pub --once -w 1 /arm_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "{joint_names: [joint1, joint2, joint3, joint4, joint5, joint6], points: [{positions: [0.7854, 0.5236, 1.0472, 0.0, 1.0472, 0.0], time_from_start: {sec: 3}}]}"
```

Home'a dönmek için `positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` gönderin. (`-w 1` mesajın kontrolcü abone olmadan gönderilip kaybolmasını önler; onsuz `--once` bazen kolu hareket ettirmez.)

Gripper (metre; 0 = kapalı, 0.0235 = açık; eklem sınırı −0.002 … 0.025):

```bash
ros2 action send_goal /gripper_controller/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [gripper_left_finger_joint, gripper_right_finger_joint], points: [{positions: [0.0235, 0.0235], time_from_start: {sec: 1}}]}}"
```

### 1.7 Node'ları tek tek çalıştırmak (isteğe bağlı)
`demo.launch.py` yerine her biri ayrı terminalde:

```bash
ros2 run rk6_control ee_pose_publisher --ros-args -p use_sim_time:=true
ros2 run rk6_control visualizer --ros-args -p use_sim_time:=true
ros2 run rk6_control motion_sequence --ros-args -p use_sim_time:=true
```

---

## 2. Senaryo 2 — Ekstra: manipülasyon (ters kinematik + kamera)

Bu senaryo ödev kapsamı dışındaki ekstra çalışmadır. Önce ödev simülasyonunu Terminal 1'de **Ctrl+C** ile kapatın.

### 2.0 Tek komutla: simülasyon + tara ve diz (en kolayı)

```bash
ros2 launch rk6_manipulation stack_demo.launch.py
```

Küplü dünyayı ve Gazebo'yu açar; 10 saniye sonra (kontrolcüler hazır olunca) `scan_and_stack`'i kamera penceresiyle birlikte başlatır. Yaklaşık 3 dakikada (tarama ~80 s) üç küp taranır ve dizilir. Görev bitince simülasyon açık kalır; tekrar denemek için Ctrl+C ile kapatıp komutu yeniden çalıştırın (küpler yerine döner).

| Argüman | Varsayılan | Anlamı |
|---|---|---|
| `rviz` | `false` | RViz de açılsın |
| `run_task` | `true` | `false` ise sadece simülasyon açılır (2.1 ile aynı) |
| `show_camera` | `true` | "rk6 bilek kamerasi" penceresi |
| `start_delay` | `10.0` | Görev başlamadan önce bekleme [s]; bilgisayar yavaşsa artırın |

Aşağıdaki 2.1–2.4 adımları aynı işleri parça parça yapmak içindir.

### 2.1 Küplü dünyayı başlatmak (Terminal 1)

```bash
ros2 launch rk6_manipulation pick_world.launch.py
```

RViz de istenirse `rviz:=true` ekleyin. Dünyada zeminde kırmızı, mavi ve yeşil üç küp (3 cm) vardır. Kontrolcüleri 1.3'teki komutla kontrol edin.

### 2.2 Kamerayla tara ve üst üste diz (Terminal 2)

```bash
ros2 run rk6_manipulation scan_and_stack --ros-args -p use_sim_time:=true
```

Ne olur:

1. **"rk6 bilek kamerasi"** penceresi açılır: canlı görüntü, algılanan küpler (sarı çerçeve) ve üstte o anki adım.
2. Kol, gripper aşağı ve biraz dışarı bakacak şekilde etrafı tarar (~80 s). İki halka vardır: önce yakın bant, sonra uzak bant. Her halkada −125°…+125° arasında 15 noktada durur, toplam 30 durak. Çalışma alanındaki her nokta en az 2 görüntüde görünür.
3. Bulunan küpler terminale yazılır (konum ve açı).
4. Küpler sırayla alınıp robotun önüne, (0.25, 0.00) noktasına üst üste dizilir; sonra kol home'a döner.

Pencereyi `q` ile kapatabilirsiniz; görev sürer. İşaretli tarama görüntüleri `~/rk6_results/scan/` klasörüne kaydedilir.

Sık kullanılan parametreler (`-p isim:=deger` ile):

| Parametre | Varsayılan | Anlamı |
|---|---|---|
| `colors` | `"[red, green, blue]"` | Dizme sırası (ilk renk en altta) |
| `stack_xy` | `"[0.25, 0.0]"` | Kulenin yeri (base_link'e göre, metre) |
| `show_camera` | `true` | Kamera penceresi |
| `scan_yaws_deg` | −125, −115, −100, −80…80 (20'şer), 100, 115, 125 | Tarama açıları (her halkada) |
| `scan_radius` / `scan_z` / `scan_tilt_deg` | `[0.14, 0.14]` / `[0.125, 0.18]` / `[10, 30]` | Halka başına tcp yarıçapı, yüksekliği ve eğimi |

Örnek, maviyi en alta koymak:

```bash
ros2 run rk6_manipulation scan_and_stack --ros-args -p use_sim_time:=true -p colors:="[blue, red, green]"
```

**Kameranın gerçekten gördüğünü denemek:** Gazebo'da küpü seçip üstteki **Translate** (taşı) ya da **Rotate** (döndür) aracıyla başka bir yere koyun ve komutu tekrar çalıştırın. Kolun erişebildiği alan tabandan yaklaşık 0.20–0.40 m uzaklıktır. Tarama 0.18–0.40 m arasını en az 2 görüntüyle kaplar. Robotun önü ve yanları taranır (±133°); arkası taranmaz.

Küpleri başlangıç yerlerine döndürmek için Terminal 1'de simülasyonu yeniden başlatın.

### 2.3 Ters kinematikle bir noktaya gitmek (Terminal 2)

Gripper'ın kavrama noktasını (parmakların ortası) verilen noktaya götürür; koordinatlar base_link'e göre metredir (robot doğrudan zeminde durur; zemin `z = 0`):

```bash
ros2 run rk6_manipulation ik_goto --ros-args -p use_sim_time:=true -p x:=0.30 -p y:=0.10 -p z:=0.05
```

Terminalde bulunan eklem açıları ve FK ile doğrulaması yazar. Sadece hesaplayıp hareket ettirmemek için `-p dry_run:=true` ekleyin. Erişilemeyen bir nokta verilirse kol hareket etmez ve uyarı yazar.

### 2.4 Bilinen konumdan al-bırak (Terminal 2)

Kamerasız sürüm: küp konumları parametre olarak verilir (`[x, y, açı_derece, ...]`). Varsayılan, küplü dünyadaki kırmızı ve mavi küpü taşır:

```bash
ros2 run rk6_manipulation pick_place --ros-args -p use_sim_time:=true
```

Örnek, yeşil küpü (0.30, 0.10)'a taşımak (varsayılan örnek kırmızıyı (0.28, 0.12)'ye bıraktığı için ikisini art arda çalıştıracaksanız önce simülasyonu yeniden başlatın, yoksa küpler çarpışır):

```bash
ros2 run rk6_manipulation pick_place --ros-args -p use_sim_time:=true -p picks:="[-0.06, -0.29, 9.74]" -p places:="[0.30, 0.10, 0.0]"
```

---

## 3. Kontrol ve izleme komutları (her iki senaryoda, Terminal 2 veya 3)

| Ne kontrol edilir | Komut |
|---|---|
| Kontrolcüler aktif mi | `ros2 control list_controllers` |
| Tüm topic'ler | `ros2 topic list` |
| Eklem açıları [rad] | `ros2 topic echo /joint_states` |
| Uç efektör konumu (tabana göre) | `ros2 topic echo /ee_pose` *(ee_pose_publisher çalışıyorken)* |
| Aynı bilgi doğrudan TF'ten | `ros2 run tf2_ros tf2_echo base_link tool0` |
| Gazebo'nun ölçtüğü link konumları | `ros2 topic echo --once /gz_link_poses` |
| IMU verisi | `ros2 topic echo /imu` |
| Kamera yayın hızı | `ros2 topic hz /wrist_camera/image_raw` |
| Kamera görüntüsü (ayrı pencere) | `ros2 run rqt_image_view rqt_image_view /wrist_camera/image_raw` |
| scan_and_stack'in işaretli görüntüleri | `ros2 run rqt_image_view rqt_image_view /scan_and_stack/detections` |
| Node/topic diyagramı | `ros2 run rqt_graph rqt_graph` |
| TF ağacı (PDF üretir) | `ros2 run tf2_tools view_frames` |

Kontrol değeri: home konumunda (kol dimdik yukarı) `/ee_pose` yaklaşık **(0.000, −0.001, 0.792) m** okunmalıdır (FK: (0, −0.0008, 0.79213) m).

---

## 4. Sorun giderme

| Belirti | Çözüm |
|---|---|
| RViz/Gazebo açılırken "Invalid parentWindowHandle" | Terminal eski ayarla açılmış: `source ~/.bashrc` ya da yeni terminal |
| Kontrolcülerden biri `active` değil | Simülasyonu yeniden başlatın; hâlâ olmazsa Terminal 1'deki hata satırlarına bakın |
| `ros2 run rk6_manipulation ...` "package not found" | Yeni terminal açın ya da `source ~/rt_ws/install/setup.bash` |
| `rk6_thermal` ya da `rk6_mapping` için "package not found" | Final alanı yüklenmemiş: `source ~/rt_final_ws/install/setup.bash` (§0.1; `~/.bashrc` yalnız `~/rt_ws`'yi yükler) |
| Gazebo kapandıktan sonra yeniden açılmıyor / takılıyor, ya da launch kapandıktan sonra `gz-sim-main` çalışır kaldı | Kalan var mı: `pgrep -a -f gz-sim-main`. Temizlik (başka simülasyon çalışmıyorken; bütün Gazebo sunucularını kapatır): `pkill -INT -f gz-sim-main; sleep 5; pkill -KILL -f gz-sim-main`. Soru 1'de `exit_on_done:=true` ile kendi kapanan launch'tan sonra, yanında başka bir ROS düğümü (ör. ayrı terminalde dinleyen bir düğüm) açıksa süreç kalabiliyor (§5.4) |
| Küpler dağıldı / tekrar denemek istiyorum | Senaryo 2 simülasyonunu yeniden başlatın |
| `/ee_pose` iki kere yayınlanıyor | `gazebo.launch.py ee_pose:=true` ile `demo/fk_analysis` launch'larını birlikte kullanmayın |
| Gazebo yavaş | `nvidia-smi` ile ekran kartının kullanıldığını kontrol edin; `glxinfo -B` çıktısında "NVIDIA" görünmeli |

---

## 5. Final — Soru 1: parmak ucu sıcaklık sensörü ve durum makinesi

Ayrıntılı anlatım (senaryo, sensör ve gürültü modeli, algılama mesafesi, durum diyagramı, gerekçeler): [`ros2_ws/src/rk6_thermal/README.md`](ros2_ws/src/rk6_thermal/README.md). Final çalışma alanı `~/rt_final_ws` (vize alanı `~/rt_ws` ayrı kalır).

### 5.1 Derleme

Çalışma alanı yoksa önce §0.1. Sonra:

```bash
source /opt/ros/lyrical/setup.bash
cd ~/rt_final_ws && colcon build --symlink-install --packages-up-to rk6_thermal    # Summary: 5 packages finished
source ~/rt_final_ws/install/setup.bash
```

### 5.2 Tek komutla senaryo

```bash
ros2 launch rk6_thermal thermal_demo.launch.py                       # yerleşim 1 (8 küp)
ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_3    # başka yerleşim (1..5)
ros2 launch rk6_thermal thermal_demo.launch.py seed:=7               # aynı küpler, rastgele konum
ros2 launch rk6_thermal thermal_demo.launch.py gui:=false show_camera:=false   # pencere açmadan
```

Küplerin adı, sıcaklığı ve konumu yalnız `ros2_ws/src/rk6_thermal/config/yerlesimler/<ad>.yaml` dosyasında; kendi dosyanız için `layout:=/tam/yol/benim.yaml`. Sensör kaynağı varsayılan olarak kendi yazdığımız sanal sensör düğümü (`virtual_thermometer`); Gazebo C++ eklentisi için `sensor_source:=gazebo`.

### 5.3 İzleme (Terminal 2)

| Ne | Komut |
|---|---|
| Durum makinesinin anlık durumu | `ros2 topic echo /thermal/state` |
| Uyarılar (çok sıcak / çok soğuk / geçersiz) | `ros2 topic echo /thermal/warning` |
| İki parmak ortalaması (variance −1 = geçersiz) | `ros2 topic echo /gripper_temperature` |
| Ölçüm geçerli mi / neden | `ros2 topic echo /gripper_temperature/status` (`TEMAS`, `YAKIN_ALAN`, `NESNE_YOK`, `SENSOR_YOK`) |
| Ham ADC (gürültülü) | `ros2 topic echo /gripper_tip/left/adc` |
| Küplerin canlı konumu | `ros2 topic echo --once /thermal/object_poses` |

### 5.4 Değerlendirme (5 yerleşim, otomatik)

```bash
ros2 run rk6_thermal soru1_degerlendir --out ~/rk6_results/soru1     # her koşu birkaç dakika
ros2 run rk6_thermal soru1_ozet --out ~/rk6_results/soru1            # yalnız özet tablosu
ros2 run rk6_thermal soru1_degerlendir --layouts gecersiz_testi --runs gecersiz_testi --out ~/rk6_results/soru1_gecersiz   # geçersiz ölçüm denemesi
ros2 run rk6_thermal soru1_degerlendir --layouts esik_testi esik_denetim --runs esik_testi esik_denetim \
    --out ~/rk6_results/soru1_esik --prefix soru1_esik_ozet               # eşik yakını (ayrı klasör!)
ros2 run rk6_thermal soru1_esik_analizi --out ~/rk6_results/soru1_esik_analizi   # çevrimdışı benzetim
ros2 run rk6_thermal durum_diyagrami --out ~/rk6_results/soru1_durum_diyagrami
cd "$DEPO/ros2_ws/src/rk6_thermal" && python3 -m pytest -q test      # birim testleri (138 test, ROS gerekmez)
```

Her koşu `soru1_kosu_<n>.csv/.md/.json` (nesne bazında gerçek sınıf, karar, ham okuma ve düzeltilmiş tahmin, süre, alma/bırakma, kod özeti), özet `soru1_ozet.md` yazar. `soru1_ozet` bir klasördeki bütün `soru1_kosu_*.json` dosyalarını topladığı için eşik yakını ve geçersiz ölçüm denemelerini ayrı `--out` klasörüne yazın. Geçersiz ölçüm denemesi `soru1_kosu_gecersiz_testi.*` yazar (rapordaki `soru1_gecersiz_testi.*` bu koşunun sonucu, `run_id` = `gecersiz_testi`). `thermal_demo.launch.py` görev bitince sonuçları `results_dir` (varsayılan `~/rk6_results`) altına `soru1_kosu_<tarih>.*` olarak yazar; deneme koşuları için `results_dir:=` ile ayrı klasör verin. Son satırdaki `$DEPO` için §0.1. Rapordaki sonuçlar `rapor/sonuclar/soru1_*` dosyalarında (kod özeti `97877287541c`; 13 Aralık'taki özgün koşular `rapor/sonuclar/soru1_onceki_6bd0b3742960/` altında arşiv).

**Süre sınırı.** `soru1_degerlendir` her koşuyu en çok `--timeout` kadar bekler (varsayılan 1500 s, duvar saati). Bu makinede bir koşunun görevi 250–260 s, launch'ın tamamı yaklaşık 280 s duvar saati sürdü. Simülasyon çok yavaşlarsa (simülasyon / duvar saati oranı yaklaşık 0,15'in altı) tam koşu bu sınıra takılır; `--timeout 3000` gibi büyütün. Kol ve gripper hareketlerinin kendi zaman aşımı oran 0,10'a kadar dayanır ([`rk6_thermal/README.md`](ros2_ws/src/rk6_thermal/README.md), "Hareket kuralı").

**Görev bitmeden Ctrl+C.** Tam sonuç için görevin bitmesini bekleyin ya da `soru1_degerlendir` kullanın. 14 Aralık'ta süreç grubuna SIGINT ile yapılan 38 denemede (gerçek terminalde Ctrl+C denenmedi) üç sonuç dosyası da (`.csv`, `.json`, `.md`) yazıldı ve bu kılavuzun önceki sürümünde anılan `KeyboardInterrupt` Traceback'leri görülmedi. Sorun yeniden üretilemediği için "düzeltildi" denemez; görürseniz zararsızdır. Görev sürerken kapatınca görülebilecek zararsız satırlar: `Sonuc beklenirken zaman asimi` (hareket ortasında kesilince), `Failed to publish log message to rosout`, `parameter_bridge` için `exit code -11`, `gazebo` için `-15`. Ayrıntı ve sayılar: [`rk6_thermal/README.md`](ros2_ws/src/rk6_thermal/README.md#bilinen-notlar).

**Kapanıştan sonra kalan süreç.** `exit_on_done:=true` ile kendi kapanan launch'tan sonra (`soru1_degerlendir` böyle çalışır), yanında başka bir ROS düğümü bağlıysa `gz-sim-main` çalışır kalabiliyor (yalnız dinleyen bir ölçüm düğümüyle görüldü; komut tek başına çalışırken 3 koşunun 3'ünde kalmadı). Kontrol ve temizlik komutu §4'te.

### 5.5 Rapor için bağlantılar

- Durum diyagramı: [`rapor/sonuclar/soru1_durum_diyagrami.png`](rapor/sonuclar/soru1_durum_diyagrami.png) (SVG ve Mermaid `.md` aynı klasörde; koddaki geçiş tablosundan üretilir)
- 5 koşunun özeti: [`rapor/sonuclar/soru1_ozet.md`](rapor/sonuclar/soru1_ozet.md); geçersiz ölçüm denemesi: [`soru1_gecersiz_testi.md`](rapor/sonuclar/soru1_gecersiz_testi.md); sanal sensör ile Gazebo eklentisi karşılaştırması: [`soru1_sensor_karsilastirma.md`](rapor/sonuclar/soru1_sensor_karsilastirma.md); eklentiyle tam koşu: [`soru1_gazebo_eklentisi_kosu.md`](rapor/sonuclar/soru1_gazebo_eklentisi_kosu.md)
- Eşik yakını: Gazebo denemeleri [`soru1_esik_ozet.md`](rapor/sonuclar/soru1_esik_ozet.md) (değerlendirmeye katılmaz), çevrimdışı benzetim [`soru1_esik_analizi.md`](rapor/sonuclar/soru1_esik_analizi.md) / `.png` ve ince tarama [`soru1_esik_ince_tarama.md`](rapor/sonuclar/soru1_esik_ince_tarama.md)
- Erişim (IK) taraması: [`soru1_erisim_testi.txt`](rapor/sonuclar/soru1_erisim_testi.txt)
- Senaryo, sensör ve gürültü modeli, algılama mesafesi, gerekçeler: [`rk6_thermal/README.md`](ros2_ws/src/rk6_thermal/README.md)
- Vize sonrası değişiklikler listesi: [README — Vize sonrası değişiklikler](ros2_ws/src/rk6_thermal/README.md#vize-sonrası-değişiklikler-vize-commit-638086f)

## 6. Final — Soru 2: 2B doluluk ızgarası haritalama

Paket: [`rk6_mapping`](ros2_ws/src/rk6_mapping) (ayrıntılar ve algoritma: [`ros2_ws/src/rk6_mapping/README.md`](ros2_ws/src/rk6_mapping/README.md)). Diğer `rk6_*` paketlerine bağlı değildir.

### 6.1 Derleme

Çalışma alanı yoksa önce §0.1. Sonra:

```bash
source /opt/ros/lyrical/setup.bash
cd ~/rt_final_ws                       # ros2_ws/src'yi gösteren çalışma alanı
colcon build --symlink-install --packages-up-to rk6_mapping    # Summary: 1 package finished
source ~/rt_final_ws/install/setup.bash
```

Birim testleri (ROS ortamı yüklüyken 43 geçer; yüklü değilken 42 geçer, `test_read_params_overrides` atlanır):

```bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu
cd "$DEPO/ros2_ws/src/rk6_mapping" && python3 -m pytest -q test
```

### 6.2 Simülasyon + haritalama (Terminal 1)

```bash
ros2 launch rk6_mapping haritalama.launch.py                  # Gazebo penceresiyle
ros2 launch rk6_mapping haritalama.launch.py rviz:=true       # + RViz (harita, lazer, TF)
ros2 launch rk6_mapping haritalama.launch.py gui:=false       # pencere açmadan
ros2 launch rk6_mapping haritalama.launch.py rviz:=true kayit:=$HOME/elle_surus_$(date +%m%d_%H%M)   # + sürüşü rosbag2'ye kaydet
```

`kayit:=<dizin>` verilirse launch, `ros2 bag record /scan /odom /tf /tf_static /clock /cmd_vel` başlatır; dizin önceden var olmamalı (bu yüzden adda tarih ve saat var; aynı dakikada ikinci kez başlatırsanız bir dakika bekleyin). Dizin zaten varsa kayıt başlamaz (`Output folder ... already exists`, `surus_kaydi` 1 koduyla çıkar) ama launch kayıtsız çalışmayı sürdürür (2026-12-13'te denendi); bu yüzden §6.3'teki "Starting recording to" doğrulamasını sürüşten önce yapın. Kayıt, launch Ctrl+C ile kapanınca düzgün kapanır. Kapanışta `parameter_bridge ... exit code -11` mesajı görülebilir; zararsızdır (köprü kapanışa kadar çalışır, kayıt ve harita etkilenmez). Kapanışta `haritalama` ve `surus_kaydi` düğümlerinde `KeyboardInterrupt` Traceback'i de görülebilir; `Recording stopped` satırı görünüyorsa kayıt sağlamdır (2026-12-13'te süreç grubuna SIGINT ile denendi: launch 0 koduyla kapandı, `ros2 bag info` kaydı okudu).

Kontrol (Terminal 2, önce `source ~/rt_final_ws/install/setup.bash`):

```bash
ros2 topic hz /scan            # ~10 Hz
ros2 topic hz /odom            # ~50 Hz
ros2 topic hz /map             # ~1 Hz (duvar saatiyle ölçer; simülasyon gerçek zamandan yavaş koşarsa düşer)
ros2 topic echo --once /map --field info
ros2 run tf2_ros tf2_echo map base_scan
```

### 6.3 Elle sürüş — PDF'in ana şartı

**Kolay yol:** aşağıdaki üç terminalin işini canlı demo paneli tek sayfadan yapar (§7): "Elle sürüş" ile başlatın, ok tuşlarıyla sürün, bitince "Turu bitir ve rapora yaz". Panel bu bölümdeki komutların aynısını çalıştırır. Terminalle yapmak için:

§6.2'deki simülasyon açıksa önce onu Ctrl+C ile kapatın; aşağıdaki Terminal 1 simülasyonu kayıtla yeniden başlatır. Üç terminal gerekir. **Her yeni terminalde önce** (yol tırnak içinde; klasör adında boşluk var):

```bash
source ~/rt_final_ws/install/setup.bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu (başka makinede kendi yolunuz)
```

**Terminal 1: simülasyon + haritalama + kayıt.** Kayıt adı her seferinde yeni olmalı (dizin önceden var olmamalı):

```bash
KAYIT=$HOME/elle_surus_$(date +%m%d_%H%M); echo $KAYIT
ros2 launch rk6_mapping haritalama.launch.py rviz:=true kayit:=$KAYIT
```

Kaydın başladığını doğrulayın: Terminal 1'de `[rosbag2_recorder]: Starting recording to '/home/<kullanıcı>/elle_surus_<aygün_saat>'` satırı görünmeli; ya da Terminal 3'te `ros2 node list` çıktısında `/rosbag2_recorder` olmalı.

**Terminal 2: elle sürüş.**

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.8
```

`i` ileri, `,` geri, `j`/`l` yerinde dönüş, `u`/`o` ileri dönerek, `k` dur. `q`/`z` iki hızı birlikte %10 artırır ya da azaltır (`w`/`x` yalnız doğrusal, `e`/`c` yalnız açısal hız). Teleop her tuşta bir komut yayınlar ve robot son komutu sürdürür: tuşu basılı tutmak gerekmez, durmak için `k`'ye basın. Tuşlar yalnız teleop terminali seçiliyken çalışır. Kapılar 1.2 m, robot 0.32 m; odalara kapılardan düşük hızla girin.

Tur kontrol listesi (bina planı: [`rk6_mapping/README.md` — Ortam](ros2_ws/src/rk6_mapping/README.md#ortam)):

- [ ] Koridor baştan sona; ortasındaki engelin iki yanı
- [ ] Koridorun altındaki A ve B odaları: kapıdan girip içeride yerinde bir tur dönün (`j`/`l`)
- [ ] Koridorun üstündeki C, D ve E odaları: aynı şekilde
- [ ] Engel arkaları: dolap, tezgâh, raf, masa ve kolonların arkasındaki gölgeler (RViz'de bilinmeyen kalan yerler)
- [ ] RViz'de bina içinde bilinmeyen alan kalmadı (RViz'deki renkler bu çalışmada denenmedi; ara kontrol aşağıda)

**Terminal 3: ara kontrol (turu bitirmeden).** Haritayı ara bir dosyaya kaydedip gerçek planla karşılaştırın; çıktıdaki `Kapsama (bos alan + gorulebilir yuzey)` satırı 1'e yakın olmalı (otomatik keşifle ulaşılan değer: [`rk6_mapping/README.md` — Sonuçlar](ros2_ws/src/rk6_mapping/README.md#sonuçlar)), üst üste çizimde (`~/ara_kontrol_ust_uste.png`) açık mavi kalan yerler henüz görülmemiş bölgelerdir:

```bash
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/ara_harita
ros2 run rk6_mapping harita_degerlendir --harita ~/ara_harita.yaml --cikti ~/ara_kontrol
```

**Terminal 3: `/map` yayın ölçümü** (launch açıkken; ~30 s sürer, çıktı rapor klasörüne yazılır):

```bash
{ ros2 topic info /map -v; timeout -s INT 30 ros2 topic hz /map; } 2>&1 | tee "$DEPO/rapor/sonuclar/soru2_map_yayini.txt"
```

Dosyada yayıncı `haritalama`, tip `nav_msgs/msg/OccupancyGrid`, QoS `TRANSIENT_LOCAL` ve `average rate` satırları görünmeli (pencere açmadan yapılan kısa denemede ~1.01 Hz; `hz` duvar saatiyle ölçer).

**Sürüş bitince** haritayı ve sonuçları rapor klasörüne yazın (Terminal 3; `KAYIT` Terminal 1'de tanımlandığı için burada en son kayıt dizini bulunur):

```bash
KAYIT=$(ls -td ~/elle_surus_* | head -1); echo $KAYIT
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:="$DEPO/rapor/sonuclar/soru2_elle_harita"
# Terminal 1'de Ctrl+C (kayıt kapanır; "Recording stopped" satırı), sonra Terminal 3'te kaydı denetleyin:
ros2 bag info "$KAYIT"                 # Duration ve Messages görünmeli
ros2 run rk6_mapping harita_degerlendir --harita "$DEPO/rapor/sonuclar/soru2_elle_harita.yaml" \
    --cikti "$DEPO/rapor/sonuclar/soru2_elle" --bag "$KAYIT" \
    --baslik "Soru 2: elle surus haritasi - gercek plan karsilastirmasi"
ros2 run rk6_mapping parametre_karsilastir --bag "$KAYIT" --cikti "$DEPO/rapor/sonuclar/soru2_elle_param"
```

`ros2 bag info` "Could not find metadata" derse kayıt düzgün kapanmamıştır (ör. süreç öldürüldü); `ros2 bag reindex "$KAYIT"` metadata dosyasını yeniden yazar, sonra değerlendirme komutları çalışır (öldürülen bir kayıtla denendi).

Bu zincir uçtan uca çalıştırıldı. Turu 24 Aralık 2026'da Mahmut demo panelinden klavyeyle sürdü (109 tuş basışı, 0,3–0,5 m/s); keşif algoritması kapalıydı. Sonuçlar `rapor/sonuclar/soru2_elle_*` ve `soru2_map_yayini.txt` dosyalarında (79,7 m, 318 s simülasyon, dolu IoU 0,883, kapsama 0,9981). Yeni bir tur "rapora yaz" ile bitirilirse aynı dosyaların üzerine yazılır.

2026-12-13'te bu bölümün komutları aynı metinle yeniden çalıştırıldı. Farklar: `DEPO` geçici ve adında boşluk olan bir klasörü gösterdi, `rviz:=true` yerine `gui:=false` kullanıldı (pencere açılmadı), robot sürülmedi ve teleop çalıştırılmadı. Çalışanlar:

- kayıt adı, `Starting recording to` satırı ve `/rosbag2_recorder` düğümü
- ara kontrol
- `/map` ölçümü (dosyaya yazıldı, ~1.01 Hz)
- boşluklu yola `harita_kaydet`
- Ctrl+C eşdeğeriyle kapanış: iş denetimi açık bir betikte, stdin `/dev/null`, süreç grubuna tek SIGINT. İki denemede 1 s'de kapandı, `Recording stopped` yazıldı, kayıt okunabildi.
- `harita_degerlendir --bag` ve `parametre_karsilastir`

SIGINT'i yok sayan arka plan betiğiyle yapılan önceki denemelerde launch kaydı SIGTERM/SIGKILL ile kapattı ve bir kayıt okunamadı; bunu betik ortamına bağlıyoruz.

### 6.4 Otomatik keşif (bonus)

```bash
ros2 launch rk6_mapping haritalama.launch.py kesif:=true
# ya da çalışan simülasyona ayrı terminalden:
ros2 run rk6_mapping kesif --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/kesif.yaml \
    -p use_sim_time:=true -p harita_dosyasi:=$HOME/harita
```

Keşif bitince düğüm `KESIF TAMAMLANDI` yazar, durur ve `harita_dosyasi` verildiyse haritayı kaydeder.

### 6.5 Sürüşü kaydetmek (parametre karşılaştırması için)

Launch'a `kayit:=$HOME/surus` vermek yeterli. Ayrı terminalden elle de kaydedilebilir:

```bash
ros2 bag record -o ~/surus --topics /scan /odom /tf /tf_static /clock /cmd_vel
```

### 6.6 Haritayı kaydetmek

```bash
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/harita     # harita.pgm + harita.yaml
# nav2_map_server kuruluysa aynı biçim:  ros2 run nav2_map_server map_saver_cli -f ~/harita
```

### 6.7 Değerlendirme

```bash
# kaydedilen haritayı gerçek planla karşılaştır (üst üste çizim + metrik tablosu)
ros2 run rk6_mapping harita_degerlendir --harita ~/harita.yaml --cikti ~/soru2_kesif
# aynı sürüşü farklı parametrelerle yeniden haritala ve karşılaştır
ros2 run rk6_mapping parametre_karsilastir --bag ~/surus --cikti ~/soru2_param
# tek ayarla bag'den harita
ros2 run rk6_mapping bagdan_harita --bag ~/surus --cikti ~/harita_010 --ayar resolution=0.10
# bag'i canlı düğümle yeniden oynatmak (aynı sonuç)
ros2 run rk6_mapping haritalama --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/haritalama.yaml -p use_sim_time:=true
ros2 bag play ~/surus --topics /scan /odom /clock
# lazer doğruluğu (robot dururken, gerçek geometriyle) ve kayıttaki tüm taramalar için
ros2 run rk6_mapping lazer_dogrula --ros-args -p use_sim_time:=true
ros2 run rk6_mapping lazer_dogrula_bag --bag ~/surus
# ortamın Gazebo görüntüsü (launch gui:=false ile açıkken; pencere açmaz) -> _ust.png, _egik.png
ros2 run rk6_mapping gazebo_goruntu --cikti "$DEPO/rapor/sonuclar/soru2_gazebo"     # DEPO: §6.3
# yerleşim (config/ortam.yaml) değiştiyse dünyayı ve ortam görüntüsünü yeniden üret
ros2 run rk6_mapping dunya_uret --png ~/ortam.png
```

## 7. Canlı demo paneli

İki soru tarayıcıdaki tek sayfadan başlatılır; robot Gazebo ve RViz pencerelerinde izlenir. Ayrıntı ve denenenler: [`ros2_ws/src/rk6_demo/README.md`](ros2_ws/src/rk6_demo/README.md).

**Derleme** (bir kez):

```bash
source /opt/ros/lyrical/setup.bash
cd ~/rt_final_ws && colcon build --symlink-install --packages-up-to rk6_demo
```

**Başlatma:** Windows'ta depo kökündeki `demo_paneli.cmd` dosyasına çift tıklayın (tarayıcı kendisi açılır). Terminalden:

```bash
source ~/rt_final_ws/install/setup.bash
ros2 run rk6_demo demo_paneli        # tarayıcıda http://127.0.0.1:8765 (localhost değil: Windows'ta her istek ~2 s gecikir)
```

Kapatmak için paneli başlattığınız pencerede Ctrl+C; açık simülasyon da kapanır.

| Sekme | Ne seçilir | Sayfada ne görünür |
|---|---|---|
| Soru 1 | Yerleşim 1–5, rastgele konum (tohum), sensör kaynağı, pencereler; küp sıcaklıkları (−25 … 95 °C) ve çıkarılacak küpler | Durum makinesi, sıradaki küp, parmak ucu sıcaklığı ve geçerliliği, uyarılar, küp küp kararlar (beklenen sınıfla) |
| Soru 2 | Elle sürüş, haritadan nokta seçme (ek özellik) ya da otomatik keşif; Gazebo, RViz, sürüş kaydı | Canlı harita, robot konumu, haritalanan alan (lazerin görebileceği yerlerin yüzdesi; rapordaki kapsama ile aynı tanım); ara kontrol, `/map` ölçümü ve "turu bitir" sonuçları (üst üste çizim sayfada) |

Elle sürüş: ok tuşları ya da W A S D, basılıyken gider, bırakınca durur; boşluk durdurur. Sayfa arka plana geçerse ya da 0,4 s komut gelmezse robot durur.

Haritadan nokta seçme: sayfadaki haritada beyaz bir yere tıklanır, robot yolu kendisi planlayıp gider; tuşa basmak ya da "Hedefi iptal et" hedefi bırakır. Gri (görülmemiş) ya da ulaşılamayan yer kabul edilmez; duvar dibine tıklanırsa hedef en yakın boş yere (en çok 0,4 m) kaydırılır. Bu tur rapora yazılamaz, çünkü ödevin istediği elle sürüş değildir.

"Turu bitir ve rapora yaz" §6.3'teki son komutları çalıştırıp `rapor/sonuclar/soru2_elle_*` ve `soru2_map_yayini.txt` dosyalarını yazar; bu dosyalar varsa üzerine yazmadan önce sorar. Öteki çıktılar `~/rk6_demo/<tarih_saat>_<soru>/` altına yazılır.
