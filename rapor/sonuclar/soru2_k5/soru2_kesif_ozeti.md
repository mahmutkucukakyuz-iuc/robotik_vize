# Soru 2: otomatik keşif koşusu ve tutarlılık denetimleri (2026-12-13, kayıt `k5`)

Tüm sayılar gerçek koşudan alındı. Ortam: WSL Ubuntu 26.04, ROS 2 Lyrical, Gazebo Jetty 10.5, `gui:=false`. Koşu son kodla yapıldı (1440 ışın, ek-yeri maskesi, sıyırma filtresi, ziyaret kuralı).

## Koşu

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false
ros2 bag record -o ~/rt_q2_bags/k5 --topics /scan /odom /tf /tf_static /clock /cmd_vel
ros2 run rk6_mapping kesif --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/kesif.yaml \
    -p use_sim_time:=true -p maks_sure:=1200.0 -p harita_dosyasi:=$HOME/rt_q2_logs/k5/kesif_sonu_harita
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/rt_q2_logs/k5/harita   # -> soru2_harita.pgm/.yaml
```

| Ölçü | Değer |
|---|---|
| Keşif sonucu | `KESIF TAMAMLANDI (ulasilabilir sinir kalmadi)` |
| Keşif süresi (simülasyon) | 337 s |
| Kat edilen yol | 80.3 m (keşif düğümü), bag'deki `/odom`'dan 80.32 m |
| Ulaşılan sınır hedefi | 46 |
| Çarpışma önleme / ilerleme zaman aşımı uyarısı | tetiklenmedi (0 uyarı). Çarpışma ayrıca ölçülmedi; en kısa lazer ölçümü aşağıda |
| Koşu boyunca en kısa lazer ölçümü (lazer merkezinden) | 0.226 m (gövde ön ucu 0.16 m) |
| Bag süresi, mesaj sayısı | 367.1 s; `/scan` 3490, `/odom` 17 454, `/tf` 17 454, `/clock` 349 077 |
| Haritalamada işlenen tarama (bag'den) | 3490 / 3490, atlanan 0 |
| Maske ve filtreyle atılan ışın (bag play denemesi) | 62 932 / 5 015 520 (%1.25) |

Not: Haritalama düğümü bag kaydından yaklaşık 15 s önce başlar; bu sürede robot başlangıç noktasında durur.

## Hücre bazında karşılaştırma (0.05 m, kaydedilen .pgm)

Ayrıntılar `soru2_kesif_metrikler.md` dosyasında. Üst üste çizim `soru2_kesif_ust_uste.png`, robot yolu `soru2_kesif_yol.png`.

| Metrik | Değer |
|---|---|
| Doğruluk (bilinen hücrelerde; bina dışında bilinen hücre hata sayılır) | 0.9954 |
| Dengeli doğruluk ((dolu recall + boş recall) / 2) | 0.9264 |
| Dolu IoU | 0.8549 |
| Dolu precision / recall (görülebilir yüzey) | 0.9996 / 0.8552 |
| Dolu precision / recall (1 hücre tolerans) | 1.0000 / 0.9170 |
| Boş precision / recall / IoU | 0.9952 / 0.9976 / 0.9928 |
| Kapsama | 0.9945 |
| Haritada / gerçekte boş alan | 124.14 m² / 123.84 m² |
| Yanlış dolu hücre | 1 |
| Engel üzerinde boş işaretli hücre | 238 |
| Bina dışında bilinen hücre | 0 |
| Kaçırılan görülebilir dolu hücre: haritada boş / bilinmeyen | 237 / 171 (toplam 408 / 2818) |
| Dolu recall, hücrenin engelle kaplanan alanına göre: < 0.5 / = 0.5 / > 0.5 | 0.577 (104 hücre) / 0.874 (2562) / 0.724 (152) |

Doğruluk sınıf dengesizliğinden etkilenir (bilinen hücrelerin yaklaşık %95'i boş); harita kalitesi için asıl ölçütler dolu P/R/IoU ve boş IoU'dur. Gerçek ızgara, engelle kesişen her hücreyi dolu sayar. 0.05 m'lik ızgarada duvar yüzleri hücrelerin tam ortasından geçtiği için görülebilir dolu hücrelerin 2562 / 2818'i yarı dolu. Bu yarı dolu hücrelerde dolu-recall (0.874) genel değerden (0.855) düşük değil; kaçırılan 408 hücrenin 322'si yarı dolu hücre, çünkü görülebilir hücrelerin %91'i zaten böyle. Kaçırılanların 237'si haritada boş, 171'i hiç gözlenmemiş. Muhtemel nedenler (ölçülmedi, yorum): boş işaretlenenlerde duvarı sıyırarak geçen ışınların hücrenin boş yarısından geçip onu boşaltması; gözlenmeyenlerde üst üste çizimde görülen engel arkası gölgeler.

## Tutarlılık denetimleri

| Denetim | Sonuç |
|---|---|
| `ros2 bag play` (rate 2) + canlı `haritalama` düğümü → `harita_kaydet` / çevrimdışı `bagdan_harita` (R005) | 76 800 hücrenin 0'ı farklı |
| `harita_kaydet` ile keşif bittikten 9 s sonra kaydedilen harita (`soru2_harita.pgm`) / çevrimdışı R005 | 76 800 hücrenin 0'ı farklı (bayt bayt aynı) |
| Keşif düğümünün bitişte kendi kaydettiği harita (`kesif_sonu_harita`) / `harita_kaydet` çıktısı | 76 800 hücrenin 21'i farklı. Keşif düğümü haritayı tamamlandığı anda (sim 337 s) kaydetti, `harita_kaydet` yaklaşık 9 s sonra (günlük zaman damgaları); bilinen hücre 52 060 → 52 067. Muhtemel neden (yorum): aradaki sürede gelen taramalar |
| Robot dururken ardışık lazer taramaları arasındaki fark | 0.000000 m (bkz. `soru2_lazer_dogrulama.md`) |
| `/odom` başlangıç pozu (spawn (1.0, 5.0, 0)) | (1.0, 5.0, 0.0): odom = dünya çerçevesi |
| Tarama-odom zaman ofseti taraması (ilk kayıt, −0.3…+0.3 s) | En iyi ofset 0.00 s (isabet oranı 0.9936, dönerken 0.9929) |
| `/scan` çerçevesi | `base_scan` |
| Keşif kaydında > 0.5 m hatalı ışınlar (3490 taramanın tamamı, `lazer_dogrula_bag`) | 16 825 hatanın 10 473'ü (%62.3) dört ek-yeri ışınında (#540, #1260, #180, #900); maske + filtre sonrası 5 709 hatalı ölçüm kalıyor (bkz. `soru2_lazer_dogrulama.md`) |

## Gelişim notu (önceki denemeler)

- **k1 (360 ışın, filtre yok, yaklaşık 100 s).** Harita bina dışına taşan boş ışınlar ve engel içinde boş hücreler gösterdi: doğruluk 0.9124 (bina dışı bilinen hücreler hata sayılarak; eski tanımla 0.9568), dolu precision 0.8651, bina dışında bilinen 1257 hücre. Zamanlama doğruydu (ofset 0). Hatalar `gpu_lidar` ölçümlerinden geliyordu.
- **k3 (1440 ışın + sıyırma filtresi, ek-yeri maskesi yok).** Keşif 422 s sürdü, 96.6 m yol alındı. Doğruluk 0.9951 (bina dışında bilinen hücre 0, yeni tanımla da aynı), dolu P/R 0.9976 / 0.8694, kapsama 0.9977, yanlış dolu hücre 6. Bu kaydın 4564 taramasında > 0.5 m hatalı 21 061 ışının 13 841'i (%65.7) ek-yeri ışınlarıydı. Bunun üzerine `ignore_beam_angles` eklendi.
- **k4.** Keşif iki küçük, gözlenemeyen sınır arasında gidip geldi ve koşu durduruldu. Bunun üzerine "ziyaret edilmiş küme" kuralı eklendi (`planning.choose_frontier`, `visited_radius_m`).
