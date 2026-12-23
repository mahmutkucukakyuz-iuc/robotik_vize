# Soru 2: lazer doğrulaması (gpu_lidar, 1440 ışın, `<noise>` yok)

**Yöntem.** Robot dört farklı pozda durdurulup her pozda 10 tarama alındı:

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false x:=<x> y:=<y> yaw:=<yaw>
ros2 run rk6_mapping lazer_dogrula --ros-args -p tarama_sayisi:=10 -p use_sim_time:=true
```

Gerçek mesafe, `config/ortam.yaml` yerleşimine analitik ışın atmayla bulundu (`layout.raycast`); poz `/odom`'dan (gerçek poz) alındı. Ölçüm tarihi 2026-12-13.

## Ham ölçüm (maske ve filtre yok)

| Poz (x, y, yaw) | Ortalama | Medyan | 95. yüzdelik | En büyük | > 0.05 m | > 0.5 m | Ardışık tarama farkı |
|---|---|---|---|---|---|---|---|
| (1.0, 5.0, 0) | 0.0115 m | 0.0004 m | 0.0138 m | 4.244 m | 0.0162 | 0.0028 | 0 |
| (3.0, 2.0, 0.7) | 0.0055 m | 0.0007 m | 0.0052 m | 1.820 m | 0.0035 | 0.0035 | 0 |
| (8.0, 8.0, −2.0) | 0.0042 m | 0.0005 m | 0.0035 m | 2.330 m | 0.0028 | 0.0028 | 0 |
| (12.5, 5.0, 3.0) | 0.0117 m | 0.0005 m | 0.0124 m | 4.800 m | 0.0183 | 0.0028 | 0 |

- **Rastgele gürültü yok.** Robot dururken ardışık taramalar arasındaki en büyük fark 0.000000 m. Medyan hata 0.4–0.7 mm. Bu yüzden raporda "gürültüsüz" ifadesi şu anlamda kullanılmalı: **rastgele gürültü yok; ama `gpu_lidar` deterministik (her seferinde aynı) ölçüm hataları veriyor.** Bu hatalar ölçüldü ve haritalamada büyük ölçüde filtrelendi, ama hepsi temizlenmiyor (aşağıda).
- **Büyük hatalar belirli ışınlarda toplanıyor.** Hatası 0.5 m'yi aşan ışınlar her taramada aynı indekslerde: çoğunlukla #180, #540, #900 ve #1260, yani −135°, −45°, +45° ve +135°. Bu açılar 360°'lik taramayı oluşturan dört adet 90°'lik GPU kamerasının ek yerlerine denk geliyor (bu bir yorum; ölçülen olgu, büyük hataların bu dört indekste toplanması).
- **Kalan büyük hataların bir kısmı kenarlarda.** Eski bir analizde (k3 kaydının ilk 2001 taraması, maske öncesi) > 0.5 m hataların 3256 / 9130'unda gerçek geometride ±3 ışın içinde bir derinlik süreksizliği (kapı ya da engel kenarı) vardı. Bu sayı yeniden üretilmedi.
- **Sıyırma açısında mesafe fazla çıkıyor.** 360 ışınlı ilk kayıtta koridor duvarına 6° ile gelen ışın 8.85 m yerine 10.33 m ölçtü.

## Sürüş kayıtlarının tamamı (bag analizi)

Her tarama, zaman damgasına interpole edilen gerçek pozla (`/odom`) yerleşime analitik ışın atmayla karşılaştırıldı. Yalnız ölçümün ve gerçek mesafenin ikisinin de sonlu olduğu ışınlar sayıldı. Komut ve ham çıktı: `soru2_lazer_bag_analizi.txt`.

```bash
ros2 run rk6_mapping lazer_dogrula_bag --bag ~/rt_q2_bags/k5
```

| Kayıt | Tarama | Karşılaştırılan ışın | > 0.5 m hata (ham) | Bunların ek-yeri ışınında olanı | Maske + filtre 10° sonrası > 0.5 m | Kalan en büyük hata |
|---|---|---|---|---|---|---|
| k5 (önceki rapor koşusu; rapor haritası artık k7 kaydından, k7 kaydında bu analiz yapılmadı) | 3490 | 5 022 439 | 16 825 (%0.335) | 10 473 (%62.3) | 5 709 (%0.115) | 10.73 m |
| k3 (maske öncesi keşif) | 4564 | 6 570 629 | 21 061 (%0.321) | 13 841 (%65.7) | 6 582 (%0.101) | 11.15 m |

- Maske ve sıyırma filtresi büyük hataların yaklaşık üçte ikisini atıyor, ama **hepsini değil**: k5'te 5 709 hatalı ölçüm (her 1000 ışından yaklaşık 1'i) haritalamaya giriyor ve aralarında 10 m'yi aşan hatalar var. Ölçülen olgu: k5 haritasında yalnız 1 yanlış dolu hücre ve bina dışında 0 bilinen hücre kaldı (`soru2_k5/soru2_kesif_metrikler.md`); rapor koşusu k7'de 3 ve 0 (`soru2_kesif_metrikler.md`). Yorumumuz (ayrıca ölçülmedi): bu ölçümler tek tük olduğu için log-odds birikimi, aynı hücreleri defalarca doğru gözleyen ışınlarla onları bastırıyor; bir kısmı da kenar süreksizliklerinde olup yine gerçek bir yüzeye düşüyor olabilir. Filtre kapatıldığında ise k5 kaydında 3 664, k7 kaydında 4 896 hücre bina dışına taşıyor (`soru2_k5/soru2_param_metrikler.md` ve `soru2_param_metrikler.md`, FILTRE_YOK).
- Bağımsız bir canlı denetimde, (1.785, 0.771, −172.9°) pozunda #80 (−160°) ışını 10 taramanın 10'unda 0.5 m'den fazla hatalıydı. Maske ve 10° filtreden sonra en büyük hata 1.48 m kaldı; yalnız 15° filtrede 0.04 m'ye indi.
- Önceki sürümde bu bölümde k5 için "3441 tarama, 16 565 hatanın 10 332'si" yazıyordu. Bu sayılar yeniden üretilemedi (hangi tarama alt kümesinin kullanıldığı kaydedilmemişti). Yukarıdaki tablo, kaydın tamamı için yeniden ölçülen değerlerdir. Bağımsız bir denetimde de benzer sayılar bulundu (3490 tarama, 16 877 / 10 477, oran %62). Küçük farkın nedeni araştırılmadı (muhtemelen sayım kuralındaki bir ayrıntı, ör. menzil sınırındaki ışınlar).

## İyileştirmeler ve etkisi

| Ayar | Poz | Ortalama | 95. yüzdelik | > 0.5 m oranı | Atılan ışın |
|---|---|---|---|---|---|
| 360 ışın (ilk sürüm, ham) | (1.0, 5.0, 0) | 0.0526 m | 0.0743 m | 0.0141 | – |
| 360 ışın (ilk sürüm, ham) | (3.0, 2.0, 0.7) | 0.0192 m | 0.0198 m | 0.0111 | – |
| 1440 ışın, ham | (1.0, 5.0, 0) | 0.0115 m | 0.0138 m | 0.0028 | – |
| 1440 ışın + ek-yeri maskesi + sıyırma filtresi 10° | (1.0, 5.0, 0) | 0.0044 m | 0.0084 m | 0.0014 | 0.0194 |
| 1440 ışın + ek-yeri maskesi + sıyırma filtresi 10° | (3.0, 2.0, 0.7) | 0.0027 m | 0.0052 m | 0.0007 | 0.0056 |
| 1440 ışın + ek-yeri maskesi + sıyırma filtresi 10° | (8.0, 8.0, −2.0) | 0.0009 m | 0.0033 m | 0.0000 | 0.0042 |
| 1440 ışın + ek-yeri maskesi + sıyırma filtresi 10° | (12.5, 5.0, 3.0) | 0.0037 m | 0.0078 m | 0.0007 | 0.0201 |

Sonuç olarak haritalama düğümünde şu ayarlar kullanıldı:

- Tarayıcı 1440 ışın.
- `ignore_beam_angles = [−135, −45, 45, 135]`: dört ek-yeri ışını atılır.
- `min_incidence_deg = 10`: sıyırma ve karışık piksel filtresi.

CPU lidar (`type="lidar"`) da denendi. Gazebo Jetty bu tipi desteklemiyor ("Sensor type LIDAR not supported yet. Try using a GPU LIDAR instead.").

Ham konsol çıktısı: durgun pozlar için `lazer_dogrula` aracının 2026-12-13 çıktısı (ek-yeri satırlarındaki açı etiketi aracın eski sürümünde yanlış basılıyordu; indeksler elle hesaplandı). Sürüş kayıtları için `soru2_lazer_bag_analizi.txt`.
