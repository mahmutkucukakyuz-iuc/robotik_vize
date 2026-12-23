# rk6 — 6 DoF Robot Kol (ROS 2 Lyrical + Gazebo Jetty)

BLMU7619 Robot Teknolojileri projesi. `rk6`, kendi tasarımım olan 6 döner eklemli bir seri robot koldur: Fusion 360'ta tasarlandı, URDF/Xacro ile modellendi, Gazebo Jetty'de simüle edildi ve ROS 2 Lyrical üzerinden kontrol edildi. Bu dal (`final-isi-sensoru`) final projesini içerir; vize projesi aşağıda, [Vize projesi](#vize-projesi) bölümünde.

# Final projesi

PDF'in istedikleri ve her maddenin karşılığı: [`rapor/istenenler_yapilanlar.md`](rapor/istenenler_yapilanlar.md). Adım adım komutlar: [CALISTIRMA_KILAVUZU.md](CALISTIRMA_KILAVUZU.md) §0.1, §5, §6.

## Soru 1: Uç efektörde sıcaklık sensörü ve karar mekanizması

Paket: [`rk6_thermal`](ros2_ws/src/rk6_thermal) (ayrıntı: [`ros2_ws/src/rk6_thermal/README.md`](ros2_ws/src/rk6_thermal/README.md)). Gripper'ın iki parmak ucunda temaslı NTC sıcaklık sensörü var; ölçümü kendi yazdığımız sanal sensör düğümü (`virtual_thermometer`) üretir (gürültülü ADC). Robot küplere dokunup sıcaklığı 5 kademeye (çok soğuk, soğuk, ılık, sıcak, çok sıcak) ayırır ve 12 durumlu bir durum makinesiyle kademeye göre farklı tepki verir. 5 yerleşimde 40 küpün 40'ı doğru sınıflandı; ortalama görev süresi 211,9 s simülasyon ([`rapor/sonuclar/soru1_ozet.md`](rapor/sonuclar/soru1_ozet.md)). Rapor koşuları, video kaydı ve depodaki kod aynı kod özetinde (`97877287541c`); 13 Aralık'taki özgün koşular `rapor/sonuclar/soru1_onceki_6bd0b3742960/` altında arşiv.

**Video:** [`video/rk6_final_soru1_demo.mp4`](video/rk6_final_soru1_demo.mp4) (v3, 113 s)

## Soru 2: 2B doluluk ızgarası haritalama

Paket: [`rk6_mapping`](ros2_ws/src/rk6_mapping) (ayrıntı: [`ros2_ws/src/rk6_mapping/README.md`](ros2_ws/src/rk6_mapping/README.md)). Diferansiyel sürüşlü bir robot, rastgele gürültüsü olmayan lazer ve gerçek poz odometrisiyle çok odalı bir Gazebo dünyasında elle (teleop) sürülür. Kendi yazdığımız log-odds doluluk ızgarası `/map`'e yayınlanır; harita nav2 biçiminde kaydedilip gerçek planla hücre hücre karşılaştırılır. Sınır tabanlı otomatik keşif bonus olarak eklendi. Videodaki koşu otomatik keşiftir (k7): doğruluk 0,9966, dolu hücre IoU 0,894, kapsama 0,9977 ([`rapor/sonuclar/soru2_kesif_ozeti.md`](rapor/sonuclar/soru2_kesif_ozeti.md)). Keşif kapalı, komutla sürülen turda (`soru2_elle_*`) dolu hücre IoU 0,882, kapsama 0,9985; bu turu öğrenci tuşlarla değil, panelin sürüş arayüzüne komut gönderen bir betik sürdü.

**Video:** [`video/rk6_final_soru2_demo.mp4`](video/rk6_final_soru2_demo.mp4) (v6, 117 s; otomatik keşif koşusu)

## Derleme ve çalıştırma (final)

Final paketleri vize alanından ayrı bir çalışma alanında, `~/rt_final_ws`'de derlenir; `src`, bu deponun `ros2_ws/src` klasörüne sembolik bağdır. ROS 2 Lyrical ve Gazebo Jetty kurulu olmalı (aşağıdaki [Gereksinimler](#gereksinimler); `kurulum_wsl.sh` bunları kurar ama yalnız `~/rt_ws`'yi derler, final alanını kurmaz).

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

Depo makinede yoksa klonlayın, sonra yukarıdaki iki `colcon build` satırı. Final kodunun tamamı bu README'yi de içeren commit ile gelir; `a95e3c0` ve öncesi commit'lerde `rk6_mapping` ve `rk6_thermal`'ın yeni dosyaları yoktur (klonda `ros2_ws/src/rk6_mapping` klasörü yoksa eski sürümdesiniz). Commit edilecek bütün dosyaların yerel bir kopyası 2026-12-13'te, commit'ten önce denendi: klon düzeninde 5 + 1 paket derlendi; kopyada o günkü 88 + 40 birim testi geçti (bugün 138 + 43; kopya denemesi yeni testlerle tekrarlanmadı), Soru 1 ve Soru 2 launch'ları açıldı. GitHub'dan gerçek `git clone` denenmedi (ayrıntı: [Kılavuz §0.1](CALISTIRMA_KILAVUZU.md#01-final-çalışma-alanı-rt_final_ws)).

```bash
mkdir -p ~/rt_final_ws
git clone -b final-isi-sensoru https://github.com/mahmutkucukakyuz-iuc/robotik_vize.git ~/rt_final_ws/src
DEPO=~/rt_final_ws/src
```

`~/.bashrc` her terminalde vize alanını (`~/rt_ws`) yükler; final komutlarından önce her yeni terminalde `source ~/rt_final_ws/install/setup.bash` çalıştırın.

```bash
# Soru 1: tek komutla senaryo (yerleşim 1, 8 küp); gui:=false show_camera:=false pencere açmaz
ros2 launch rk6_thermal thermal_demo.launch.py
ros2 run rk6_thermal soru1_degerlendir --out ~/rk6_results/soru1       # 5 yerleşim, otomatik değerlendirme

# Soru 2: Terminal 1 simülasyon + haritalama + kayıt, Terminal 2 elle sürüş
ros2 launch rk6_mapping haritalama.launch.py rviz:=true kayit:=$HOME/elle_surus_$(date +%m%d_%H%M)
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.8
ros2 launch rk6_mapping haritalama.launch.py kesif:=true                # bonus: otomatik keşif

# Birim testleri (ROS ortamı olmadan da çalışır; rk6_mapping'de 1 test rclpy ister, yoksa atlanır)
cd "$DEPO/ros2_ws/src/rk6_thermal" && python3 -m pytest -q test         # 138 test
cd "$DEPO/ros2_ws/src/rk6_mapping" && python3 -m pytest -q test         # 43 test (ROS yokken 42 geçer, 1 atlanır)
```

Elle sürüş turu, ara kapsama kontrolü, `/map` ölçümü, haritanın kaydı ve değerlendirmesi: [CALISTIRMA_KILAVUZU.md §6.3](CALISTIRMA_KILAVUZU.md#63-elle-sürüş--pdfin-ana-şartı).

**Canlı demo paneli:** iki soru tarayıcıdaki tek sayfadan başlatılır (Soru 1'de yerleşim ve küp sıcaklıkları seçilir; Soru 2'de robot ok tuşlarıyla sürülür, harita sayfadan kaydedilip değerlendirilir), robot Gazebo ve RViz pencerelerinde izlenir. Windows'ta depo kökündeki `demo_paneli.cmd` dosyasına çift tıklayın; Linux'ta `colcon build --symlink-install --packages-up-to rk6_demo` sonra `ros2 run rk6_demo demo_paneli` ve tarayıcıda `http://127.0.0.1:8765`. Ayrıntı: [`ros2_ws/src/rk6_demo/README.md`](ros2_ws/src/rk6_demo/README.md), [Kılavuz §7](CALISTIRMA_KILAVUZU.md#7-canlı-demo-paneli).

# Vize projesi

![rk6 Gazebo'da](rapor/sonuclar/sekil1_gazebo.png)

- **Geometrik sınıf:** R ⊢ R ∥ R (articulated), 6 DoF, kaçıklıklı bilek
- **Model:** Fusion 360 tasarımından çıkarılan kinematik (DH), birleşik link mesh'leri, kütle ve atalet değerleri
- **Rapor:** [`rapor/4801260209.pdf`](rapor/4801260209.pdf) (kaynağı: [`rapor/rapor_taslak.md`](rapor/rapor_taslak.md))

## Gereksinimler

Kod **ROS 2 Lyrical + Gazebo Jetty** ile, Windows 11 üzerinde **WSL2 (Ubuntu 26.04)** ortamında test edildi.

- Ubuntu 26.04 (doğrudan ya da WSL2)
- ROS 2 Lyrical (`ros-lyrical-desktop`, `ros-dev-tools`)
- Gazebo Jetty ve köprüler: `ros-lyrical-ros-gz`, `ros-lyrical-gz-ros2-control`
- `ros-lyrical-ros2-control`, `ros-lyrical-ros2-controllers`, `ros-lyrical-xacro`, `ros-lyrical-robot-state-publisher`, `ros-lyrical-joint-state-publisher-gui`, `ros-lyrical-rviz2`, `ros-lyrical-cv-bridge`, `ros-lyrical-rqt-image-view`, `ros-lyrical-tf2-tools`
- Python: `python3-numpy`, `python3-matplotlib`, `python3-opencv`
- Final için ayrıca: `ros-lyrical-teleop-twist-keyboard`, `python3-yaml`, `python3-pil`, `python3-pytest` (bu makinede kurulu; `kurulum_wsl.sh`'nin paket listesinde yok). Eksikse: `sudo apt install -y ros-lyrical-teleop-twist-keyboard python3-yaml python3-pil python3-pytest` (paket adları `dpkg -l` ile doğrulandı; komutun kendisi bu çalışmada çalıştırılmadı)

## Kurulum

**Yol 1 — Elle (ROS 2 Lyrical ve Gazebo Jetty kuruluysa):**

```bash
mkdir -p ~/rt_ws/src && cd ~/rt_ws/src
git clone https://github.com/mahmutkucukakyuz-iuc/robotik_vize.git rk6        # varsayılan dal main (vize); colcon paketleri rk6/ros2_ws/src altında kendisi bulur
source /opt/ros/lyrical/setup.bash
cd ~/rt_ws && colcon build --symlink-install && source install/setup.bash
```

Derleme sonunda `Summary: 3 packages finished` görünmelidir (vize dalı `main`; bu dalda `ros2_ws/src` altında 7 paket var, final için yukarıdaki [Derleme ve çalıştırma (final)](#derleme-ve-çalıştırma-final)).

**Yol 2 — Kurulum betiği (sıfırdan Ubuntu 26.04 / WSL2):** [`kurulum_wsl.sh`](kurulum_wsl.sh) ROS 2 Lyrical, Gazebo Jetty ve bağımlılıkları kurar, `~/.bashrc`'ye ROS ortamını ve WSL ekran kartı ayarlarını ekler, betiğin bulunduğu deponun `ros2_ws/src` klasöründeki paketleri `~/rt_ws/src`'ye kopyalayıp orada derler (bu daldan çalıştırılırsa 7 paketin hepsi):

```bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu
bash "$DEPO/kurulum_wsl.sh"
```

Kurulumdan sonra her yeni terminal `~/.bashrc` üzerinden `~/rt_ws/install/setup.bash`'i yükler; yüklenmediyse `source ~/rt_ws/install/setup.bash` çalıştırın. Ödev kısmı ile ekstra senaryo aynı anda çalıştırılmaz. Adım adım anlatım, argümanlar, kontrol komutları ve sorun giderme için: [CALISTIRMA_KILAVUZU.md](CALISTIRMA_KILAVUZU.md)

## Ödevin istedikleri

Paketler: [`rk6_description`](ros2_ws/src/rk6_description) (model) ve [`rk6_control`](ros2_ws/src/rk6_control) (node'lar). Bu kısım ekstra paketi kullanmaz; o olmadan da derlenir ve çalışır.

- **Robot modeli:** URDF/Xacro, Fusion 360'tan gelen mesh'ler, kütle ve atalet değerleri, eklem limitleri, Gazebo dünyası
- **Sensörler:** bilek kamerası (`/wrist_camera/image_raw`), IMU (`/imu`), eklem durumları (`/joint_states`), uç efektör konumu (`/ee_pose`)
- **Kontrol:** `ros2_control` + `gz_ros2_control`; eklemler hem topic (`/arm_controller/joint_trajectory`) hem action (`/arm_controller/follow_joint_trajectory`) ile, radyan cinsinden
- **Düz kinematik hata analizi (T1–T10):** DH modeli ile Gazebo ölçümü arasındaki ortalama hata **0.245 µm**, standart sapma **0.137 µm** ([`rapor/sonuclar/fk_error_20261030_123836.md`](rapor/sonuclar/fk_error_20261030_123836.md))
- **3 konfigürasyon ve görselleştirme:** `motion_sequence` kolu Home → K1 → K2 → K3 → Home sırasıyla götürür; `visualizer` eklem açılarını canlı grafikte, kamera görüntüsünü ayrı pencerede gösterir

```bash
ros2 launch rk6_description gazebo.launch.py rviz:=true   # Terminal 1: simülasyon
ros2 launch rk6_control demo.launch.py                     # Terminal 2: Home → K1 → K2 → K3 → Home
ros2 launch rk6_control fk_analysis.launch.py              # Terminal 2: T1–T10 hata analizi
```

**Video:** [`video/rk6_vize_demo.mp4`](video/rk6_vize_demo.mp4)

## Ekstra çalışmalar

Paket: [`rk6_manipulation`](ros2_ws/src/rk6_manipulation) (ödev kapsamı dışında, ayrı senaryo ve kendi küplü dünyası).

- **Gripper:** iki parmaklı paralel gripper, metre cinsinden hedeflerle `gripper_controller` üzerinden açılıp kapanır
- **Ters kinematik:** Jacobian tabanlı sayısal çözücü (`ik.py`), `ik_goto` ile gripper'ı verilen noktaya götürme
- **Al-bırak:** `pick_place`, konumu bilinen küpleri alıp başka noktaya bırakır
- **Kamerayla tara ve diz:** `scan_and_stack`, bilek kamerasıyla zemindeki küpleri bulur ve robotun önüne üst üste dizer

```bash
ros2 launch rk6_manipulation stack_demo.launch.py          # tek komut: küplü simülasyon + tara ve diz
```

**Video:** [`video/rk6_ekstra_demo.mp4`](video/rk6_ekstra_demo.mp4)

## Rapor

Final raporu: [`rapor/final/`](rapor/final) (`py -3 rapor/final/rapor_uret.py`, sayıları `rapor/sonuclar/` dosyalarından okur). Aşağıdaki satırlar vize raporu içindir.

[`rapor/4801260209.pdf`](rapor/4801260209.pdf): model, sınıflandırma, DH çerçeveleri, düz kinematik, hata analizi ve hareket görevi (§1–§6, §7); ekstra çalışmalar §6A ve §7.2b'de. Markdown kaynağı [`rapor/rapor_taslak.md`](rapor/rapor_taslak.md).

## Klasör yapısı

| Yol | Açıklama |
|---|---|
| [`ros2_ws/src/rk6_description`](ros2_ws/src/rk6_description) | URDF/Xacro modeli, mesh'ler, gripper, sensörler, kontrolcü ayarları, Gazebo dünyası ve launch dosyaları |
| [`ros2_ws/src/rk6_control`](ros2_ws/src/rk6_control) | Ödev node'ları: `ee_pose_publisher`, `motion_sequence`, `visualizer`, `fk_error_analysis` |
| [`ros2_ws/src/rk6_manipulation`](ros2_ws/src/rk6_manipulation) | Ekstra: ters kinematik, `ik_goto`, `pick_place`, `scan_and_stack`, küplü dünya |
| [`ros2_ws/src/rk6_thermal`](ros2_ws/src/rk6_thermal) | Final Soru 1: sanal sıcaklık sensörü, NTC çevirici, durum makineli karar düğümü, yerleşimler, değerlendirme |
| [`ros2_ws/src/rk6_fingertip_thermometer`](ros2_ws/src/rk6_fingertip_thermometer) | Final Soru 1: aynı sensör modelinin Gazebo C++ eklentisi (`sensor_source:=gazebo`) |
| [`ros2_ws/src/rk6_ir_thermometer`](ros2_ws/src/rk6_ir_thermometer) | İlk denenen temassız IR termometre; kullanılmıyor |
| [`ros2_ws/src/rk6_mapping`](ros2_ws/src/rk6_mapping) | Final Soru 2: haritalama robotu ve dünyası, log-odds doluluk ızgarası, harita kaydı, keşif, değerlendirme |
| [`ros2_ws/src/rk6_demo`](ros2_ws/src/rk6_demo) | Final canlı demo paneli: tarayıcıdan senaryo seçimi, elle sürüş, harita kaydı (başlatıcı: `demo_paneli.cmd`) |
| [`ros2_ws/README.md`](ros2_ws/README.md) | Vize paketlerinin (`rk6_description`, `rk6_control`, `rk6_manipulation`) ve topic/action'ların ayrıntılı açıklaması; final paketleri kendi README'lerinde |
| [`rk6_fk.py`](rk6_fk.py) | ROS'tan bağımsız DH düz kinematik betiği |
| [`rapor/`](rapor) | Vize raporu (PDF ve Markdown kaynağı), şekil betikleri, final için [`istenenler_yapilanlar.md`](rapor/istenenler_yapilanlar.md), ölçüm sonuçları ve şekiller ([`rapor/sonuclar/`](rapor/sonuclar)) |
| [`video/`](video) | Demo videoları: vize ödev kısmı ve ekstra çalışmalar, final Soru 1 ve Soru 2 ([`video/KURGU-NOTU.md`](video/KURGU-NOTU.md)) |
| [`CALISTIRMA_KILAVUZU.md`](CALISTIRMA_KILAVUZU.md) | Adım adım çalıştırma ve kontrol komutları |
| [`kurulum_wsl.sh`](kurulum_wsl.sh) | Windows + WSL2 (Ubuntu 26.04) için ROS 2 Lyrical / Gazebo Jetty kurulum betiği |

```
.
├── README.md
├── CALISTIRMA_KILAVUZU.md        # çalıştırma kılavuzu
├── kurulum_wsl.sh                # WSL2 kurulum betiği
├── rk6_fk.py                     # bağımsız DH FK
├── ros2_ws/src/
│   ├── rk6_description/          # urdf/, meshes/, config/, launch/, worlds/, rviz/
│   ├── rk6_control/              # ödev node'ları ve launch'ları
│   ├── rk6_manipulation/         # ekstra: IK, algılama, al-bırak, dizme
│   ├── rk6_thermal/              # final Soru 1: sensör, durum makinesi, değerlendirme
│   ├── rk6_fingertip_thermometer/ # final Soru 1: Gazebo C++ eklentisi
│   ├── rk6_ir_thermometer/       # kullanılmıyor (ilk IR denemesi)
│   ├── rk6_mapping/              # final Soru 2: haritalama
│   └── rk6_demo/                 # final canlı demo paneli (tarayıcıdan seçim, elle sürüş)
├── rapor/
│   ├── 4801260209.pdf            # vize raporu
│   ├── rapor_taslak.md           # vize raporunun kaynağı
│   ├── sekil*.py                 # şekil betikleri
│   └── sonuclar/                 # şekiller, FK hata tabloları, demo kayıtları, final sonuçları (soru1_*, soru2_*)
│       ├── soru1_onceki_6bd0b3742960/  # Soru 1'in 13 Aralık'taki özgün koşuları (arşiv)
│       └── soru2_k5/             # Soru 2'nin önceki rapor koşusu (arşiv)
└── video/
    ├── rk6_vize_demo.mp4         # ödevin istedikleri
    ├── rk6_ekstra_demo.mp4       # ekstra çalışmalar
    ├── rk6_final_soru1_demo.mp4  # final Soru 1 (v3)
    ├── rk6_final_soru2_demo.mp4  # final Soru 2 (v6)
    ├── rk6_final_soru1_demo_v1.mp4, _v2.mp4        # Soru 1 eski sürümler (arşiv)
    ├── rk6_final_soru2_demo_v1.mp4, _v2.mp4, _v3.mp4   # Soru 2 eski sürümler (arşiv)
    ├── rk6_final_demo*.mp4       # 6 küplü eski dünya ve ilk denemeler (arşiv)
    └── KURGU-NOTU.md             # kurgu notları, sayıların kaynakları, üretim komutları
```

Robotun Fusion 360 tasarımından URDF modeline nasıl aktarıldığı raporun §1.1 bölümünde anlatılır. URDF'in kullandığı link mesh'leri [`ros2_ws/src/rk6_description/meshes`](ros2_ws/src/rk6_description/meshes) altındadır.
