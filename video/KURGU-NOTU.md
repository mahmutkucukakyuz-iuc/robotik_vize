# rk6 final demo videosu: kurgu notu

Güncel dosya: `rk6_final_demo.mp4`, okuma zinciri sürümü (parmak ucu sensörü + 5 V NTC/ADC). 89,0 s, 1920×1080, 30 fps, H.264, 6,4 MB. Üretim: 2026-12-06.
Arşiv:
- `rk6_final_demo_parmak_v1.mp4`: parmak ucu sürümü, ADC zinciri ve açıklama bölümü yok (2026-12-06 gece).
- `rk6_final_demo_ir_eski.mp4`: temassız IR sensör sürümü (2026-12-05).

## Açılış (hook kontrolü, okuma zinciri sürümü)
Üç açılış seçeneği hazırlandı, seçimi Mahmut yaptı (2026-12-06).
- **Seçilen, A: "106 okudu = 83 °C".** İlk kare: parmaklar 85 °C'lik küpe değiyor, panelde "ADC → °C" satırı. Robot bırakıp elini çekiyor. Ekrandaki yazı: "Sağ parmak 107 okudu. Bu, 83 °C demek." Sayılar kaydın kendisinden geliyor: karar anından önceki 0,3 s'deki sağ parmak ADC değerlerinin medyanı ve onun çevrildiği sıcaklık. Seçenekte örnek olarak 106 yazıyordu; bu kayıtta 107 çıktı. Videonun yeni konusunu (ham sayıdan sıcaklığa) ilk saniyede soruyor; cevabı açıklama bölümü veriyor.
- Elenen, B: yaklaştıkça ısınıyor. Önceki videonun açılışı; yeni konu ilk saniyede görünmüyor.
- Elenen, C: devre önde. Devre şeması ve düşen gerilim; robot ikinci planda kalıyor.

## Kurgu
1. **Açılış, gerçek hız, ~4 s:** ocak küpüne dokunma ve bırakma.
2. **Açıklama, ~18 s:** solda devre şeması (5 V → 10 kΩ → düğüm → ADC; NTC → GND), sağda kaydın aynı anındaki gerçek sayılarla altı adım tek tek açılıyor:
   1. ısı → direnç
   2. direnç → gerilim
   3. gerilim → ADC sayısı
   4. sayı → direnç (yazılım)
   5. Beta denklemi → °C
   6. iki parmak ortalaması → kademe → tepki

   Altta "donanım (1–3): eklenti, yazılım (4–6): ntc_converter ve thermal_pick" notu var.
3. **Tam tur, 2× hız:** panelde canlı "ADC sol · sağ → °C" satırı.
4. **Sonuç kartı, 7 s:** tabloya ek olarak okuma zinciri satırı.

## Önceki açılış seçimleri
- Parmak ucu v1 (2026-12-06 gece): B seçildi ("Yanında 37 °C · dokununca 83 °C → bıraktı"; "uzakta" değeri parmakta kalan ısı yüzünden çıkarıldı). A ve C elendi.
- IR sürümü (2026-12-05): A seçildi ("85 °C ölçtü, dokunmadı."). B ve C elendi.

## Nasıl üretildi
Ekran kaydı kullanılmadı. Video dünyasındaki sabit genel bakış kamerası, bilek kamerası, parmakların sıcaklık, temas, mesafe ve okuma zinciri değerleri (ADC, NTC direnci, çevrilen °C) ve `thermal_pick` olayları simülasyon zamanıyla kaydedildi (`demo_recorder`). `compose_video` kareleri birleştirdi, Windows'taki FFmpeg H.264'e kodladı.

```bash
ros2 launch rk6_thermal thermal_record.launch.py      # ~/rk6_video_raw (Gazebo penceresi açılmaz, 0,4× hız)
ros2 run rk6_thermal compose_video                    # ~/rk6_video/frames
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video\frames\%06d.jpg" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart rk6_final_demo.mp4
```

## Bu kayıttaki ölçümler
Videodaki sayılar bu kayda ait:
- 6/6 küp doğru kademede.
- Dokununca en büyük fark 2,4 °C (85 °C'lik küp; termistör gibi ortama doğru sapma).
- Açıklama bölümündeki örnek: sağ parmak, ocak küpüne dokunurken. ADC 107 → 0,52 V → R_NTC 1,17 kΩ → 82,7 °C. İki parmak ortalaması 82,6 °C → ÇOK SICAK → bırak.
- Panelde ADC değeri, gürültü yüzünden ±1 oynuyor (0,5 LSB gürültü varsayımı).
- Kademe eşikleri geçici varsayım.
