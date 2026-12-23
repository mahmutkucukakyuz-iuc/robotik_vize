# rk6_mapping: Soru 2, 2B doluluk ızgarası haritalama

Final projesi Soru 2. Gazebo Jetty'de diferansiyel sürüşlü bir robot, lazer tarayıcısı (rastgele gürültü yok) ve gürültüsüz gerçek poz odometrisiyle çok odalı bir binayı geziyor. Robot `teleop_twist_keyboard` ile elle sürülür; sınır tabanlı otomatik keşif bonus olarak eklendi. Kendi yazdığımız haritalama düğümü bu verilerden log-odds doluluk ızgarası üretiyor ve `/map` konusunda `nav_msgs/msg/OccupancyGrid` olarak yayınlıyor. Harita nav2 biçiminde (`.pgm` + `.yaml`) kaydediliyor ve ortamın gerçek planıyla hücre hücre karşılaştırılıyor. Hazır SLAM ya da haritalama paketi (slam_toolbox, Cartographer, GMapping) kullanılmadı.

Paket `ros2_ws/src/rk6_mapping` altında. Diğer `rk6_*` paketlerine bağımlı değil; tek başına derlenip çalışır.

## İçerik

| Dosya | Görev |
|---|---|
| `config/ortam.yaml` | **Tek yerleşim tanımı**: duvarlar, kutular, silindirler, robot başlangıcı, harita alanı |
| `worlds/rk6_harita_dunyasi.sdf` | `ortam.yaml`'dan üretilen Gazebo dünyası (elle değiştirilmez) |
| `models/rk6_diffbot.sdf` | Robot: iki tahrik tekeri + iki sarhoş teker, `gpu_lidar` lazer, gerçek poz odometrisi |
| `config/gz_kopru.yaml` | ros_gz_bridge: `/clock`, `/scan`, `/odom`, `/tf`, `/cmd_vel` |
| `config/haritalama.yaml` | Haritalama düğümü parametreleri |
| `config/kesif.yaml` | Keşif / rota izleyici parametreleri |
| `launch/haritalama.launch.py` | Tek komut: dünya + robot + köprü + statik TF + haritalama (+ RViz, + keşif) |
| `rk6_mapping/grid.py` | Bresenham ışın izleme ve log-odds ızgara (ROS'suz çekirdek) |
| `rk6_mapping/pose_buffer.py` | Zaman damgalı poz tamponu, taramanın anındaki pozun interpolasyonu |
| `rk6_mapping/mapper_node.py` | `haritalama` düğümü (`/scan` + `/odom` → `/map`) |
| `rk6_mapping/map_io.py`, `map_saver.py` | nav2 uyumlu `.pgm`/`.yaml` yazma ve okuma, `harita_kaydet` düğümü |
| `rk6_mapping/planning.py`, `explorer.py` | Sınır (frontier) tabanlı keşif (bonus) ve senaryolu rota izleyici |
| `rk6_mapping/layout.py`, `metrics.py`, `evaluate.py` | Gerçek ızgara üretimi, metrikler, üst üste çizim |
| `rk6_mapping/bag_mapper.py`, `param_sweep.py` | Kayıtlı sürüşten (rosbag2) haritayı yeniden üretme, parametre karşılaştırması |
| `rk6_mapping/scan_check.py` | Lazer doğruluğu: canlı (`lazer_dogrula`) ve kayıtlı sürüş için (`lazer_dogrula_bag`) |
| `rk6_mapping/gazebo_goruntu.py` | Çalışan dünyaya geçici kamera ekleyip Gazebo görüntüsü alma (pencere açmadan) |
| `test/` | pytest birim testleri (43 test; biri rclpy ister, ROS ortamı yokken atlanır) |

## Robot

`rk6_diffbot` kendi tasarımımız olan basit bir diferansiyel sürüşlü robottur (SDF):

- Gövde 0.32 × 0.26 × 0.08 m, iki tahrik tekeri (yarıçap 0.05 m, tekerler arası 0.30 m), önde ve arkada sürtünmesiz küresel sarhoş teker.
- Hareket: `gz-sim-diff-drive-system`, komut `/cmd_vel` (`geometry_msgs/msg/Twist`). Hız sınırı 0.6 m/s ve 2 rad/s.
- Lazer: `gpu_lidar`, yerden 0.20 m yükseklikte, 1440 ışın (0.25° aralık, tam tur), 0.12–12 m menzil, 10 Hz, çerçeve `base_scan`.
- Odometri: `gz-sim-odometry-publisher-system`, modelin simülasyondaki **gerçek dünya pozu**, 50 Hz, `/odom` ve `odom → base_footprint` TF'i.

**Gürültü.** Lazer sensöründe `<noise>` elemanı yoktur; robot dururken ardışık taramalar arasındaki fark ölçüldü ve 0 çıktı, yani **rastgele gürültü yok**. Ancak `gpu_lidar` deterministik ölçüm hataları veriyor (aşağıda); bunlar ölçüldü ve haritalamada büyük ölçüde filtrelendi, ama tamamı temizlenmiyor. Odometri tekerlek dönüşünden değil gerçek pozdan gelir (`gaussian_noise` verilmedi, yani sıfır). Bu yüzden tekerlek kayması da odometriye karışmaz. Diff-drive sisteminin kendi tekerlek odometrisi ayrı konulara (`/rk6_diffbot/teker_odometrisi`, `/rk6_diffbot/teker_tf`) yönlendirildi ve ROS'a köprülenmez. Odometri çerçevesi Gazebo dünya çerçevesiyle çakışıktır; `map → odom` birim dönüşümdür.

TF ağacı: `map → odom → base_footprint → {base_link, base_scan}`.

**Lazer doğruluğu ölçümü** ([`rapor/sonuclar/soru2_lazer_dogrulama.md`](../../../rapor/sonuclar/soru2_lazer_dogrulama.md)). Robot dört farklı pozda durdurulup her ışın, yerleşimden analitik ışın atmayla bulunan gerçek mesafeyle karşılaştırıldı (`ros2 run rk6_mapping lazer_dogrula`). Medyan hata 0.4–0.7 mm. Rastgele gürültü yok, ama `gpu_lidar` derinlik görüntüsünden ölçtüğü için deterministik hatalar var:

- **Ek-yeri ışınları.** 0.5 m'den büyük hataların çoğu her taramada aynı dört ışında: −135°, −45°, +45°, +135°. Bu açılar 360°'yi oluşturan dört 90°'lik GPU kamerasının ek yerlerine denk geliyor (yorumumuz). Keşif kayıtlarının tamamında (`lazer_dogrula_bag`) bu dört ışın, 0.5 m'den büyük hataların %62.3 (k5: 10 473 / 16 825) ve %65.7'sini (k3: 13 841 / 21 061) oluşturdu.
- **Kenarlar.** Kapı ve engel kenarlarında hatalı ölçümler çıkıyor.
- **Sıyırma açısı.** Duvara çok sıyırarak gelen ışınlarda mesafe fazla çıkıyor.

İlk sürümde (360 ışın) bu hatalar haritada bina dışına taşan boş ışınlara yol açtı. Önlemler:

- Işın sayısı 1440'a çıkarıldı.
- Dört ek-yeri ışını haritalamada atlanıyor (`ignore_beam_angles`).
- Bir sıyırma filtresi eklendi (aşağıda).

Maske ve filtre büyük hataların yaklaşık üçte ikisini atıyor, hepsini değil: k5 kaydında 0.5 m'den büyük hatalı 5 709 ölçüm (ışınların %0.115'i, en büyüğü 10.7 m) haritalamaya giriyor. k5 haritasında yine de yalnız 1 yanlış dolu hücre ve bina dışında 0 bilinen hücre kaldı (k7: 3 ve 0); bunu log-odds birikiminin tek tük hataları bastırmasına bağlıyoruz (yorum, ayrıca ölçülmedi).

CPU lidar (`type="lidar"`) da denendi, ama Gazebo Jetty desteklemiyor ("Sensor type LIDAR not supported yet").

## Ortam

Kaynak: **kendi üretimimiz** (hazır dünya kullanılmadı). 14 m × 10 m bir bina:

- Ortada x boyunca 2 m genişliğinde bir koridor, koridorun altında 2 oda (A, B), üstünde 3 oda (C, D, E).
- Kapılar 1.2 m genişliğinde. Duvarlar 0.15 m kalınlığında ve 1 m yüksekliğinde.
- 6 kutu ve 5 silindir engel (dolap, tezgâh, raf, masa, kolon vb.). Biri koridorun ortasında.
- Tamamı statik.

![Ortamın üstten planı (yerleşim tanımından çizim)](../../../rapor/sonuclar/soru2_ortam.png)

Dünya SDF'i ve gerçek (ground-truth) doluluk ızgarası aynı `config/ortam.yaml` tanımından üretilir. Bu yüzden ikisi ayrışamaz. Bir test de (`test_world_sdf_in_sync_with_layout`) kayıtlı SDF'in yerleşimden yeniden üretilenle aynı olduğunu denetler. Engel yüzeyleri 0.025 m'nin tek katlarına denk getirildi; 0.05, 0.10 ve 0.20 m'lik ızgaralarda hiçbir yüzey hücre sınırına düşmez. Yerleşimi değiştirdikten sonra:

```bash
ros2 run rk6_mapping dunya_uret --png ~/ortam.png     # SDF'i yeniler, ortamın üstten görüntüsünü çizer
```

**Gazebo görüntüsü.** `gazebo_goruntu` aracı çalışan dünyaya geçici, statik bir kamera ekler, görüntüyü `ros_gz_bridge` ile alır ve PNG olarak kaydeder. Pencere açmaz, `gui:=false` (yalnız sunucu, `gz sim -s`) ile çalışır. Bu makinede `--headless-rendering` kamerada çöküyor, ama `-s` kipinde kamera da lazer gibi sorunsuz render ediliyor.

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false              # terminal 1
ros2 run rk6_mapping gazebo_goruntu --cikti "$DEPO/rapor/sonuclar/soru2_gazebo"   # terminal 2 -> _ust.png, _egik.png (DEPO: Derleme ve çalıştırma bölümü)
```

![Gazebo, üstten](../../../rapor/sonuclar/soru2_gazebo_ust.png)

![Gazebo, eğik](../../../rapor/sonuclar/soru2_gazebo_egik.png)

## Haritalama algoritması

`haritalama` düğümü (`rk6_mapping/mapper_node.py`, çekirdek `grid.py`) log-odds doluluk ızgarası tutar.

**Poz eşleştirme.** Her `/odom` mesajı (50 Hz) zaman damgasıyla bir tampona yazılır. Gelen tarama, tampon o taramanın zaman damgasını kapsayana kadar kuyrukta bekler. Sonra iki odometri örneği arasında doğrusal interpolasyonla (açıda en kısa yay) taramanın anındaki poz bulunur ve lazer ofseti eklenir. Robot dönerken tarama bir önceki ya da sonraki pozla işlenmediği için duvarlar bulaşmaz. Yalnız mesaj damgaları kullanıldığı için canlı simülasyonda ve rosbag'den yeniden oynatmada aynı sonuç çıkar.

**Sıyırma / karışık piksel filtresi** (`grid.grazing_filter`, `laser_filters` paketindeki ScanShadowsFilter'a benzer). Her ışının uç noktası için yüzey yönü, komşu uç noktalardan tek taraflı olarak tahmin edilir. Işın ile yüzey arasındaki açı iki tarafta da `min_incidence_deg`'den (10°) küçükse o dönüş atılır. Bu, çok sıyırarak gelen duvar ölçümlerini ve kenarlardaki karışık pikselleri temizler. Gerçek bir kenar noktasının en az bir komşusu aynı yüzeyde olduğu için kenar noktası korunur. Maske ve filtre birlikte ışınların k5 kaydında (bag play denemesi) %1.25'ini, k7 koşusunda canlı düğümde %1.05'ini attı.

**Hücre güncelleme yöntemi.** Her taramada:

1. Her ışın için uç nokta hesaplanır (`beam_step` ile alt örnekleme yapılabilir).
   - Geçerli dönüş (`range_min ≤ r < range_max` ve `r ≤ max_range`): uç nokta bir engeldir.
   - `inf`, `r ≥ range_max` ya da `r > max_range`: ışın `max_range`'e kadar boştur, uç hücre dolu sayılmaz.
   - `nan`, `-inf`, `r < range_min`: ışın atlanır.
2. Lazerin hücresinden uç hücreye Bresenham çizgisi çizilir. Uç hücre hariç geçilen tüm hücreler "boş" gözlemi alır. Geçerli dönüşün uç hücresi "dolu" gözlemi alır.
3. Bir taramada her hücre en fazla bir kez güncellenir. O taramada dolu gözlenen hücreye aynı taramadaki komşu ışınlardan boş güncellemesi verilmez; böylece duvarı sıyırarak geçen ışınlar duvarı aşındırmaz.
4. Log-odds güncellemesi: dolu için `L += l_occ`, boş için `L += l_free`. Ardından `L` değeri `[l_min, l_max]` aralığına sınırlanır (clamp). Sınırlama sayesinde harita doymaz ve sonradan değişime kapanmaz.
5. Yayın: `p = 1 / (1 + e^(−L))`, hücre değeri `round(100·p)`. Hiç gözlenmemiş hücre −1 (bilinmeyen) olarak kalır. Bunun için ayrı bir "gözlendi" maskesi tutulur; `L = 0` bilinmeyen anlamına gelmez.

`/map`, `transient_local` QoS ile 1 Hz yayınlanır (sonradan bağlanan RViz ya da harita kaydedici son haritayı hemen alır).

**Parametreler** (`config/haritalama.yaml`):

| Parametre | Varsayılan | Anlamı |
|---|---|---|
| `resolution` | 0.05 m | hücre boyu |
| `width`, `height` | 16 m, 12 m | harita boyutu |
| `origin_x`, `origin_y` | −1, −1 m | haritanın sol alt köşesi |
| `l_occ` | 0.85 (p = 0.70) | dolu gözlem artışı |
| `l_free` | −0.4 (p = 0.40) | boş gözlem artışı |
| `l_min`, `l_max` | −2.0, 3.5 (p = 0.12, 0.97) | log-odds sınırları |
| `max_range` | 10 m | bundan uzak dönüşler engel sayılmaz |
| `beam_step` | 1 | ışın alt örnekleme (1 = 1440 ışın, 4 = 360 ışın) |
| `min_incidence_deg` | 10° | sıyırma / karışık piksel filtresi (0 = kapalı) |
| `ignore_beam_angles` | [−135, −45, 45, 135]° | atlanan ışın açıları (gpu_lidar kamera ek yerleri) |
| `laser_x`, `laser_y`, `laser_yaw` | 0 | `base_footprint → base_scan` yatay ofseti |
| `publish_rate` | 1 Hz | `/map` yayın hızı |

## Keşif (bonus)

`kesif` düğümü (`explorer.py`, `planning.py`) sınır tabanlı otomatik keşif yapar:

1. `/map` 0.10 m'lik kaba bir planlama ızgarasına indirgenir (blokta dolu hücre varsa dolu, gözlenmiş boş hücre varsa boş, hepsi −1 ise bilinmeyen).
2. Sınır hücresi: 4-komşularından biri bilinmeyen olan boş hücre. Sınırlar 8-komşulukla kümelenir, 4 hücreden küçük kümeler atılır.
3. Engeller robot yarıçapı (0.22 m) kadar şişirilir. Robottan tüm hücrelere bir kez Dijkstra çalıştırılır (8-komşu, köşe kesmeden, duvara 0.5 m'den yakın hücrelere ek maliyet).
4. **Bakış noktası.** Bir kümenin "hedef hücreleri", sınır hücrelerine 4-komşu olan bilinmeyen hücrelerdir; robotun görmesi gereken yer bunlardır. Bir hücre, arasındaki bütün hücreleri boş olan bir Bresenham çizgisiyle (görüş hattı; arada dolu ya da bilinmeyen bir hücre varsa görüş kesilir) ve `gorus_menzili` (3.5 m) içinde ulaştığı hedef hücreleri "görür". Görüş hattı, haritalama düğümünün ışın izlemesiyle aynı tamsayı Bresenham adımlarını kullanır. İlk denemede kümeye 0.6 m'den yakın ulaşılabilir hücrelerden en az `min_gorunen` (3) hedef hücre gören ve yolu en kısa olan seçilir. Böyle bir hücre yoksa kümeyi görebilen daha uzak bir bakış noktası aranır; o da yoksa eski davranışla kümeye en yakın hücreye gidilir. Puanı `yol uzunluğu − 0.05 × küme boyu` en düşük olan küme hedef olur. Ulaşılan ya da 12 s'de yaklaşılamayan hedefler kara listeye girer; bunların 0.6 m çevresinde bir daha hedef seçilmez.
5. **Sınır temizlenmezse başka bakış noktasından yeniden deneme.** Robot hedefe vardığında hedeflediği küme haritada hâlâ duruyorsa (kaydedilen hücrelerinin en az yarısı hâlâ bir sınıra 0.5 m yakın) deneme başarısız sayılır. Robot önce varıştan sonra yayınlanan `/map`'i bekler (en çok 1.5 s), karar eski haritayla verilmez. Küme atılmaz. Önceki bakış noktalarından en az `bakis_ayrimi` (0.8 m) uzak, ulaşılabilir ve hedef hücrelerden en az 3'ünü gören adaylar arasından, en çok göreninkinin %70'inden fazlasını görenler içinde yolu en kısa olan yeni bakış noktası olur. Adaylar 0.2 m aralıklı seyreltilmiş ızgaradan alınır. Küme başına en çok `bakis_deneme_sayisi` (3) deneme yapılır. Hak ya da aday bakış noktası kalmayınca küme "gözlenemez" sayılır ve bir daha hedeflenmez. Kümenin büyük kısmı temizlendiyse (ör. robot bir odaya girdikçe ilerleyen sınır) kalan sınır yeni bir iş sayılır, deneme hakkı harcanmaz. Önceki sürümün ziyaret kuralı da bir deneme olarak korunuyor: robot başka bir hedef için kümenin 1 m yakınından geçtiği hâlde küme durmuşsa bu 1 deneme sayılır ve o nokta da denenmiş bakış noktasıdır. `bakis_deneme_sayisi: 1` atlama kuralı açısından eski davranışı (ilk ziyaretten sonra atla) verir; ilk hedef seçimi yine görüş hattına bakar. Sonsuz gidip gelmeye karşı üç koruma var: küme başına deneme sınırı, kara liste (her ulaşılan hedefin 0.6 m çevresi kapanır, bu yüzden hedef sayısı sonludur) ve `maks_sure`. Düğüm her yeniden denemeyi ve vazgeçmeyi günlüğe yazar: `sinir temizlenmedi -> baska bakis noktasindan tekrar (deneme 2/3): kume merkezi (x, y), bakis (x, y), gorulen hedef n/m` ve `sinir gozlenemez sayildi (...)`.
   Mevcut hedefin kümesi hâlâ duruyorsa yeni aday ancak yolu 1.5 m daha kısaysa seçilir (`degistirme_payi`); bakış noktası kümeden uzak olabileceği için bu denetim hedefin değil, kümenin durumuna bakar.
   Yol saf takip (pure pursuit, 0.45 m ileri bakış) ile izlenir. Plan her 2 s'de yenilenir.
6. Çarpışma önleme lazerle yapılır: hareket yönündeki ±34°'lik sektörde engel 0.30 m'den yakınsa robot durur, kısa bir süre geri çekilip döner ve yeniden plan yapar.
7. Ulaşılabilir sınır kalmayınca robot durur, `/kesif/tamamlandi` yayınlanır ve `harita_dosyasi` verildiyse harita kaydedilir.

`mod:=rota` ile aynı düğüm verilen noktaları (`rota: [x1, y1, x2, y2, ...]`) sırayla gezen senaryolu bir yol izleyiciye dönüşür. Bu modda bilinmeyen hücreler iyimser biçimde geçilebilir sayılır:

```bash
ros2 run rk6_mapping kesif --ros-args -p use_sim_time:=true -p mod:=rota -p "rota:=[4.0, 5.0, 2.7, 2.5, 2.7, 8.0]"
```

## Derleme ve çalıştırma

Paket ROS 2 Lyrical ve Gazebo Jetty ile, WSL2 Ubuntu 26.04 üzerinde test edildi. Kullandığı paketler: `ros_gz_sim`, `ros_gz_bridge`, `tf2_ros`, `nav_msgs`, `rosbag2_py`, `teleop_twist_keyboard`; Python tarafında `numpy`, `opencv`, `matplotlib`, `yaml`. nav2, slam_toolbox ya da turtlebot3 gerekmez.

Çalışma alanı (`~/rt_final_ws`, `src` deponun `ros2_ws/src` klasörüne bağlı) yoksa önce [CALISTIRMA_KILAVUZU.md §0.1](../../../CALISTIRMA_KILAVUZU.md#01-final-çalışma-alanı-rt_final_ws). `DEPO` deponun yoludur; klasör adında boşluk olduğu için hep tırnak içinde yazılır.

```bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu (başka makinede kendi yolunuz)
source /opt/ros/lyrical/setup.bash
cd ~/rt_final_ws && colcon build --symlink-install --packages-up-to rk6_mapping    # Summary: 1 package finished
source ~/rt_final_ws/install/setup.bash
cd "$DEPO/ros2_ws/src/rk6_mapping" && python3 -m pytest -q test      # birim testleri: 43 geçer (ROS ortamı yokken 42 geçer, 1 atlanır)
```

### Ana yol: elle sürüş ile haritalama (PDF'in istediği)

Her yeni terminalde önce `source ~/rt_final_ws/install/setup.bash` ve yukarıdaki `DEPO=...` satırı (`~/.bashrc` yalnız vize alanını yükler). Tur kontrol listesi, turu bitirmeden ara kapsama kontrolü ve `/map` yayın ölçümü: [CALISTIRMA_KILAVUZU.md §6.3](../../../CALISTIRMA_KILAVUZU.md#63-elle-sürüş--pdfin-ana-şartı).

```bash
# Terminal 1: dünya + robot + köprü + haritalama + RViz; sürüş her seferinde yeni bir dizine kaydedilir
#   (kayit dizini önceden var olmamalı, adda ay-gün ve saat var; dizin varsa kayıt başlamaz ama launch sürer;
#    terminalde Ctrl+C ile kapanınca kayıt düzgün kapanır; betikle öldürülen k7 kaydında metadata yazılmadı,
#    o durumda: ros2 bag reindex <dizin>)
KAYIT=$HOME/elle_surus_$(date +%m%d_%H%M); echo $KAYIT
ros2 launch rk6_mapping haritalama.launch.py rviz:=true kayit:=$KAYIT
#   kayıt başladı mı: bu terminalde "[rosbag2_recorder]: Starting recording to ..." satırı,
#   ya da başka terminalde `ros2 node list` çıktısında /rosbag2_recorder

# Terminal 2: elle sürüş. Bir tuşa bir kez basmak robotu o komutla sürdürür (tuşu basılı tutmak gerekmez);
#   durmak için k (ya da hareket tuşu olmayan herhangi bir tuş). Dar kapılar için düşük hız önerilir.
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.8
#   i ileri, , geri, j / l yerinde dön, u / o ileri dönerek, k dur; q / z hızı artırır / azaltır

# Bütün odaları ve koridoru gezdikten sonra Terminal 3: haritayı kaydet (nav2 biçimi)
KAYIT=$(ls -td ~/elle_surus_* | head -1); echo $KAYIT        # Terminal 1'deki en son kayıt dizini
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:="$DEPO/rapor/sonuclar/soru2_elle_harita"
# Terminal 1'de Ctrl+C (kayıt kapanır). Kaydı denetle; "metadata" hatası verirse: ros2 bag reindex "$KAYIT"
ros2 bag info "$KAYIT"
# Sonra değerlendirme: üst üste çizim + metrikler + yol
ros2 run rk6_mapping harita_degerlendir --harita "$DEPO/rapor/sonuclar/soru2_elle_harita.yaml" \
    --cikti "$DEPO/rapor/sonuclar/soru2_elle" --bag "$KAYIT" \
    --baslik "Soru 2: elle surus haritasi - gercek plan karsilastirmasi"
# Parametre karşılaştırması aynı elle sürüş kaydıyla (8 ayar)
ros2 run rk6_mapping parametre_karsilastir --bag "$KAYIT" --cikti "$DEPO/rapor/sonuclar/soru2_elle_param"
```

Bu zincir (kayıtlı launch, teleop, `harita_kaydet`, `bagdan_harita`, `harita_degerlendir --bag`) teleop'a betikle tuş gönderilerek kısa bir denemede uçtan uca çalıştırıldı. O denemede `/cmd_vel` yayıncısı teleop'tu, bag düzgün kapandı (494 tarama, 7 `/cmd_vel` mesajı) ve canlı kaydedilen harita bag'den çevrimdışı üretilenle aynı çıktı (76 800 hücrenin 0'ı farklı). Turu 23 Aralık 2026'da Mahmut'un isteğiyle yapay zekâ yardımcısı sürdü: komutları panelin elle sürüş arayüzüne betikle gönderdi, robotu elle seçilen ara noktalara yöneltti; keşif algoritması kapalıydı. Sonuçları `soru2_elle_*` dosyalarında; bir insanın tuşlarla sürdüğü tam tur henüz yok.

### Bonus: otomatik keşif

```bash
ros2 launch rk6_mapping haritalama.launch.py kesif:=true kayit:=$HOME/kesif_surus
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/harita        # "KESIF TAMAMLANDI" yazınca
ros2 run rk6_mapping harita_degerlendir --harita ~/harita.yaml --cikti ~/soru2_kesif --bag ~/kesif_surus
ros2 run rk6_mapping parametre_karsilastir --bag ~/kesif_surus --cikti ~/soru2_param
```

### Yardımcı araçlar

```bash
ros2 run rk6_mapping gazebo_goruntu --cikti ~/soru2_gazebo            # Gazebo görüntüsü (launch açıkken)
ros2 run rk6_mapping lazer_dogrula --ros-args -p use_sim_time:=true   # durgun pozda lazer doğruluğu
ros2 run rk6_mapping lazer_dogrula_bag --bag "$KAYIT"                 # kayıttaki tüm taramalar için (KAYIT: yukarıda)
ros2 run rk6_mapping bagdan_harita --bag "$KAYIT" --cikti ~/h010 --ayar resolution=0.10
ros2 run rk6_mapping dunya_uret --png ~/ortam.png                     # SDF'i yeniler + üstten plan
```

Launch argümanları: `gui` (varsayılan `true`), `rviz` (`false`), `kesif` (`false`), `kayit` (boş; dizin verilirse `ros2 bag record /scan /odom /tf /tf_static /clock /cmd_vel`), `x`, `y`, `yaw` (başlangıç pozu, varsayılanı `ortam.yaml`'dan), `harita_parametreleri`, `kesif_parametreleri`, `world`, `robot`.

**Kapanış mesajı.** Launch Ctrl+C ile kapatılırken `parameter_bridge` bazen `exit code -11` (SIGSEGV) ile çıkıyor. Bu, kapanış sırasında oluyor ve zararsız: köprü kapanışa kadar `/scan`, `/odom` ve `/cmd_vel`'i taşıyor. Ctrl+C denemesinde (süreç grubuna SIGINT) diğer süreçler `exit code -2` (SIGINT) ile çıktı, `surus_kaydi` "Recording stopped" yazıp düzgün kapandı ve bag okunabiliyordu (`ros2 bag info`). Bu kapanışta `haritalama` ve `surus_kaydi` düğümlerinde `KeyboardInterrupt` Traceback'i de görülebilir (2026-12-13 denemesinde görüldü; launch 0 koduyla kapandı); `Recording stopped` satırı görünüyorsa kayıt sağlamdır.

**Harita kaydı.** `nav2_map_server` bu makinede kurulu değil (ve sudo yok). Bu yüzden `harita_kaydet` düğümü yazıldı. Düğüm, `map_saver_cli` ile birebir aynı biçimi üretir: `mode: trinary`, `occupied_thresh: 0.65`, `free_thresh: 0.25`, `negate: 0`. Değeri ≥ 65 olan hücre siyah (0), ≤ 25 olan beyaz (254), diğerleri ve −1 gri (205). PGM'nin ilk satırı haritanın en üstüdür; `origin` sol alt köşedir. nav2_map_server kuruluysa aynı iş şu komutla da yapılabilir:

```bash
ros2 run nav2_map_server map_saver_cli -f harita
```

## Sonuçlar

Rapor için hazırlanan ham malzeme [`rapor/sonuclar/`](../../../rapor/sonuclar) altında, `soru2_` önekiyle. **Hangi dosya hangi koşudan:**

| Dosya | İçerik | Koşu |
|---|---|---|
| `soru2_gazebo_ust.png`, `soru2_gazebo_egik.png` | Ortamın Gazebo görüntüsü (üstten ve eğik; `gazebo_goruntu`) | koşudan bağımsız |
| `soru2_ortam.png`, `soru2_gercek_izgara_005.png` | Ortamın üstten planı ve gerçek doluluk ızgarası (0.05 m), yerleşim tanımından | koşudan bağımsız |
| `soru2_harita.pgm`, `soru2_harita.yaml` | Otomatik keşif (bonus) sonunda `harita_kaydet` ile kaydedilen harita (nav2 biçimi) | **k7** (rapor koşusu) |
| `soru2_kesif_ust_uste.png`, `soru2_kesif_metrikler.md/.csv` | Bu haritanın gerçek planla üst üste çizimi, hücre bazında metrikler, bilinmeyen kalan gerçek boş hücre sayıları (engel çevresine göre sayım) | **k7** |
| `soru2_kesif_yol.png` | Harita üstünde keşif yolu | **k7** |
| `soru2_kesif_ozeti.md` | Koşu istatistikleri ve tutarlılık denetimleri | **k7** |
| `soru2_kesif_karsilastirma.md` | Bakış noktasından yeniden denemenin etkisi: k5, v2 video koşusu, k6, k7 | k5, v2, k6, k7 |
| `soru2_param_karsilastirma.png`, `soru2_param_metrikler.md/.csv` | Parametre karşılaştırması (8 ayar) | **k7** bag'i |
| `soru2_param_<AYAR>_ust_uste.png`, `soru2_param_haritalar/` | Her ayarın üst üste çizimi ve haritası | **k7** bag'i |
| `soru2_parametreler.md` | Kullanılan parametreler | **k7** |
| `soru2_lazer_dogrulama.md`, `soru2_lazer_bag_analizi.txt` | Lazer doğruluğu ölçümü (durgun pozlar ve sürüş kayıtları) | durgun pozlar + k3, k5 kayıtları (k7 kaydında denenmedi) |
| `soru2_k5/` | Önceki rapor koşusu k5'in bütün dosyaları, eski adlarıyla (harita, metrikler, özet, parametre karşılaştırması). Buradaki üst üste çizimler eski çizim kodunun çıktısıdır (renk anahtarının sağ kenarı kesik); arşiv olduğu için yeniden üretilmedi | k5 (arşiv) |
| `video/rk6_final_soru2_demo.mp4` | Demo videosu (v6, 117 s); açılış haritası, keşif bölümü, parametre kartı ve sonuç kartı aynı koşudan. Kartlar 3 kelime/s ölçütüne göre kısaltıldı; karttan çıkarılanlar ve sayıların kaynakları [`video/KURGU-NOTU.md`](../../../video/KURGU-NOTU.md) "Soru 2 demo videosu" bölümünde. Önceki sürümler `video/rk6_final_soru2_demo_v1.mp4`, `_v2.mp4`, `_v3.mp4`, `_v4.mp4`, `_v5.mp4` (arşiv) | **k7** |
| `soru2_elle_*` | Komutla sürülen turun haritası, metrikleri, yolu ve 8 ayarlı parametre karşılaştırması (2026-12-23; keşif kapalı, 90.7 m, 291 s simülasyon, 3543 tarama) | **komutla sürülen tur** |
| `soru2_map_yayini.txt` | Aynı turda `/map` yayın ölçümü (`ros2 topic info -v` ve `hz`): 0.92 Hz, duvar saatiyle (pencereler açık, simülasyon gerçek zamandan yavaş) | **komutla sürülen tur** |

**Komutla sürülen tur** (2026-12-23). Turu 23 Aralık 2026'da Mahmut'un isteğiyle yapay zekâ yardımcısı sürdü: komutları panelin elle sürüş arayüzüne betikle gönderdi, robotu elle seçilen ara noktalara yöneltti; keşif algoritması kapalıydı. Dolu precision / recall / IoU 0.9984 / 0.8829 / 0.8816, boş IoU 0.9948, dengeli doğruluk 0.9414, doğruluk 0.9951, kapsama 0.9985; yanlış dolu 4, bina dışında bilinen 0, bilinmeyen kalan gerçek boş hücre 2. En kısa lazer ölçümü 0.216 m (her üçüncü taramada bakıldı). Bir insanın tuşlarla sürdüğü tur değildir.

Aşağıdaki sonuçlar otomatik keşifle (bonus) toplanan sürüşten.

**Otomatik keşif koşusu** (2026-12-13, kayıt `k7`, `gui:=false`, bakış noktasından yeniden deneme açık). Ayrıntılar [`soru2_kesif_ozeti.md`](../../../rapor/sonuclar/soru2_kesif_ozeti.md) dosyasında.

- Keşif 415 s simülasyon süresinde, 99.9 m yol ve 42 sınır hedefiyle kendiliğinden bitti ("ulaşılabilir sınır kalmadı").
- Temizlenmeyen sınırlar için 22 farklı yeniden deneme yapıldı (günlükte 23 seçim; biri aynı bakış noktasının, hedef değişip geri dönünce yeniden seçilmesi). Bu sayıya, başka bir hedefe giderken 1 m yakınından geçilip temizlenmeyen bir kümenin ilk gerçek hedeflenmesi de girer (korunan ziyaret kuralı bunu 1 deneme sayar, günlükte "deneme 2/3" yazar). Yani 22'nin hepsi "ilk bakış noktası başarısız oldu" demek değil; kaçının böyle olduğu ayrıca ayrılmadı. 2 küme 3 denemeden sonra gözlenemez sayıldı: A dolabının üst yanı ve E masasının sol yanı.
- Çarpışma önleme uyarısı tetiklenmedi. İlerleme zaman aşımı bir kez tetiklendi (sim 209 s, hedef (10.05, 5.55) kara listeye alındı; robot geri çekilip yeni sınır seçti). Çarpışma ayrıca ölçülmedi; koşu boyunca en kısa lazer ölçümü 0.227 m oldu (gövde ön ucu 0.16 m).
- Kayıtta 4488 tarama ve 22 433 odometri mesajı var; bag kaydı 462 s sürdü.

**Hücre bazında karşılaştırma** (0.05 m, kaydedilen `.pgm`; parantez içinde önceki rapor koşusu k5):

| Metrik | k7 | (k5) |
|---|---|---|
| Dolu precision / recall / IoU | 0.9988 / 0.8950 / 0.8940 | (0.9996 / 0.8552 / 0.8549) |
| Dolu precision / recall (1 hücre tolerans) | 1.0000 / 0.9482 | (1.0000 / 0.9170) |
| Boş precision / recall / IoU | 0.9964 / 0.9999 / 0.9963 | (0.9952 / 0.9976 / 0.9928) |
| Dengeli doğruluk ((dolu R + boş R) / 2) | 0.9474 | (0.9264) |
| Doğruluk (bilinen hücrelerde) | 0.9966 | (0.9954) |
| Kapsama | 0.9977 | (0.9945) |
| Yanlış dolu hücre / bina dışında bilinen hücre | 3 / 0 | (1 / 0) |
| Kaçırılan görülebilir dolu hücre: haritada boş / bilinmeyen | 177 / 119 | (237 / 171) |
| Haritada bilinmeyen kalan gerçek boş hücre (engel çevresine göre sayım; k5'te çoğu engel arkası gölge, k7'deki 3 hücre gözlenmiş ama ara değerli) | 3 | (117) |
| Keşif süresi / yol / ulaşılan hedef | 415 s / 99.9 m / 42 | (337 s / 80.3 m / 46) |

![Üst üste çizim](../../../rapor/sonuclar/soru2_kesif_ust_uste.png)

Renk anahtarı (görselin sağında, 9 satır): siyah doğru dolu (harita dolu, gerçek dolu); kırmızı yanlış dolu (harita dolu, gerçek boş); turuncu görülebilir ama haritada dolu değil; gri engel içi (görülemez); beyaz doğru boş; mor yanlış boş (harita boş, gerçek dolu); yeşil bina dışında boş işaretli (hata); açık mavi haritada bilinmeyen (gerçek boş); krem bina dışı (değerlendirme dışı). `soru2_param_*_ust_uste.png` görsellerini aynı kod üretir; anahtar aynıdır.

**Bakış noktasından yeniden denemenin etkisi** ([`soru2_kesif_karsilastirma.md`](../../../rapor/sonuclar/soru2_kesif_karsilastirma.md)). k5'te temizlenmeyen sınır ilk ziyaretten sonra atlanıyordu. Haritada 117 gerçek boş hücre bilinmeyen kaldı: A dolabının arkasında 72, A silindirinin yanında 14, B tezgâhının arkasında 15, D kutusunun yanında 8. Demo videosunun önceki koşusunda (aynı kod) D silindirinin arkasında da gri bir kuyruk vardı. k7'de toplam 3 hücre kaldı; A dolabı, B tezgâhı ve D silindiri çevresinde 0. Dolu IoU 0.855'ten 0.894'e, kapsama 0.9945'ten 0.9977'ye çıktı. Bedeli: keşif süresi %23 (337 → 415 s), yol %24 (80.3 → 99.9 m) uzadı. Aynı kodla yapılan iki koşu da farklı çıkabildiği için (k5 337 s, v2 video koşusu 352 s), süre farkının tamamı kurala bağlanamaz. Bilinmeyen kalan gerçek boş hücre farkı (117 → 3) bu dalgalanmadan çok büyük. k5'teki 117 hücrenin 102'si hiç gözlenmemişti (gölge); k7'de kalan 3 hücre gölge değil: gözlenmiş, ama `/map` değeri ara değerde (44, 57, 59) kaldığı için kayıtta bilinmeyen.

Gerçek ızgara her çözünürlük için yerleşimden yeniden üretilir. Ölçütlerin tanımı (`rk6_mapping/metrics.py`):

- **Dolu:** hücre karesi bir engelle kesişiyor (kaplama oranı > 0).
- **Boş:** robotun başlangıcından ulaşılabilen ve engelle kesişmeyen hücre.
- **Görülebilir yüzey:** boş bir hücreye komşu dolu hücre. Duvar ve engel içleri hiçbir sensörle görülemediği için dolu-recall'un paydasına girmez.
- **Doğruluk:** haritada bilinen hücrelerde doğru sınıflanan oranı. Bina dışında bilinen her hücre hata sayılır (lazer duvarın arkasını göremez; oraya taşan ışın gerçek bir hatadır).
- **Dengeli doğruluk:** dolu ve boş recall'un ortalaması.
- **Bilinmeyen kalan gerçek boş hücre:** gerçekte boş olup haritada bilinmeyen kalan hücre (`evaluate.golge_sayilari`; engel bazında, engelin sınır kutusu 1 m genişletilerek sayılır). `harita_degerlendir` bunu `_metrikler.md` dosyasının sonuna "Haritada bilinmeyen kalan gercek bos hucreler (engel cevresine gore sayim)" başlığıyla yazar.

Bilinen hücrelerin yaklaşık %95'i boş olduğu için doğruluk sınıf dengesizliğinden etkilenir ve kaliteyi iyi ayırt etmez. Asıl ölçütler dolu P/R/IoU, boş IoU ve dengeli doğruluktur.

**Kaçırılan dolu hücreler.** 0.05 m'lik ızgarada duvar yüzleri hücrelerin tam ortasından geçiyor (ör. y = 4.075'teki yüz [4.05, 4.10] hücresini yarıya böler). Gerçek ızgara bu yarı dolu hücreleri dolu sayıyor. Görülebilir 2818 dolu hücrenin 2562'si yarı dolu. Bu hücrelerde dolu-recall 0.917; kaplaması 0.5'ten az olanlarda (104 hücre) 0.587, fazla olanlarda (152 hücre) 0.730. Yani yarı dolu hücreler kaçırmanın nedeni değil. Kaçırılan 296 hücrenin 177'si haritada boş, 119'u haritada bilinmeyen. Bu 119 hücrenin hepsi gözlenmiş: her biri hem dolu hem boş gözlem almış, `/map` değeri 29–63 arasında kalmış ve trinary kayıtta (dolu ≥ 65, boş ≤ 25) gri (205) olmuş; hiç gözlenmemiş hücre yok (k7 bag'inden çevrimdışı hesaplandı, 2026-12-13). Boş işaretlenenlerin muhtemel nedeni, duvarı sıyırarak geçen ışınların hücrenin boş yarısından geçip onu boşaltması (yorum, ayrıca ölçülmedi). 1 hücre toleransla dolu-recall 0.95'e, dolu-precision 1.00'e çıkar.

**Tutarlılık denetimleri (k7):**

- Keşif bittikten yaklaşık 8 s sonra `harita_kaydet` ile kaydedilen harita (`soru2_harita.pgm`), keşif düğümünün bitişte kendi kaydettiği haritayla ve bag'den çevrimdışı üretilen R005 haritasıyla hücre hücre aynı (76 800 hücrenin 0'ı farklı).
- `ros2 bag play` ile canlı `haritalama` düğümüne yeniden oynatma k7'de denenmedi; k5'te çevrimdışı işlemeyle aynı haritayı vermişti (76 800 hücrenin 0'ı farklı).
- k7 kaydında launch kapanırken `ros2 bag record` 10 s içinde kapanmadı ve SIGKILL aldı; `metadata.yaml` yazılmadı. Kayıt `ros2 bag reindex` ile kurtarıldı. Eksik olmadığını yukarıdaki çevrimdışı harita eşliği gösteriyor.

## Parametrelerin harita kalitesine etkisi

Aynı sürüş kaydı (`rosbag2`, k7, 4488 taramanın 4486'sı işlendi) aynı çekirdekle 8 farklı ayarla yeniden haritalandı. Önceki rapor koşusu k5'in tablosu `rapor/sonuclar/soru2_k5/soru2_param_metrikler.md` dosyasında; eğilimler aynı.

```bash
ros2 run rk6_mapping parametre_karsilastir --bag ~/rt_q2_bags/k7 --cikti "$DEPO/rapor/sonuclar/soru2_param"   # rapordaki soru2_param_* dosyalarının üzerine yazar; k7 bag'i yalnız bu makinede
```

| Ayar | Değişen | Dolu P / R / IoU | Dolu R (±1) | Boş IoU | Dengeli doğr. | Doğruluk | Kapsama | Bilinen hücre | İşlem |
|---|---|---|---|---|---|---|---|---|---|
| R005 | 0.05 m (varsayılan) | 0.9988 / 0.8950 / 0.8940 | 0.9482 | 0.9963 | 0.9474 | 0.9966 | 0.9977 | 52 232 | 19.9 s |
| R010 | 0.10 m | 0.9975 / 0.8537 / 0.8519 | 0.9529 | 0.9869 | 0.9267 | 0.9881 | 0.9942 | 13 642 | 8.5 s |
| R020 | 0.20 m | 0.9980 / 0.7346 / 0.7335 | 0.9164 | 0.9503 | 0.8669 | 0.9579 | 0.9847 | 3 417 | 5.2 s |
| BOS_GUCLU | `l_free = −1.0` | 0.9995 / 0.7239 / 0.7237 | 0.7853 | 0.9892 | 0.8619 | 0.9896 | 0.9954 | 52 114 | 14.2 s |
| BOS_ZAYIF | `l_free = −0.1` | 0.9931 / 0.9705 / 0.9640 | 0.9901 | 0.9983 | 0.9850 | 0.9985 | 0.9994 | 52 325 | 14.2 s |
| FILTRE_YOK | maske ve sıyırma filtresi kapalı | 0.9044 / 0.8240 / 0.7341 | 0.9017 | 0.8548 | 0.9114 | 0.8577 | 0.9957 | 60 499 | 13.8 s |
| MENZIL4 | `max_range = 4 m` | 0.9992 / 0.9084 / 0.9078 | 0.9578 | 0.9968 | 0.9542 | 0.9970 | 0.9980 | 52 247 | 9.8 s |
| ISIN4 | `beam_step = 4` (360 ışın) | 1.0000 / 0.8811 / 0.8811 | 0.9606 | 0.9961 | 0.9406 | 0.9963 | 0.9973 | 52 213 | 8.9 s |

İşlem süreleri tek seferlik ölçümlerdir (`soru2_param_metrikler.md` ile aynı); makinenin o andaki yüküne göre değişir. Harita ve metrikler ise deterministiktir: aynı bag yeniden işlendiğinde aynı çıktı.

![Parametre karşılaştırması](../../../rapor/sonuclar/soru2_param_karsilastirma.png)

Gözlemler:

- **Çözünürlük.** 0.05 → 0.20 m'de dolu-IoU 0.894'ten 0.734'e, boş IoU 0.996'dan 0.950'ye düştü. Hücre sayısı 16 kat azaldı, işlem süresi yaklaşık 4 kat kısaldı. 0.20 m'de 0.15 m'lik duvarlar 1–2 hücreye yayılıyor. Kapı kenarları ve küçük engeller (r = 0.2 m silindir) birkaç hücreye indirgeniyor; kısmen dolu hücrelerin oranı artıyor. Gerçek boş alan da çözünürlükle değişiyor (123.8 / 122.7 / 111.0 m²), çünkü bir engelle kısmen kesişen hücre dolu sayılıyor. Çözünürlük ayarları arasında 1 hücre toleranslı en iyi dolu-recall 0.10 m'de (0.953).
- **`l_free`.** Güçlü boş güncellemesinde (−1.0) duvar hücreleri sıyırarak geçen ışınlarla çabuk silindi; dolu-recall 0.72'ye düştü. Zayıf boş güncellemesi (−0.1) bir hücrenin boş sayılması için çok gözlem ister. Bu kayıtta en iyi dolu-recall (0.971) ve dengeli doğruluğu (0.985) verdi, ama bedeli var: yanlış dolu hücre 3'ten 19'a çıktı (dolu precision 0.9988 → 0.9931), çünkü tek tük hatalı engel dönüşleri daha zor siliniyor. Ayrıca bir hücrenin trinary eşiğinde boş görünmesi için (`L ≤ −1.07`) en az 11 boş gözlem gerekir; kısa ya da hızlı bir sürüşte (ör. elle sürüşte bir odaya kısa bakış) harita daha geç dolar.
- **Varsayılan `l_free` neden değiştirilmedi.** −0.4 (p = 0.40), log-odds haritalamada yaygın kullanılan bir değer ve ölçümlerden önce seçildi. BOS_ZAYIF keşif kayıtlarında (k5 ve k7) gerçek ızgarayla karşılaştırılarak daha iyi çıktı; varsayılanı buna göre değiştirmek, parametreyi değerlendirme verisine uydurmak olurdu. Ayrıca canlı keşif koşusu ve kaydedilen harita (`soru2_harita.pgm`) varsayılanla üretildi; değiştirmek bütün ölçümlerin yeniden yapılmasını gerektirirdi. Elle sürüş kaydında aynı karşılaştırma tekrarlanıp sonuç tutarlıysa varsayılan değiştirilebilir.
- **Maske ve sıyırma filtresi.** İkisi kapatıldığında `gpu_lidar` hataları haritaya geçiyor: 4896 hücre bina dışında bilinir hâle geliyor, engel üzerinde 3701 boş hücre oluşuyor; doğruluk 0.858'e, boş IoU 0.855'e, dolu precision 0.904'e düşüyor. En etkili ayar bu çıktı.
- **Menzil ve ışın sayısı.** `max_range = 4 m` uzak ve sıyırarak gelen ölçümleri dışarıda bıraktığı için biraz daha iyi sonuç verdi (dolu-IoU 0.908). Robot her yeri yakından gördüğünden kapsama düşmedi. 360 ışın (`beam_step = 4`) bu sürüşte 1440 ışına yakın bir harita verdi (dolu-IoU 0.881 / 0.894), işlem ise yaklaşık iki kat hızlı.

## Bilinen sınırlar

- Haritalama, gerçek poz bilindiği varsayımına dayanır (bu soru buna izin veriyor). Poz hatası olan gerçek bir robotta harita kayar; tarama eşleştirme yoktur.
- `gpu_lidar` hataları maskelenip filtrelense de bir kısmı kalıyor: k5 kaydında 0.5 m'den büyük hatalı 5 709 ölçüm (%0.115) haritalamaya girdi (k7 kaydında bu ölçüm denenmedi). k7 haritasında 3 yanlış dolu ve engel üzerinde 177 boş hücre var; bu hataların haritaya ne kadar geçtiği ayrıca ölçülmedi.
- Keşif açgözlüdür: en yakın sınıra gider ve küçük sınır parçalarını da dolaşır. Ziyaret kuralından önceki bir denemede (k4) iki küçük sınır arasında gidip geldi. O kural engel arkasında gölgeler bırakıyordu (k5'te 117 bilinmeyen gerçek boş hücre). Bakış noktasından yeniden deneme bunları 3 hücreye indirdi (kalan 3 hücre gölge değil: gözlenmiş, ara değerli), ama keşfi %23 uzattı. Görüş hattı 0.10 m'lik kaba ızgarada hesaplanır ve sıyırma filtresini bilmez. Bu yüzden görüş hattı olduğu hâlde temizlenmeyen kümeler (ör. ışına hep sıyırma açısıyla görünen engel yüzleri) 3 denemeye kadar boşuna ziyaret edilebiliyor. k7'deki 22 yeniden denemeden kaçının boşa gittiği ayrıca ölçülmedi. Yeniden denemede küme boyu ya da yol uzunluğu için bir alt/üst sınır yok. Somut örnek: k7'nin son 64 s'si ve 16.3 m'si (keşif başlangıcından 350.5 → 414.9 s, simülasyon saatinde 362.9 → 427.3 s; toplam 415 s / 99.9 m'nin yaklaşık %16'sı) iki yeniden denemeye gitti: robotun yanındaki 4 hücrelik bir kümeye (merkez (12.40, 3.15)) kısa bir sapma ve evin öbür ucunda, C odasındaki rafın yanındaki 4 hücrelik bir kümenin (merkez (3.15, 8.60)) 3. denemesi (planlanan yol 13.8 m). Bag'den o ana kadar çevrimdışı üretilen haritayla karşılaştırınca bu aralıkta dolu IoU 0.880 → 0.894, bilinmeyen kalan gerçek boş hücre 5 → 3 (D silindiri 1 → 0, koridor kolonu 1 → 0) oldu; ama kazancın ne kadarının kümenin kendisinden, ne kadarının evi boydan boya geçen yoldaki ek taramalardan geldiği ayrılmadı. Yeniden denemeyi büyük kümelerle ya da kısa yollarla sınırlamak denenmedi.
- Çarpışma önleme dalı son koşularda tetiklenmedi; çalıştığı bir koşuyla kanıtlanmadı. İlerleme zaman aşımı (kara liste + geri çekilme) k7'de bir kez tetiklendi ve keşif devam etti.
- **Denenmeyenler:** RViz (`rviz:=true`) ve Gazebo (`gui:=true`) açık olarak çalıştırıldı, ama pencerelerin görünümü gözle doğrulanmadı. Bir insanın tuşlarla sürdüğü tam bir tur yapılmadı. Keşif koşuları ayrı bir çalışma alanında (`~/rt_q2_ws`) yapıldı; `~/rt_final_ws`'de derleme, birim testleri ve kısa bir haritalama denemesi 2026-12-13'te geçti. Aynı gün son denetimde `~/rt_final_ws` içinden `ros2 launch rk6_mapping haritalama.launch.py kesif:=true gui:=false` ile tam bir keşif koşusu da kendiliğinden bitti (403 s, 94.7 m, 44 hedef; dolu IoU 0.883, kapsama 0.998); bu koşunun dosyaları depoya eklenmedi, rapor sayıları k7'dir. `nav2_map_server map_saver_cli` kurulu olmadığı için biçim eşdeğerliği yalnız biçim tanımına göre sağlandı.
- `mod: rota` kısa bir denemeyle doğrulandı: koridor → A odası → C odası rotasındaki 3 nokta 42 s'de (simülasyon), 10.7 m yolla tamamlandı.
