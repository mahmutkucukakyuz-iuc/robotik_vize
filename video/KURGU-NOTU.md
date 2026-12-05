# rk6 final demo videosu: kurgu notu

Güncel dosya: `rk6_final_demo.mp4`, parmak ucu sensörü sürümü. 73,9 s, 1920×1080, 30 fps, H.264, 5,6 MB. Üretim: 2026-12-06.
Eski dosya: `rk6_final_demo_ir_eski.mp4`, temassız IR sensör sürümü, 2026-12-05. Davranış artık farklı; yalnız arşiv için duruyor.

## Açılış (hook kontrolü, parmak ucu sürümü)
Üç açılış seçeneği hazırlandı, seçimi Mahmut yaptı (2026-12-06).
- **Seçilen, B: yaklaştıkça ısınıyor.** İlk kare: parmaklar 85 °C'lik küpün iki yanında (8,5 mm), dokunmadan; okuma yavaşça yükseliyor, panelde "temas yok · mesafe 8,5 mm". İlk hareket: parmaklar kapanıyor, "TEMAS", okuma ~83 °C'ye çıkıyor, robot bırakıp elini çekiyor. Senin el benzetmenin ilk saniyede görünmesi için seçildi.
- Elenen, A: dokundu, bıraktı. Temas anı ve kırmızı "ÇOK SICAK" ile açılış; yazı "Dokundu, 82 °C hissetti, bıraktı." En sert an önde, ama yaklaşma etkisi görünmüyor.
- Elenen, C: buza dokundu. A ile aynı mekanizma, soğuk tarafı (−16,6 °C).

**Yazıda yapılan değişiklik:** Önerilen yazı "Uzakta 20 °C, yanında 37 °C, dokununca 82 °C." idi. Kayıtta parmak, bir önceki küpten (sıcak kahve) kalan ısıyla "uzakta" 23,5 °C okudu. Sahte bir "20 °C" yazmamak için "uzakta" kısmı çıkarıldı. Ekrandaki yazı ölçülen iki değeri gösteriyor: "Yanında 37 °C · dokununca 83 °C → bıraktı."

## Eski IR sürümünün açılış seçimi (2026-12-05)
- Seçilen A: "85 °C ölçtü, dokunmadı." Elenenler: B (6 küp, 5 kademe) ve C (leke etkisi).

## Kurgu
1. **Açılış, gerçek hız, ~5 s:** ocak küpü; yanında bekleme, dokunma, bırakma.
2. **Tam tur, 2× hız:** 6 küp için yaklaş, parmaklar yanında, dokun, karar, tepki. İlk 2,5 s'de "Baştan: 6 küp, 5 kademe" yazısı.
3. **Sonuç kartı, 7 s:** gerçek sıcaklık, yanında (dokunmadan), dokununca, kademe, tepki; altında doğru kademe sayısı, en büyük fark ve varsayım notu.

Yerleşim:
- solda Gazebo genel bakış ve altında canlı dolan tablo (yanında / dokununca / kademe / tepki),
- sağda bilek kamerası (parmaklardaki altın sensör işaretleri görünüyor) ve parmak ucu sensör paneli: büyük sıcaklık, temas varken kademe adı, yokken "temas yok" ve mesafe, 5 renkli kademe çubuğu, son 15 s grafiği,
- üstte Türkçe adım yazısı.

## Nasıl üretildi
Ekran kaydı kullanılmadı. Video dünyasındaki sabit genel bakış kamerası, bilek kamerası, iki parmağın sıcaklık, temas ve mesafe bilgisi ve `thermal_pick` olayları simülasyon zamanıyla kaydedildi (`demo_recorder`). `compose_video` kareleri birleştirdi, Windows'taki FFmpeg H.264'e kodladı.

```bash
ros2 launch rk6_thermal thermal_record.launch.py      # ~/rk6_video_raw (Gazebo penceresi açılmaz, 0,4× hız)
ros2 run rk6_thermal compose_video                    # ~/rk6_video/frames
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video\frames\%06d.jpg" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart rk6_final_demo.mp4
```

## Bu kayıttaki ölçümler
Videodaki sayılar bu kayda ait:
- 6/6 küp doğru kademede,
- dokununca en büyük fark 2,5 °C (85 °C'lik küp, termistör gibi ortama doğru sapma),
- kademe eşikleri geçici varsayım.
