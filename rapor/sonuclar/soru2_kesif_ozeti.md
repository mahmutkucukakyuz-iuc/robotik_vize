# Soru 2: otomatik keşif koşusu ve tutarlılık denetimleri (2026-12-13, kayıt `k7`)

Tüm sayılar gerçek koşudan alındı. Ortam: WSL Ubuntu 26.04, ROS 2 Lyrical, Gazebo Jetty, `gui:=false`. Koşu son kodla yapıldı: 1440 ışın, ek-yeri maskesi, sıyırma filtresi, görüş hatlı bakış noktası seçimi ve temizlenmeyen sınırın başka bakış noktasından yeniden denenmesi (`bakis_deneme_sayisi` 3). Demo videosu (`video/rk6_final_soru2_demo.mp4`) aynı koşudan; `video_kaydedici` koşu boyunca açıktı.

Önceki rapor koşusu k5'in (bakış noktası kuralından önce) bütün dosyaları `soru2_k5/` altında duruyor. İki koşunun karşılaştırması `soru2_kesif_karsilastirma.md` dosyasında.

## Koşu

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false kayit:=$HOME/rt_q2_bags/k7
ros2 run rk6_mapping video_kaydedici --ros-args -p use_sim_time:=true -p out_dir:=$HOME/rk6_q2_video_raw_k7
# video_kaydedici 'hazir' dosyasini yazinca (ilk ustten kamera karesi):
ros2 run rk6_mapping kesif --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/kesif.yaml \
    -p use_sim_time:=true -p harita_dosyasi:=$HOME/rt_q2_logs/k7/kesif_sonu_harita
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/rt_q2_logs/k7/harita   # -> soru2_harita.pgm/.yaml
```

| Ölçü | Değer |
|---|---|
| Keşif sonucu | `KESIF TAMAMLANDI (ulasilabilir sinir kalmadi)` |
| Keşif süresi (simülasyon) | 415 s |
| Kat edilen yol | 99.9 m (keşif düğümü), bag'deki `/odom`'dan 99.90 m |
| Ulaşılan sınır hedefi | 42 |
| Seçilen hedef ("yeni hedef" günlük satırı) | 48 |
| Başka bakış noktasından yeniden deneme | 22 farklı (küme, bakış noktası) çifti. Günlükte 23 `sinir temizlenmedi -> baska bakis noktasindan tekrar` satırı var; biri aynı bakış noktasının, hedef değişip geri dönünce yeniden seçilmesi. Düğümün bitiş satırı seçimleri sayar: "yeniden deneme 23". Bu sayıya, başka bir hedefe giderken 1 m yakınından geçilip temizlenmeyen bir kümenin ilk gerçek hedeflenmesi de girer (korunan ziyaret kuralı bunu 1 deneme sayar, günlükte "deneme 2/3"); kaçının böyle olduğu ayrıca ayrılmadı. |
| Gözlenemez sayılan sınır kümesi | 2 (ikisi de 3 deneme sonunda: kümeler (1.50, 1.75) A dolabının yanı ve (11.26, 8.65) E masasının yanı) |
| Çarpışma önleme uyarısı | 0 |
| İlerleme zaman aşımı (kara liste) | 1: sim 209.2 s, `hedefe ilerleme yok, kara listeye: (10.05, 5.55)` |
| Koşu boyunca en kısa lazer ölçümü (lazer merkezinden) | 0.227 m (gövde ön ucu 0.16 m). Çarpışma ayrıca ölçülmedi |
| Bag süresi, mesaj sayısı | 462.3 s; `/scan` 4488, `/odom` 22 433, `/tf` 22 433, `/clock` 448 587, `/cmd_vel` 4147 |
| Haritalamada işlenen tarama (bag'den, `bagdan_harita`) | 4486 / 4488 |
| Maske ve filtreyle atılan ışın (canlı haritalama düğümü, launch kapanmadan önceki son günlük) | 67 790 / 6 477 120 (%1.05) |

Not: Keşif düğümü ilk hedefini sim 12.6 s'de seçti; o ana kadar robot başlangıç noktasında durdu. Keşif düğümünün süresi bu andan başlar.

**Bag kaydı.** Koşu betikle yürütüldü ve terminalde Ctrl+C ile kapatılmadı; günlükte kapanışı Gazebo sürecinin çıkışı başlatıyor (`process[gazebo-1] was required: shutting down launched system`). Launch kapanırken `ros2 bag record` SIGINT'ten 5 s, SIGTERM'den 10 s sonra da durmadı; launch onu SIGKILL ile kapattı ve `metadata.yaml` yazılmadı. Launch'ın kendisine SIGINT giden denemelerde kayıt düzgün kapandı (`Recording stopped`; Kılavuz §6.2 ve §6.3). Kayıt `ros2 bag reindex ~/rt_q2_bags/k7 -s mcap` ile yeniden indekslendi. Kayıt eksiksiz: bag'den çevrimdışı üretilen harita (`bagdan_harita`, R005) kaydedilen haritayla hücre hücre aynı (aşağıda).

## Hücre bazında karşılaştırma (0.05 m, kaydedilen .pgm)

Ayrıntılar `soru2_kesif_metrikler.md` dosyasında. Üst üste çizim `soru2_kesif_ust_uste.png`, robot yolu `soru2_kesif_yol.png`.

| Metrik | Değer |
|---|---|
| Doğruluk (bilinen hücrelerde; bina dışında bilinen hücre hata sayılır) | 0.9966 |
| Dengeli doğruluk ((dolu recall + boş recall) / 2) | 0.9474 |
| Dolu IoU | 0.8940 |
| Dolu precision / recall (görülebilir yüzey) | 0.9988 / 0.8950 |
| Dolu precision / recall (1 hücre tolerans) | 1.0000 / 0.9482 |
| Boş precision / recall / IoU | 0.9964 / 0.9999 / 0.9963 |
| Kapsama | 0.9977 |
| Haritada / gerçekte boş alan | 124.27 m² / 123.84 m² |
| Yanlış dolu hücre | 3 |
| Engel üzerinde boş işaretli hücre | 177 |
| Bina dışında bilinen hücre | 0 |
| Kaçırılan görülebilir dolu hücre: haritada boş / bilinmeyen | 177 / 119 (toplam 296 / 2818) |
| Dolu recall, hücrenin engelle kaplanan alanına göre: < 0.5 / = 0.5 / > 0.5 | 0.587 (104 hücre) / 0.917 (2562) / 0.730 (152) |
| Haritada bilinmeyen kalan gerçek boş hücre (engel çevresine göre sayım; k5'te çoğu engel arkası gölge) | 3 (k5: 117). k7'deki 3 hücre gölge değil: gözlenmiş, `/map` değeri 44–59 |

Doğruluk sınıf dengesizliğinden etkilenir (bilinen hücrelerin yaklaşık %95'i boş); harita kalitesi için asıl ölçütler dolu P/R/IoU ve boş IoU'dur. Gerçek ızgara, engelle kesişen her hücreyi dolu sayar; 0.05 m'lik ızgarada duvar yüzleri hücrelerin tam ortasından geçtiği için görülebilir dolu hücrelerin 2562 / 2818'i yarı dolu. Kaçırılan 296 hücrenin 177'si haritada boş, 119'u haritada bilinmeyen. Bu 119 hücrenin hepsi gözlenmiş (hem dolu hem boş gözlem almış); `/map` değeri 29–63 arasında kaldığı için trinary kayıtta bilinmeyen (205) olmuş, hiç gözlenmemiş hücre yok (k7 bag'inden çevrimdışı hesaplandı, 2026-12-13). Boş işaretlenenlerin muhtemel nedeni (ölçülmedi, yorum): duvarı sıyırarak geçen ışınların hücrenin boş yarısından geçip onu boşaltması.

## Tutarlılık denetimleri

| Denetim | Sonuç |
|---|---|
| `harita_kaydet` ile keşif bittikten ~8 s sonra kaydedilen harita (`soru2_harita.pgm`) / keşif düğümünün bitişte kendi kaydettiği `kesif_sonu_harita` | 76 800 hücrenin 0'ı farklı |
| `soru2_harita.pgm` / bag'den çevrimdışı R005 (`parametre_karsilastir`) | 76 800 hücrenin 0'ı farklı |
| `ros2 bag play` + canlı `haritalama` düğümü ile yeniden oynatma | k7 için denenmedi (k5'te 76 800 hücrenin 0'ı farklıydı, `soru2_k5/soru2_kesif_ozeti.md`) |
| Keşif kaydındaki > 0.5 m hatalı ışınlar (`lazer_dogrula_bag`) | k7 için denenmedi; k5 ölçümü `soru2_lazer_dogrulama.md` dosyasında |
| Robot dururken ardışık lazer taramaları arasındaki fark | 0.000000 m (bkz. `soru2_lazer_dogrulama.md`) |
| `/scan` çerçevesi | `base_scan` |

## Gelişim notu (önceki denemeler)

- **k1 (360 ışın, filtre yok, yaklaşık 100 s).** Harita bina dışına taşan boş ışınlar ve engel içinde boş hücreler gösterdi: doğruluk 0.9124, dolu precision 0.8651, bina dışında bilinen 1257 hücre. Hatalar `gpu_lidar` ölçümlerinden geliyordu.
- **k3 (1440 ışın + sıyırma filtresi, ek-yeri maskesi yok).** Keşif 422 s, 96.6 m yol. Bu kaydın 4564 taramasında > 0.5 m hatalı 21 061 ışının 13 841'i (%65.7) ek-yeri ışınlarıydı; bunun üzerine `ignore_beam_angles` eklendi.
- **k4.** Keşif iki küçük, gözlenemeyen sınır arasında gidip geldi ve koşu durduruldu. Bunun üzerine "ziyaret edilmiş küme" kuralı eklendi.
- **k5 (önceki rapor koşusu).** 337 s, 80.3 m, 46 hedef. Ziyaret kuralı temizlenmeyen sınırı ilk ziyaretten sonra kalıcı olarak atlıyordu; A odasındaki dolabın arkasında 72, B'deki tezgâhın arkasında 15 hücre olmak üzere 117 gerçek boş hücre bilinmeyen kaldı.
- **k6.** Bakış noktası ve yeniden deneme kuralının ilk sürümü: 372 s, 88.3 m, 40 hedef, 23 farklı yeniden deneme (günlükte 24 seçim), 9 gözlenemez küme, 11 bilinmeyen gerçek boş hücre. Bu sürümde bir küme kısmen temizlense de deneme sayılıyordu (ör. robot bir odaya girdikçe ilerleyen sınır); bu yüzden büyük kümeler de deneme hakkını harcayabiliyordu. Düzeltme: deneme ancak kaydedilen hücrelerin en az yarısı hâlâ sınırdaysa sayılır. Bu koşuda `harita_kaydet` 10 s içinde `/map` alamadı (`use_sim_time:=true` ile başlatılmıştı; k7'de bu parametre olmadan çalıştı); metrikler keşif düğümünün bitişte kaydettiği haritadan.
- **k7 (bu koşu).** Son kod. Ayrıntılar yukarıda ve `soru2_kesif_karsilastirma.md` dosyasında.
