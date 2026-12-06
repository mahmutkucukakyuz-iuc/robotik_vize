# rk6 final demo videosu: kurgu notu

Güncel dosya: `rk6_final_demo.mp4`, okuma zinciri sürümü v2 (sayı ve süre düzeltmesi, olaylara bağlı ses). 104,5 s, 1920×1080, 30 fps, H.264 + AAC 160 kb/s. Üretim: 2026-12-06. Kayıt aynı; yalnız `compose_video` yeniden çalıştırıldı.
Arşiv:
- `rk6_final_demo_zincir_v1.mp4`: okuma zinciri sürümü v1, 89,0 s (2026-12-06 öğleden sonra).
- `rk6_final_demo_parmak_v1.mp4`: parmak ucu sürümü, ADC zinciri ve açıklama bölümü yok (2026-12-06 gece).
- `rk6_final_demo_ir_eski.mp4`: temassız IR sensör sürümü (2026-12-05).

## Açılış (hook kontrolü, okuma zinciri sürümü)
Üç açılış seçeneği hazırlandı, seçimi Mahmut yaptı (2026-12-06).
- **Seçilen, A: "106 okudu = 83 °C".** İlk kare: parmaklar 85 °C'lik küpe değiyor, panelde "ADC → °C" satırı. Robot bırakıp elini çekiyor. Ekrandaki yazı: "Sağ parmak 107 okudu. Bu, 83 °C demek." Sayılar kaydın kendisinden geliyor: karar anından önceki 0,3 s'deki sağ parmak ADC değerlerinin medyanı ve onun çevrildiği sıcaklık. Seçenekte örnek olarak 106 yazıyordu; bu kayıtta 107 çıktı. Videonun yeni konusunu (ham sayıdan sıcaklığa) ilk saniyede soruyor; cevabı açıklama bölümü veriyor.
- Elenen, B: yaklaştıkça ısınıyor. Önceki videonun açılışı; yeni konu ilk saniyede görünmüyor.
- Elenen, C: devre önde. Devre şeması ve düşen gerilim; robot ikinci planda kalıyor.

## Kurgu
1. **Açılış, gerçek hız, ~4 s:** ocak küpüne dokunma ve bırakma.
2. **Açıklama, ~28,5 s (v2; v1'de ~18 s):** solda devre şeması (5 V → 10 kΩ → düğüm → ADC; NTC → GND), sağda kaydın aynı anındaki gerçek sayılarla altı adım tek tek açılıyor:
   1. ısı → direnç
   2. direnç → gerilim
   3. gerilim → ADC sayısı
   4. sayı → direnç (yazılım)
   5. Beta denklemi → °C
   6. iki parmak ortalaması → kademe → tepki

   Altta "donanım (1–3): eklenti, yazılım (4–6): ntc_converter ve thermal_pick" notu var.
3. **Tam tur, 2× hız:** panelde canlı "ADC sol · sağ → °C" satırı.
4. **Sonuç kartı, 12 s (v2; v1'de 7 s):** tabloya ek olarak okuma zinciri satırı.

## v2 düzeltmeleri (2026-12-06)
Kaynak: Gemini 4 Neon'un videoyu izleyip verdiği kurgu yorumu (ses yok, saniyede 1 kare). Bulgular video karelerinden kontrol edildi. Mahmut "sayıları ve süreleri düzelt" dedi.
- **Açılışta tek sayı:** başlık kartı "Bu, 83 °C demek." yerine "Bu, 82,7 °C demek." (paneldeki sayıyla aynı hassasiyet). Üst şeritte iki parmak ortalaması (82,6) yazmıyor: "Ocaktan yeni: ÇOK SICAK → bırakıyor, elini çekiyor". Açılış seçimi değişmedi, A korunuyor; yalnız sayı yazımı değişti.
- **Açılışta sonuç tablosu yok:** tablo yalnız "Ocaktan yeni" satırını gösteriyor. Önceden 6/6 dolu görünüyordu ve sonucu baştan veriyordu.
- **85 °C ile 82,7 °C karışmasın:** 1. adımda "85 °C'lik küpe değen parmak 82,7 °C'de: ≈ 1,17 kΩ", bilek karesi altında "85 °C'lik küpe değiyor". 85 küpün gerçek sıcaklığı, 82,7 parmağın ölçtüğü.
- **"Uzakta" yazısı panelle çelişmesin:** "parmak uzakta: nesneyi hissetmiyor" yerine "uzakta; parmak önceki küpten oda sıcaklığına dönüyor". Önceden yazı "hissetmiyor" derken panel önceki küpten kalan 0,1 °C'yi gösteriyordu.
- **Süreler:** açıklamada adım başına 2,6 s → 4,5 s, son adım 5 s → 6 s (bölüm ~18 s → 28,5 s). Sonuç kartı 7 s → 12 s.
- **Yapılmadı:** 2× hızda "hızlı taşıma" farkının görünmemesi (ayrı bir kurgu kararı).

## Ses (v2, 2026-12-06)
Mahmut "bazı durumlar için ses ekleyecektik" dedi. Olaylara bağlı kısa sesler eklendi, müzik yok. Sesler numpy ile sentezlendi (indirme, lisans ya da ücret yok).

| Olay | Ses | Videoda |
| --- | --- | --- |
| Parmak küpe değdi (TEMAS çipi yandığı an) | nötr kısa tık | 6 kez |
| Karar, taşınacak küp | kademeye göre ton: soğuk tiz (1046 Hz), ılık 784 Hz, sıcak tok (587 Hz) | 4 kez |
| Karar, ÇOK SOĞUK / ÇOK SICAK → reddet | çift uyarı bipi (soğukta 1320 Hz, sıcakta 660 Hz) | açılış, Buz, Ocaktan yeni |
| Küp bölgeye bırakıldı | perdesi düşen tok yerleştirme sesi | 4 kez |
| Açıklamada yeni adım | kısık arayüz tıkı | 6 kez |
| Sonuç kartı | do-mi-sol kapanış akoru | 1 kez |

- Tık sesi kayıttaki `touch` olayına değil gerçek temasa bağlı: `touch` dokunma hareketinin başladığı an, panel o anda hâlâ "temas yok" gösteriyordu.
- Tepe −4,4 dBFS (sınır −3). Senkron karelerden kontrol edildi (36,6 s TEMAS, 49,4 s "bırakıldı").
- Efektler kütüphanede: `Video-Isleri/kutuphane/ses/rk6-sentez/`.

```bash
ros2 run rk6_thermal compose_video     # kareler + ~/rk6_video/cues.json (ses işaretleri)
ros2 run rk6_thermal mix_audio         # ~/rk6_video/rk6_audio.wav
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video\rk6_audio.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart rk6_final_demo.mp4
```
`ros2 run ... mix_audio` için paket yeniden derlenmeli (`setup.py`'ye eklendi); derlemeden `python3 -m rk6_thermal.mix_audio` aynı işi yapar.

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
