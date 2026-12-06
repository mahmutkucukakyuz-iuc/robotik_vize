# rk6_thermal: parmak ucu ısı sensörü ve sıcaklığa göre tepki (final projesi)

Gripper'ın iki parmağının ucunda temaslı sıcaklık sensörü var. Robot insan eli gibi davranıyor: nesneye yaklaşır, dokunur, sıcaklığı hisseder ve sıcaklığın 5 kademeden hangisine düştüğüne göre tepki verir. Uzaktayken yalnız oda sıcaklığını hisseder, nesnenin hemen yanında hafifçe ısınır ya da soğur, dokununca nesnenin sıcaklığını öğrenir.

> **Eşikler ve tepkiler geçici varsayımdır.** Dersin gerçek değerleri henüz paylaşılmadı. Eşik değerleri, bölge konumları ve mevcut iki tepki türü (`al`, `reddet`) arasındaki seçim [`config/sicaklik_kademeleri.yaml`](config/sicaklik_kademeleri.yaml) dosyasından değişir. Yeni bir tepki türü gerekirse kod da değişir.

## Paketler

| Paket | Görevi |
|---|---|
| [`rk6_fingertip_thermometer`](../rk6_fingertip_thermometer) | **Yeni Gazebo sensör tipi** `fingertip_thermometer` (C++, custom sensor + sistem eklentisi): ısıl model + NTC gerilim bölücü + ADC. Kamera değildir. |
| `rk6_description` | `thermal:=true` ile iki parmak ucuna sensörü ekler ([`urdf/rk6_thermal.xacro`](../rk6_description/urdf/rk6_thermal.xacro)). Varsayılan kapalı; vize modeli değişmez. |
| `rk6_thermal` (bu paket) | Sıcak/soğuk küplü dünya, gz→ROS köprüsü, `thermal_monitor`, `thermal_pick`, kademe ayarları, video araçları |
| [`rk6_ir_thermometer`](../rk6_ir_thermometer) | Önceki sürümün temassız IR termometresi. Gripper'dan çıkarıldı, kullanılmıyor; depoda duruyor. |

## Sensör: `fingertip_thermometer`

- **Gerçek karşılığı:** parmak pedine gömülü küçük bir termistör, insan parmak ucu gibi.
- **Konum:** her iki parmağın ped iç yüzeyinde, uca yakın (kavramada 3 cm küpün ortasına gelir). Küçük altın renkli kare görsel işarettir.
- **Model:** sensör bir ısıl kütle. Sıcaklığı ortamla ve sıcaklığı verilmiş nesnelerle ısı alışverişine göre değişir:

  `dT/dt = G_ortam (T_ortam − T) + Σ G(d) (T_nesne − T)`

  `d` sensör noktasının nesne yüzeyine en kısa uzaklığı:

  | Uzaklık | G(d) | Anlamı |
  |---|---|---|
  | d ≤ 1,5 mm | temas iletimi (τ_temas = 0,15 s) | dokunuyor: okuma ~0,5 s'de nesne sıcaklığına yaklaşır |
  | 1,5 < d < 20 mm | zayıf, uzaklıkla azalan (yakın alan) | elini bardağa yaklaştırmak gibi: hafif ısınır/soğur |
  | d ≥ 20 mm | 0 | yalnız oda sıcaklığı |

  Dokunmadığında ortama dönüş zaman sabiti τ_ortam = 4 s. Parmak bir nesneden ayrıldıktan sonra birkaç saniye sıcak ya da soğuk kalıyor, insan elinde olduğu gibi. Temasta okuma, gerçek bir termistör gibi nesneden biraz ortama doğru kalır (yaklaşık %4: 85 → 82,5 °C).

- **Nesne sıcaklığı:** dünya dosyasında `<visual>` içindeki `gz-sim-thermal-system` eklentisiyle verilir (Kelvin). Kutu, küre ve silindir desteklenir.
- **Elektrik zinciri (5 V):** sensör sıcaklık değil, gerçek donanım gibi ham ADC sayısı verir. Sıcaklığa çeviri ROS'ta yapılır (aşağıda).
- **Çıkışlar** (her parmak için, `side` = `left` / `right`):
  - `/gripper_tip/<side>/adc`: ham ADC sayısı (0–1023)
  - `/gripper_tip/<side>/temperature` [°C]: `ntc_converter` çıktısı
  - `.../contact` (1 = temas var), `.../distance` (en yakın sıcaklığı verilmiş nesneye uzaklık, m)
  - `.../ideal_temperature`: sensör elemanının gerçek sıcaklığı, yalnız simülasyon tanılaması (gerçek donanımda yok)

### Sıcaklık verisi nasıl çözümleniyor (5 V)

```
5 V ── R_sabit 10 kΩ ──┬── ADC girişi (10 bit, Vref 5 V → 0..1023)
                       NTC 10 kΩ @ 25 °C, B = 3950
                       │
                      GND
```

1. **Donanım (simülasyon eklentisi):** elemanın sıcaklığından NTC direnci hesaplanıyor: `R = R0 (1 + hata) · exp(B (1/T − 1/T0))`. Sonra bölücü gerilimi `V = 5 · R / (10 k + R)` ve ADC sayısı `round(V / 5 · 1023)` geliyor. Üstüne 0,5 LSB ADC gürültüsü ekleniyor. Her NTC'nin %1 tolerans içinde sabit bir hatası var (varsayım: sol +%0,4, sağ −%0,6).
2. **Yazılım (`ntc_converter`):** yalnız katalog (nominal) değerlerini biliyor. `R = 10 k · ADC / (1023 − ADC)`, ardından Beta denklemi `1/T = 1/T0 + ln(R/R0)/B`. ADC 0 ya da 1023 ise sensör kopuk ya da kısa devre sayılıyor, değer yayınlanmıyor.
3. **Ayarlar:** [`config/ntc_5v.yaml`](config/ntc_5v.yaml) dosyasında. Kart değişirse (örneğin 3,3 V / 12 bit) bu dosya ve xacro'daki `<electrical>` bloğu değişir. Dönüşüm denklemleri [`rk6_thermal/ntc.py`](rk6_thermal/ntc.py) dosyasında, birim testleri `test/test_ntc.py` içinde.

| Sıcaklık | ADC | Bir ADC adımı |
|---|---|---|
| −18 °C | 924 | 0,18 °C |
| 6 °C | 728 | 0,09 °C |
| 24 °C | 523 | 0,09 °C |
| 31 °C | 445 | 0,09 °C |
| 42 °C | 336 | 0,11 °C |
| 85 °C | 100 | 0,36 °C |

**Simülasyonda ölçülen (2026-12-06):** temastaki örneklerde çevrilen sıcaklık elemanın gerçek sıcaklığından sol parmakta ortalama −0,07 °C, sağ parmakta +0,20 °C sapıyor; bu, varsayılan tolerans hatalarının etkisi. Kararı veren iki parmak ortalaması, ölçüm turunda altı küpün altısını yine doğru kademeye koydu. Örnek: 82,56 °C → sol ADC 108 → 82,34 °C, sağ ADC 106 → 83,00 °C. Temas anındaki hızlı değişimde birkaç °C'lik anlık farklar görüldü. Bunun nedeni büyük olasılıkla ölçüm betiğinin iki konuyu eş zamanlı eşleştirememesi; doğrulanmadı.
- `ntc_converter` ADC sayısını sıcaklığa çevirir. `thermal_monitor` iki parmağın ortalamasını `/gripper_temperature` (sensor_msgs/Temperature) olarak, ikisi birden temas ediyorsa `/gripper_contact = true` olarak yayınlar. Canlı kademe `/gripper_temperature/level` konusunda.

### Mesafe testi (SDF dünyası, sabit sensörler, ortam 20 °C)

| Mesafe | 85 °C kutu: 2 s sonra / dengede | −18 °C kutu: 2 s sonra / dengede |
|---|---|---|
| temas | 78,9 / 81,1 | −14,5 / −15,7 |
| 2 mm | 35,7 / 59,4 | 10,7 / −3,0 |
| 8,5 mm (açık parmak) | 27,1 / 45,0 | 15,9 / 5,4 |
| 20 mm ve üstü | 20,00 / 20,00 | 20,00 / 20,00 |

Bu test önceki zaman sabitleriyle (τ_temas 0,6 s, τ_ortam 10 s) yapıldı. Denge değerleri τ'ların oranına bağlı olduğu için temas satırı şimdiki ayarda biraz farklı (85 °C için 81,1 yerine ~82,5). Ölçümler modelin hesapladığı denge değerleriyle birebir uyuştu.

## Akış: dokun, hisset, tepki ver

1. Gripper açık, nesnenin üstüne gidilir. Sensör uzakta, yalnız oda sıcaklığını okur.
2. Parmaklar açık halde nesnenin iki yanına inilir (ped ile küp arası 8,5 mm) ve 2 s beklenir. Yakın alan okuması kaydedilir, ama karar için kullanılmaz.
3. **Dokun:** gripper kapanır. İki parmak da temas edince okumanın oturması beklenir: değişim hızı 0,15 °C/s'nin altına inmeli, en az 1 s, en fazla 8 s. Süreler simülasyon zamanıyla ölçülür.
4. Oturan okumayla kademe belirlenir.

| Kademe | Aralık [°C] | Tepki (varsayım) |
|---|---|---|
| Çok soğuk | T < 0 | reddet: hemen bırak, eli çek, uyar |
| Soğuk | 0 ≤ T < 15 | al, soğuk bölgesine bırak |
| Ilık | 15 ≤ T < 30 | al, normal bölgeye bırak |
| Sıcak | 30 ≤ T < 50 | al, en çok 1,6 kat hızlı taşı (eklem hız sınırı 1,3 rad/s ile kırpılır), sıcak bölgesine bırak |
| Çok sıcak | T ≥ 50 | reddet |

## Çalıştırma

```bash
source /opt/ros/lyrical/setup.bash && cd ~/rt_final_ws && colcon build --symlink-install && source install/setup.bash
ros2 launch rk6_thermal thermal_demo.launch.py                    # tek komut: simülasyon + dokun, hisset, tepki ver
ros2 launch rk6_thermal thermal_demo.launch.py survey_only:=true  # dokunup ölçer, bırakır; hiçbir şeyi taşımaz
```

Parça parça çalıştırmak için:

```bash
ros2 launch rk6_thermal thermal_world.launch.py                   # Terminal 1
ros2 topic echo /gripper_temperature                              # Terminal 2: canlı sıcaklık (iki parmak ortalaması)
ros2 topic echo /gripper_tip/state                                # her parmak: sıcaklık, temas, uzaklık
ros2 run rk6_thermal thermal_pick --ros-args -p use_sim_time:=true \
  --params-file $(ros2 pkg prefix rk6_thermal)/share/rk6_thermal/config/sicaklik_kademeleri.yaml
```

Argümanlar: `gui:=false` Gazebo penceresini açmaz (yalnız sunucu), `show_camera:=false` kamera penceresini kapatır, `rviz:=true`, `start_delay:=10.0`. Sonuç tablosu `~/rk6_results/thermal_<tarih>.csv/.md` dosyasına yazılır.

## Dünya

[`worlds/rk6_thermal_world.sdf`](worlds/rk6_thermal_world.sdf): ortam 20 °C. Altı küp 3 cm boyunda, robota 0,30 m uzaklıkta bir yay üzerinde dizili. Üç bırakma bölgesi var.

| Küp | buz | icecek | oda | sinir | kahve | ocak |
|---|---|---|---|---|---|---|
| Sıcaklık [°C] | −18 | 6 | 24 | 31 (30 sınırının hemen üstü) | 42 | 85 |

## Sonuçlar (2026-12-05, Gazebo Jetty, WSL2)

Tablolar: [`rapor/sonuclar/parmak_*`](../../../rapor/sonuclar).

**Dokunarak ölçüm** ([parmak_olcum](../../../rapor/sonuclar/parmak_olcum_20261205.md)): altı küpün altısı doğru kademede. Okuma ~1,0 s'de oturdu.

| Küp | Gerçek | Uzakta | Yanında, dokunmadan | Dokununca |
|---|---|---|---|---|
| buz | −18 | 20,00 | 10,68 | −16,56 |
| icecek | 6 | 15,80 | 15,55 | 6,52 |
| oda | 24 | 18,45 | 20,61 | 23,88 |
| sinir | 31 | 20,44 | 22,79 | 30,58 |
| kahve | 42 | 21,15 | 25,65 | 41,15 |
| ocak | 85 | 22,39 | 36,69 | 82,54 |

- **"Uzakta" sütunu kalan ısıyı gösteriyor.** Bir önceki küpten kalan ısı ya da soğukluk bu: buzdan hemen sonra parmak 15,8 °C okuyor. Sensör o anda hiçbir nesnenin 20 mm yakınında değil; okuma ortama dönüyor (τ 4 s). Uzaktan "bilme" değil.
- **Montaj doğrulaması:** parmaklar küpün iki yanındayken iki sensörün de uzaklığı 8,5 mm (açıklık 23,5 − küp yarısı 15 mm), dokununca 0,0 mm.
- **Taşınma testi** ([parmak_tasinma_testi](../../../rapor/sonuclar/parmak_tasinma_testi_20261205.md)): 31 °C'lik küp, 85 °C'lik küpten hemen sonra 30,60, −18 °C'lik küpten hemen sonra 30,58 okundu. İkisinde de sıcak kademe; parmağın önceki sıcaklığı kararı değiştirmiyor.
- **Tepkili tur** ([parmak_tepki](../../../rapor/sonuclar/parmak_tepki_20261205.md)): buz ve ocak dokunulup hemen bırakıldı. Diğer dört küp kendi bölgesine taşındı. Gazebo'dan okunan son konumlar:

| Küp | Hedef | Gazebo'daki son konum [m] |
|---|---|---|
| buz (reddedildi) | yerinde (−0.052, −0.295) | (−0.0521, −0.2954) |
| icecek → soğuk | (0.22, −0.09) | (0.2189, −0.0900) |
| oda → normal | (0.23, 0.00) | (0.2300, −0.0011) |
| sinir → sıcak | (0.20, 0.10) | (0.2000, 0.0989) |
| kahve → sıcak | (0.17, 0.17) | (0.1700, 0.1689) |
| ocak (reddedildi) | yerinde (−0.052, 0.295) | (−0.0521, 0.2954) |

Önceki IR sürümünün tabloları `rapor/sonuclar/ir_*` dosyalarında.

## Demo videosu

[`video/rk6_final_demo.mp4`](../../../video/rk6_final_demo.mp4): okuma zinciri sürümü, 89,0 s. Akış:
1. Açılış: "Sağ parmak 107 okudu. Bu, 83 °C demek."
2. Devre şemalı açıklama bölümü: ısı → direnç → gerilim → ADC → direnç → Beta denklemi → °C → kademe; sayılar kaydın kendisinden.
3. Tam tur 2× hızda; panelde canlı "ADC → °C" satırı.
4. Sonuç kartı.

Kurgu ve üretim adımları [`video/KURGU-NOTU.md`](../../../video/KURGU-NOTU.md) dosyasında. Önceki sürümler `video/rk6_final_demo_parmak_v1.mp4` ve `video/rk6_final_demo_ir_eski.mp4` olarak duruyor.

```bash
ros2 launch rk6_thermal thermal_record.launch.py   # ham kayıt: video dünyası (genel bakış kameralı, 0,4× hız) + thermal_pick + demo_recorder
ros2 run rk6_thermal compose_video                 # ~/rk6_video/frames, sonra ffmpeg ile mp4
```

## Bilinen notlar

- Model tek düğümlü: nesnelerin sıcaklığı zamanla değişmiyor, dokunulan nesne parmağı soğutmuyor/ısıtmıyor (nesne sabit sıcaklıkta). Sıcaklığı verilmemiş yüzeyler (robot) ısı alışverişine katılmıyor.
- Çok sıcak ya da çok soğuk nesneye karar için ~1 s dokunuluyor. Dokunmadan, yakın alan okumasıyla önceden eleme yapılmıyor; istenirse eklenebilir, ama ikinci bir eşik takımı gerektirir.
- Bu makinede `gz sim --headless-rendering` her kamerada Ogre'de çöküyor. Normal kip ve `gui:=false` (yalnız sunucu) sorunsuz.
- Tam kurulumu Ctrl+C ile kapatırken gz `139`, köprüler `-11` yazıyor; görev bitip sonuçlar yazıldıktan sonra oluyor. Yalnız SDF dünyasında eklenti varken ve yokken gz temiz kapandı (çıkış 0). Bu yüzden çökmenin sensör eklentisinden değil, ROS tarafından (gz_ros2_control / köprü) gelmesi olası; kesinleşmedi.
