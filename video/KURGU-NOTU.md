# rk6 final demo videoları: kurgu notları

Teslim dosyaları: `rk6_final_soru1_demo.mp4` (Soru 1, v3, 113,1 s) ve `rk6_final_soru2_demo.mp4` (Soru 2, v7, 116,6 s); notları aşağıda "Soru 1 demo videosu" ve "Soru 2 demo videosu" başlıklarında. Klasördeki öteki final mp4'leri (`rk6_final_demo*.mp4`, `*_v1.mp4`, `*_v2.mp4`, `rk6_final_soru2_demo_v3.mp4`, `rk6_final_soru2_demo_v4.mp4`, `rk6_final_soru2_demo_v5.mp4`) eski sürüm arşividir.

# Arşiv: eski 6 küplü video (`rk6_final_demo.mp4`)

Dosya (arşiv): `rk6_final_demo.mp4`, okuma zinciri sürümü v2 (sayı ve süre düzeltmesi, olaylara bağlı ses). 104,5 s, 1920×1080, 30 fps, H.264 + AAC (`-b:a 160k` ile kodlandı). Üretim: 2026-12-06. Kayıt aynı; yalnız `compose_video` yeniden çalıştırıldı.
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

---

# Soru 1 demo videosu (sıcaklık sensörü + durum makinesi): kurgu notu

Dosya: `rk6_final_soru1_demo.mp4` (v3, 2026-12-14). 113,1 s, 1920×1080, 30 fps, H.264 yuv420p (crf 20) + AAC (`-b:a 160k` ile kodlandı, 48 kHz stereo; iz çoğunlukla sessiz olduğu için ölçülen ortalama yaklaşık 12 kb/s), `+faststart`.
Arşiv: `rk6_final_soru1_demo_v2.mp4` (v2, 106,5 s; notu aşağıda "Arşiv: v2 kurgu notu" başlığında), `rk6_final_soru1_demo_v1.mp4` (v1, 94,1 s). Eski `rk6_final_demo.mp4` (6 küp, Gazebo eklentisi sürümü) arşiv olarak duruyor, silinmedi.
Yapı: 8 küp (yerleşim YAML), sanal sensör düğümü (`virtual_thermometer`), 12 durumlu durum makinesi (`/thermal/state`), `/thermal/warning`, `/gripper_temperature/valid` ve `/status`.
Yerleşim: **yerleşim 1** (v2 ile aynı). Gerekçe: en sıcak küpü 85 °C (ocak), seçilen açılış "85 °C civarı küp" istiyor; sıcaklar bir yanda, soğuklar öbür yanda dizili, beş kademenin hepsi var (2 çok soğuk, 1 soğuk, 2 ılık, 1 sıcak, 2 çok sıcak).

**v3'te ne değişti (2026-12-14).** Yeni ham kayıt alındı ve video baştan kurgulandı. Açılış seçimi (A) ve açılış yazısı değişmedi.
- **Neden yeni kayıt.** v2 videosu eski hareket koduyla çekilmişti. O günden sonra `rk6_thermal` içinde dört düzeltme yapıldı, sonra kod donduruldu:
  1. Hız sınırı (`hiz_siniri.py`): kol yörüngelerinin süresi, konum komutunun tepe eklem hızı 0,8 rad/s'yi (sıcak ve çok sıcak tepkilerde 1,0 rad/s) geçmeyecek biçimde uzatılıyor (`joint_peak_speed_max`, `fast_joint_peak_speed_max`). Amaç, simülasyon yük altındayken kontrolcünün bastığı "out of limits" satırlarını önlemek. Uzun eklem dönüşleri yavaşladı; bu kayıtta en uzun kol yörüngesi 5,63 s (kayıt logu).
  2. Zaman aşımı: hareket sonucu eskiden "süre + 15 s" duvar saatiyle bekleniyordu. Kameralar açıkken simülasyon gerçek zamanın yaklaşık 0,22 katı hızda ilerlediği için uzayan hareketler zaman aşımına düşüyordu. Yeni kural: süre / `min_sim_rate` + `move_timeout_margin_s` (0,1 ve 15 s).
  3. Başarısız bir kol hareketinden sonra eklem durumu gerçek konumdan tazeleniyor (eskiden sonraki hareket bayat konumdan planlanıyordu).
  4. `demo_recorder` kapanışı: kapanışta Traceback çıkmıyor.
- **Başarısız ara kayıt.** `~/rk6_video_raw_soru1_v3` (kod özeti `55e5cc70a963`, 1. düzeltme var, 2–4 yok): 8/8 doğru, ama 3 hareket hatası; logda 19 "out of limits" satırı (3'ü iptal anında, 16'sı bayat eklem durumundan) ve kapanışta 1 Traceback. Görüntüde uyarı pozları tamamlanmıyordu; videoda kullanılmadı.
- **Klasör adları.** `_v3` ve `_v4` kayıt denemesinin sırasıdır, video sürümü değil. Bu video (v3) `~/rk6_video_raw_soru1_v4` kaydından kurgulandı. `~/rk6_video_raw_soru1` v1 ve v2 videolarının kaydıdır.
- **Kartlar yeniden yazıldı** (`compose_video.py`). Ölçüt: her sabit kart adımında ekrana yeni gelen metin en çok 3 kelime/s. Süre elle yazılmıyor, o adımda ilk kez görünen kelime sayısından hesaplanıyor (kelime × 10 + 1 kare, en az 2 s). Metin yaklaşık üçte birine indi. Sonuç kartı iki ayrı kart oldu. Ayrıntı "Kurgu", "Okuma hızı" ve "Karttan çıkarılanlar" başlıklarında.
- **Sayılar yenilendi.** Rapor koşuları dondurulmuş kodla yeniden yapıldı (`rapor/sonuclar/soru1_*`). Ekranda değişenler: ortalama görev süresi 203,7 s → 211,9 s; boş hedef testi 219 → 218 örnek; ocak küpünün tahmini 85,0 → 85,1 °C.
- **Süre.** 106,5 s → 113,1 s. Tur 59,8 s → 63,6 s (görev 178,8 s → 190,4 s sim; hız sınırı uzattı), kartlar 42,5 s → 45,0 s, açılış 4,2 s → 4,5 s.

## Açılış (seçim Mahmut'un)
- **Seçilen, A (korundu):** ilk karede parmaklar ocak küpüne (85 °C) değiyor, panel GEÇERLİ · TEMAS. Robot ÇOK SICAK kararı veriyor, bırakıp elini çekiyor, `/thermal/warning` bandı çıkıyor. Büyük yazı: "5 yerleşim · 40 küp · 40 doğru". Gerçek hız, 4,47 s. İlk kare temastan 0,02 s sonra (panel GEÇERLİ · TEMAS, 42,7 °C), temas tıkı ilk karede. Tablo yalnız ocak satırını gösteriyor (sonuç baştan görünmesin). Ocak, açı sırasında 8. küp olduğu için açılış kaydın sonundan kesildi.
- Açılış uyarıdan 1,3 s sonra bitiyor. Kol o anda küpten çekilmiş, ama sıcak uyarı pozuna henüz varmamış oluyor; pozun tamamı turun sonunda görünüyor (~102 s).
- Elenen, B: "iki zıt tepki" (bölünmüş ekran, −18 °C / 85 °C).
- Elenen, C: "durum makinesi önde".

## Kurgu
1. **Açılış, gerçek hız, 4,47 s** (0–4,47): yukarıdaki A (sim 179,77 → 184,22 s; temas 179,75, karar 181,14, uyarı 182,92).
2. **Sensör kartı, 17,8 s** (4,47–22,23), 3 adım: 10,03 / 3,37 / 4,37 s.
   - Adım 1: solda algılama bantları (0–1,5 mm TEMAS → GEÇERLİ; 1,5–20 mm YAKIN ALAN → GEÇERSİZ; ≥ 20 mm NESNE YOK → GEÇERSİZ) ve "parmak ucu" kutusu. Sağda bu kayıttan ocak küpüne yaklaşma ve dokunma eğrisi: yaklaşma olayından karardan 7 s sonrasına kadar (yaklaşık 19 s sim), arka planı `status`'a göre boyalı (yeşil TEMAS, sarı YAKIN ALAN), karar anı çizgiyle işaretli, 5 s'de bir zaman çentiği.
   - Adım 2: "Küpten ayrılınca okuma oda sıcaklığına yavaşça döner (τ = 4 s)." Eğrinin sağ yarısı bunu gösteriyor.
   - Adım 3: "Gürültü: ADC sayısına Gauss, σ = 0,5 LSB." ve "Karar: GEÇERLİ örneklerin 0,5 s ortalaması."
   - Önceki adımın yazıları ve kart başlığı sonraki adımlarda soluk basılıyor.
3. **Durum makinesi kartı, 19,2 s** (22,23–41,43), 6 adım: 2,70 / 2,03 / 2,03 / 3,70 / 3,03 / 5,70 s. 12 durumun diyagramı PIL ile çizildi (`state_machine.GECISLER`'den; `check_sm_edges` çizimin tabloyla tutarlı olduğunu denetliyor). Diyagram soluk; yalnız o adımın kutusu ve oku vurgulu. Ocak küpünün yolu: SEÇ → YAKLAŞ → DOKUN-ÖLÇ → SINIFLANDIR → TEPKİ: SICAK UYARI. Son adım GEÇERSİZ yolu: "ölçüm geçersiz", "tekrar dene" ve "atla" okları birlikte vurgulu. Alt yazı yalnız iki adımda var: SINIFLANDIR ("85,1 °C ≥ 50 °C → ÇOK SICAK") ve GEÇERSİZ ("Boş hedef testi (raporda): 218 örneğin hepsi GEÇERSİZ."). HATA'ya giden 5 geçiş tek kesik okla ve "hareket hatası (5 durumdan)" etiketiyle özetlendi.
4. **Tam tur, 3× hız (ekranda "3× hız"), 63,57 s** (41,43–105,00): sim 7,18 → 197,78 s. Sol üstte Gazebo genel bakış, sağ üstte bilek kamerası. Panel: canlı ham sıcaklık (`/gripper_temperature`), GEÇERLİ/GEÇERSİZ çipi + status (TEMAS / YAKIN ALAN + en yakın parmak mesafesi / NESNE YOK), kademe çubuğu, karar satırı ("Karar (düzeltilmiş): …"), son 15 s grafiği (geçerli bölgeler yeşil). Bir parmak temasta, öteki değilken panel iki satır yazıyor: "tek parmak temasta" ve "öteki: X mm" (ör. 86,4 s'de 3,7 mm). Altta mini durum diyagramı (aktif durum ve son geçiş vurgulu) ve 8 küplük tablo. Tepki sırasında kademe renginde tepki etiketi: genel bakışın sol üstünde, yalnız ÇOK SOĞUK'ta altta (uyarı bandının hemen üstünde), çünkü soğuk uyarı pozu ekranın sağ üstüne kalkıyor; uyarı anında kırmızı `/thermal/warning` bandı.
   - Uyarı bandı: Buz 47,0 s, Dondurma 55,7 s, Çorba 92,6 s, Ocak 100,0 s. Uyarı pozu ekranda: yaklaşık 49, 58, 94 ve 102 s.
   - Bırakma: İçecek 65,7 s, Su 73,3 s, Oda 80,9 s, Kahve 87,6 s.
5. **Sonuç, 8,1 s** (105,00–113,07), iki ayrı kart: önce "Bu kayıt · 8/8 doğru · (yerleşim 1, değerlendirme dışı)" (2,70 s, tık sesiyle), sonra "Sonuç: 5 yerleşim · 40 küp · 40 doğru", %100,0 doğru sınıflandırma ve 211,9 s ortalama görev süresi (sim) (5,37 s, kapanış akoru).

Ekrandaki durum, status ve uyarı yazıları kodun ASCII değerlerinden Türkçe karşılıklarına çevrilerek basıldı (`STATE_TR`, `STATUS_TR`, `warning_tr`); ROS'ta yayınlanan değerler değişmedi.
Uyarı pozları kameradan ayna görünüyor: robotun soluna giden soğuk uyarı pozu ekranda sağda, sıcak uyarı pozu ekranda solda. Yön dili v2'deki gibi: uzun tepki etiketleri robot yönü + ekran yönü ("kol robotun SOLUNA (ekranda sağa)"); başlık, tablo ve diyagram kutuları yalnız ekran yönü.

## Okuma hızı
| Kart adımı | Başlangıç | Yeni kelime | Süre | Kelime/s |
| --- | --- | --- | --- | --- |
| Sensör 1: bantlar + kayıttaki eğri | 4,47 s | 30 | 10,03 s | 2,99 |
| Sensör 2: ortama dönüş | 14,50 s | 10 | 3,37 s | 2,97 |
| Sensör 3: gürültü + karar | 17,87 s | 13 | 4,37 s | 2,98 |
| Durum: SEÇ (kart başlığıyla) | 22,23 s | 8 | 2,70 s | 2,96 |
| Durum: YAKLAŞ | 24,93 s | 6 | 2,03 s | 2,95 |
| Durum: DOKUN-ÖLÇ | 26,97 s | 6 | 2,03 s | 2,95 |
| Durum: SINIFLANDIR | 29,00 s | 11 | 3,70 s | 2,97 |
| Durum: TEPKİ: SICAK UYARI | 32,70 s | 9 | 3,03 s | 2,97 |
| Durum: GEÇERSİZ | 35,73 s | 17 | 5,70 s | 2,98 |
| Sonuç: bu kayıt | 105,00 s | 8 | 2,70 s | 2,96 |
| Sonuç: değerlendirme | 107,70 s | 16 | 5,37 s | 2,98 |

Toplam 134 kelime, kartlar 45,03 s; en hızlı adım 2,99 kelime/s. Tablo `compose_video` çıktısının sonunda basılıyor ve sayılan yazılarla birlikte `~/rk6_video_soru1_v4/okuma.json` dosyasına yazılıyor.

Sayım kuralı (Soru 2 kurgusundakiyle aynı): boşlukla ayrılan, içinde harf ya da rakam olan her parça bir kelime; sayı ve birim ayrı sayılır. Sayılan: kart başlığı, bant etiketleri, "parmak ucu", maddeler, grafik başlığı ve "karar" etiketi, diyagramda o adımda vurgulanan kutu (ad + açıklama) ve ok etiketleri, alt yazı, sonuç sayıları ve etiketleri. Sayılmayan: önceki adımdan kalan soluk yazı, diyagramın vurgusuz soluk kutu ve ok etiketleri, grafik eksen sayıları, son karttaki alt künye satırı.

**Bu ölçütün dışında kalan.** Açılış ve tam tur hareketli görüntü. Başlık satırı, tepki etiketi ve uyarı bandı sayılmadı ve hâlâ 3 kelime/s'den hızlı; bunlara dokunulmadı.

### Karttan çıkarılanlar
- Sensör kartı: NTC → 5 V bölücü → 10 bit ADC zinciri, iki parmak ortalamasıyla √2 azalma, oturma kuralı (|dT/dt| < 0,15 °C/s, en az 1,0 s), sınıra 0,5 °C'den yakınsa 2,0 s ortalama, grafik lejandı, konu adları, bant altı notları. "Karar: GEÇERLİ örneklerin 0,5 s ortalaması." cümlesi bu yüzden bir sadeleştirme.
- Durum kartı: adım paragrafları (8. küp, ham okuma, tahmin, oturma süresi, konu adları), beş kademenin beş tepkisi ve eşik satırı (kartta yalnız 50 °C kaldı), GEÇERSİZ adımındaki 160,2 / 172,0 mm ve deneme sırası.
- Sonuç kartı: 5 koşuluk tablo, 8 küp kartı (gerçek / tahmin), kademe sayımı, sim süresi dipnotu ve kaydın kendi sim süresi.

Çıkarılan bilgilerin hepsi `ros2_ws/src/rk6_thermal/README.md` ve `rapor/sonuclar/soru1_*` dosyalarında duruyor.

## Sayılar ve kaynakları
| Ekranda | Değer | Kaynak |
| --- | --- | --- |
| Açılış yazısı ve sonuç başlığı | 5 yerleşim · 40 küp · 40 doğru | `rapor/sonuclar/soru1_ozet.md` 3. satır (koşu sayısı 5, toplam nesne 40, doğru 40); `compose_video` her çalışmada dosyadan okuyor |
| Sonuç kartı | %100,0 · 211,9 s (sim) | aynı dosya, 3. satır (100.0 %) ve 5. satır ("Ortalama gorev suresi: simulasyon 211.9 s") |
| "Bu kayıt" kartı | 8/8 doğru, yerleşim 1 | `~/rk6_video_soru1_v4_results/soru1_kosu_video.json` `ozet` (`dogru` 8, `nesne_sayisi` 8, `yerlesim`) |
| Açılış başlığında "85 °C'lik küp" | 85 | aynı JSON, ocak `gercek_C`; `config/yerlesimler/yerlesim_1.yaml` ile aynı |
| Karar satırı, başlık satırı, tablo "Karar" sütunu | −18,0 / −6,0 / 8,1 / 20,0 / 26,0 / 40,0 / 60,0 / 85,1 °C | bu kaydın `/thermal_pick/event` `decision` olayı `temp` (temas kaybı düzeltilmiş tahmin): −17,964 / −5,994 / 8,060 / 19,990 / 26,014 / 39,997 / 60,039 / 85,057. JSON `tahmin_C` ile aynı; gerçek sıcaklıklar −18 / −6 / 8 / 20 / 26 / 40 / 60 / 85 °C |
| Panelde canlı sıcaklık | ör. 42,7 °C (0 s), 82,7 °C (1 s), −4,7 °C (54 s), 58,6 °C (92 s) | bu kaydın `/gripper_temperature` mesajları (ham, iki parmak ortalaması) |
| GEÇERLİ/GEÇERSİZ, TEMAS/YAKIN ALAN/NESNE YOK, mesafe | kayıt | `/gripper_tip/state` (`valid`, `status`, parmak uzaklıkları ve temas bayrakları); `/gripper_temperature/valid` ve `/status` ayrıca kaydedildi |
| Aktif durum | kayıt | `/thermal/state` (43 kayıt; HATA 0, GEÇERSİZ 0) |
| Uyarı bandı | ör. "ÇOK SICAK · Ocak 85,1 °C ≥ 50 °C · el çekildi" | `/thermal/warning` metni (4 uyarı), sayılar metinden |
| Durum kartı, SINIFLANDIR | 85,1 °C ≥ 50 °C → ÇOK SICAK | JSON ocak `tahmin_C` 85,057; eşik `level_edges_c` [0, 15, 30, 50] |
| Durum kartı, GEÇERSİZ | 218 örneğin hepsi GEÇERSİZ | `rapor/sonuclar/soru1_gecersiz_testi.json`, `bos_yer` satırı: `n_gecersiz` 218 (iki denemede 109 + 109), `n_gecerli` 0 |
| Durum kartı | hareket hatası (5 durumdan) | `state_machine.GECISLER` içinde HATA'ya giden geçiş sayısı |
| Sensör kartı | 0–1,5 mm, 1,5–20 mm, ≥ 20 mm | `config/sicaklik_kademeleri.yaml` `contact_distance` 0.0015, `near_range` 0.02 |
| Sensör kartı | σ = 0,5 LSB | `virtual_thermometer` parametresi `noise_lsb` (varsayılan 0.5; launch'ta değiştirilmiyor) |
| Sensör kartı | 0,5 s ortalama | `sicaklik_kademeleri.yaml` `avg_window_s` 0.5 |
| Sensör kartı | τ = 4 s | `thermal_model.ThermalParams.tau_ambient` varsayılanı 4.0 (launch'ta değiştirilmiyor) |
| Tepki etiketleri | 1,0× / 1,6× / 2,0× | `level_speed` [1,0; 1,0; 1,0; 1,6; 2,0]; taşıma etiketinde `carry` olayının `speed` değeri |
| 3× hız | seçim | tur 190,60 s (sim) → 63,57 s video; `okuma.json` `tur_hizi` 3.0, toplam süre koruması devreye girmedi |
| gerçek hız, 4,47 s | | açılış penceresi kayıttaki temas ve uyarı anlarından (temas +0,02 s … uyarı +1,3 s) |

Sim süresi notu (ekranda yok). Bu kaydın görev süresi 190,44 s sim / 843,57 s duvar (oran 0,226); aynı yerleşimin değerlendirme koşusu 214,56 s sim / 255,63 s duvar (oran 0,839; `soru1_ozet.md` koşu 1). Neden v2'de bulundu (arşiv tablosu, madde 4): kodun bir kısmı duvar saatiyle geçer, simülasyon o sırada gerçekleşen oranla ilerler. Yeni sayılarla durum süreleri (`gecisler`, değerlendirme → video): YAKLAŞ 89,8 → 75,1 s, TEPKİ: TAŞI 52,0 → 44,5 s; DOKUN-ÖLÇ 14,4 → 15,1 s; uyarı tepkileri 28,8 → 28,0 s (soğuk) ve 22,1 → 21,2 s (sıcak). v2 kartındaki dipnot kalktığı için bu fark artık yalnız bu notta açıklanıyor.

## Ses
Müzik yok. Sesler numpy ile sentezlendi (`mix_audio`, v2 ile aynı dosya); indirme, lisans ya da ücret yok.

| Olay | Ses | Videoda |
| --- | --- | --- |
| Parmaklar küpe değdi (her `touch` sonrası ilk gerçek temas) | nötr kısa tık | 9 kez |
| Karar | kademeye göre ton (çok soğuk 1320, soğuk 1046,5, ılık 784, sıcak 587,3, çok sıcak 440 Hz) | 9 kez |
| `/thermal/warning` (çok soğuk / çok sıcak) | çift uyarı bipi (soğukta 1320 Hz, sıcakta 660 Hz) | 5 kez (açılış + 4) |
| Küp bölgeye bırakıldı | perdesi düşen tok ses | 4 kez |
| Kartta yeni adım, "Bu kayıt" kartı | kısık arayüz tıkı | 10 kez (sensör 3 + durum 6 + "Bu kayıt" 1) |
| Son kart (değerlendirme özeti) | do-mi-sol kapanış akoru | 1 kez |

38 işaret. Tepe −4,4 dBFS, ortalama −29,3 dB (ffmpeg volumedetect, teslim dosyasında; sınır −3). `mix_audio` çıktısında wav tepe değeri −4,1 dBFS.

## Nasıl üretildi
Ekran kaydı yok. Genel bakış kamerası, bilek kamerası, sensör ve durum konuları simülasyon zamanıyla kaydedildi (`demo_recorder`), `compose_video` kareleri üretti, `mix_audio` sesi, Windows'taki FFmpeg kodladı.

Kayıt: `ROS_DOMAIN_ID=91`, `GZ_PARTITION=rk6_a1`, derleme `~/rt_final_ws`, 2026-12-14 07:00–07:15. 880 s duvar saati sürdü; "end" olayı 871. saniyede, launch çıkış kodu 0. 8/8 doğru; hareket, alma ve bırakma hatası 0, geçersiz ölçüm 0. Kayıt logunda "zaman asimi" 0, "out of limits" 0, "Traceback" 0. Görev 190,44 s sim / 843,57 s duvar (oran 0,226; video dünyası 0,4× ayarlı, kameralar açıkken gerçekleşen hız bu). 3005 genel bakış karesi (15,2 Hz, en büyük boşluk 0,066 s) ve 2004 bilek karesi (10,1 Hz, en büyük boşluk 0,100 s); `log.jsonl` 31 982 satır. Gürültü tohumu 7. Kayıt sırasında yanında yalnız dinleyen bir ölçüm düğümü de çalışıyordu (launch'ın parçası değil; sonuç dosyalarını etkilemez). Kayıt logu: `~/rk6_results/soru1_v4/video_kayit`.

```bash
ros2 launch rk6_thermal thermal_record.launch.py out_dir:=$HOME/rk6_video_raw_soru1_v4 \
    results_dir:=$HOME/rk6_video_soru1_v4_results noise_seed:=7      # gui kapalı; "end" olayından sonra Ctrl+C
R="<final_projesi>/rapor/sonuclar"          # yolda boşluk var, tırnak gerekli
python3 -m rk6_thermal.compose_video --raw ~/rk6_video_raw_soru1_v4 --out ~/rk6_video_soru1_v4 \
    --results ~/rk6_video_soru1_v4_results/soru1_kosu_video.json --summary "$R/soru1_ozet.md" \
    --invalid-run "$R/soru1_gecersiz_testi.json" --speed 3
python3 -m rk6_thermal.mix_audio --out ~/rk6_video_soru1_v4
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video_soru1_v4\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video_soru1_v4\rk6_audio.wav" -map 0:v -map 1:a -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart -shortest rk6_final_soru1_demo.mp4
```

- `--raw`, `--out` ve `--results` varsayılanları eski v2 klasörlerini gösteriyor (`~/rk6_video_raw_soru1`, `~/rk6_video_soru1`); `mix_audio --out` varsayılanı `~/rk6_video`. Hepsi açıkça verilmeli.
- `--speed 3` turun en düşük hızıdır. `--max-total` (varsayılan 115 s): toplam süre bu sınırı aşacaksa tur hızı 0,1 adımlarla yükseltilir, ekrandaki "N× hız" etiketi gerçek değeri yazar ve UYARI satırı basılır; `--max-total 0` korumayı kapatır. Bu kurguda koruma devreye girmedi: 3× ile toplam 113,07 s, UYARI satırı 0. Pay 1,9 s; görev yaklaşık 196 s sim'i geçen bir kayıtta araç hızı 3,1× yapar.
- `--cards-only`: yalnız kartları `<out>/kartlar/*.png` olarak yazar ve okuma tablosunu basar; `frames/` ve `cues.json`'a dokunmaz.
- Araç `<out>/okuma.json` (kart adımları, kelime, süre, tur hızı) ve `<out>/cues.json` (ses işaretleri) yazar. Kurgu çıktısı: `~/rk6_video_soru1_v4` (3392 kare, `kurgu.log`).
- Rapor sonuçları (`soru1_ozet.md`, `soru1_gecersiz_testi.json`) yenilenirse kurgu yeniden çalıştırılmalı; sonuç kartı ve GEÇERSİZ alt yazısı bu dosyalardan okunuyor.

**Kod özeti notu.** `thermal_pick`'in sonuç dosyalarına yazdığı "kod özeti", `rk6_thermal/rk6_thermal/*.py` dosyalarının hepsini (video araçları dahil, 18 dosya) kapsıyor. v3'te üçü de aynı özette: rapor koşuları (`rapor/sonuclar/soru1_ozet.md` ve 10 koşu JSON'u), video kaydının JSON'u ve depodaki kod `97877287541c`. Kurgu sırasında da `ThermalPick.code_hash()` bu değeri verdi; `compose_video.py` ve `mix_audio.py` kayıttan sonra değişmedi. Eski özetler arşiv bilgisidir: `6bd0b3742960` (özgün rapor koşuları; `rapor/sonuclar/soru1_onceki_6bd0b3742960`), `32881bfe261d`, `bf1740c8ac3f` ve `e4c9e91cd4f7` (v1 ve v2 video araçları), `6d8010a10153` (hız sınırı eklendi), `55e5cc70a963` (kartlar yeniden yazıldı; başarısız ara kayıt). `compose_video.py`, `mix_audio.py` ya da `demo_recorder.py` değişirse özet yine değişir.

## Kontrol (v3)
- `ffprobe` (teslim dosyası): h264 1920×1080 yuv420p 30/1, 3392 kare, aac 48 kHz stereo, 113,07 s.
- `blackdetect` (0,05 s, eşik 0,10): tek aralık, 105,0–107,7 s. Bu "Bu kayıt" kartı: koyu zemin üstünde üç satır yazı; kareye bakıldı, siyah kare değil. Başka aralık yok.
- `freezedetect` (≥ 1,9 s, −60 dB): yalnız 11 kart adımı; süreleri okuma tablosuyla aynı. Açılışta ve turda donma yok.
- Saniyede bir kare çıkarıldı (114 kare) ve hepsine 3×3 sayfalarla bakıldı. Tam boyda bakılanlar: açılış 0 ve 4 s, sensör kartının üç adımı, durum kartının SEÇ, SINIFLANDIR, TEPKİ ve GEÇERSİZ adımları, dört uyarı pozu (49, 58, 94, 102 s), 95 ve 104 s, iki sonuç kartı, tek parmak teması paneli (86,4 s). Taşan, kırpılan ya da üst üste binen yazı görülmedi; Türkçe karakterler doğru.
- Sayılar: karar sıcaklıkları, "Bu kayıt", sonuç kartı ve GEÇERSİZ alt yazısı kaynak dosyalarla karşılaştırıldı; fark yok. Paneldeki canlı sıcaklık 16 anda kayıttaki değerle aynı (açılış 0–4 s; tur 45, 46, 54, 63, 78, 86, 92, 99, 100, 101, 102 s).
- Uyarı pozları: dördü de kadrajın içinde ve tamamlanıyor. HATA durumu kayıtta yok (`/thermal/state` 43 kayıt, HATA 0); mini diyagramda hiç yanmıyor.
- Ses senkronu: uyarı (47,03 s) ve bırakma (65,70 s) işaretlerinin 0,07 s öncesindeki ve 0,03 s sonrasındaki karelere bakıldı: uyarı bandı ve "İçecek: soğuk bölgeye bırakıldı" başlığı önceki karede yok, sonraki karede var. Teslim dosyasının sesinde 38 işaretin 37'sinde seviye işaret anında yükseliyor; kalan işaret t = 0'daki temas tıkı (öncesi yok).
- Kurgu aracı çıktısı: çıkış kodu 0, UYARI satırı 0, tur hızı 3×.
- Kayıttan hemen sonra, rapor koşuları yenilenmeden yapılan deneme kurgusuyla (`~/rk6_video_soru1_v4_deneme`) kare karşılaştırması: 3392 kareden 332'si farklı; hepsi GEÇERSİZ adımında (35,73–41,43 s; 219 → 218) ve son kartta (107,70–113,07 s; 211,6 → 211,9 s).

Bilinen görüntü (düzeltilmedi):
- Kol dik duruşa her geçtiğinde bilekten yukarısı ve gripper genel bakış kadrajının üst kenarından çıkıyor (kamera kaydında da öyle): tur başında, dört uyarı tepkisinin sonunda ve EVE DÖN'de. Yeni kayıtta beş aralık: 41,4–42,9; 49,7–51,6; 58,1–60,0; 94,7–96,7; 102,4–105,0 s; toplam 10,0 s video (30,0 s sim). v2 kaydında aynı ölçümle 9,8 s idi. Düzeltmek yeni kamera pozuyla yeniden kayıt ister.
- Aynı anlarda, iki sıcak uyarının sonunda (94,7–95,4 s ve 102,4–103,1 s) dik duruşa geçen kol sol üstteki sıcak tepki etiketinin arkasından geçiyor. Uyarı pozunun kendisinde etiket kola değmiyor.
- Tepki etiketlerindeki "(1,6×)" ve "(2,0×)" ayar değeridir (`level_speed`). Uzun eklem dönüşlerinde tepe hız sınırı geçerli olduğu için tepkinin toplam süresi bu oranda kısalmıyor (`soru1_ozet.md`, tepki durumunda ortalama süre: ılık 14,2 s, sıcak 10,4 s, çok sıcak 9,8 s).
- Tur bölümündeki yazılar (başlık satırı, tepki etiketi, uyarı bandı) 3 kelime/s'den hızlı.
- Sensör kartının ilk adımında sol alt bölüm 10 s boş (maddeler 2. ve 3. adımda geliyor).
- GEÇERSİZ durumu bu kayıtta hiç yanmıyor (0 geçersiz ölçüm); kartta rapordaki boş hedef testinin sayısıyla anlatılıyor. Boş hedef klibi kaydedilmedi.

v2 notundaki üç madde v3'te kapandı: taşıma sırasında panelin "en yakın: 0,0 mm" yazması (panel artık "tek parmak temasta / öteki: X mm" yazıyor), "daha uzakta yalnız oda sıcaklığı okunur" cümlesi (yerine ortama dönüş cümlesi ve eğrinin dönüşü geldi), okunmayacak kadar hızlı kart adımları ve sayıyı biriminden ayıran satır sonları.

## Arşiv: v2 kurgu notu (`rk6_final_soru1_demo_v2.mp4`)

Bu bölüm v2 videosunun notudur; olduğu gibi saklandı. Sayılar eski ham kayda (`~/rk6_video_raw_soru1`) ve özgün rapor koşularına (kod özeti `6bd0b3742960`) aittir. Buradaki komutlar bugünkü `compose_video` ile v2 videosunu yeniden üretmez (kartlar değişti).

Dosya (o zamanki adı): `rk6_final_soru1_demo.mp4`, şimdi `rk6_final_soru1_demo_v2.mp4` (v2, 2026-12-13, izleyici bulguları sonrası; ilk sürüm 94,1 s `rk6_final_soru1_demo_v1.mp4` olarak duruyor). 106,5 s, 1920×1080, 30 fps, H.264 yuv420p (crf 20) + AAC (`-b:a 160k` ile kodlandı, 48 kHz stereo; iz çoğunlukla sessiz olduğu için ortalama bit hızı düşük görünüyor), `+faststart`. Üretim: 2026-12-13. Eski `rk6_final_demo.mp4` (6 küp, Gazebo eklentisi sürümü) arşiv olarak duruyor, silinmedi.
Yeni yapı: 8 küp (yerleşim YAML), sanal sensör düğümü (`virtual_thermometer`), 12 durumlu durum makinesi (`/thermal/state`), `/thermal/warning`, `/gripper_temperature/valid` ve `/status`.
Yerleşim: **yerleşim 1**. Gerekçe: en sıcak küpü 85 °C (ocak), seçilen açılış "85 °C civarı küp" istiyor; sıcaklar bir yanda, soğuklar öbür yanda dizili, beş kademenin hepsi var (2 çok soğuk, 1 soğuk, 2 ılık, 1 sıcak, 2 çok sıcak).

### Açılış (seçim Mahmut'un)
- **Seçilen, A:** ilk karede parmaklar ocak küpüne (85 °C) değiyor, panel GEÇERLİ · TEMAS. Robot ÇOK SICAK kararı veriyor, bırakıp hızla elini çekiyor, `/thermal/warning` bandı çıkıyor. Büyük yazı: "5 yerleşim · 40 küp · 40 doğru". Gerçek hız, 4,2 s. İlk kare temastan 0,02 s sonra (panel GEÇERLİ · TEMAS), temas tıkı ilk karede. Tablo yalnız ocak satırını gösteriyor (sonuç baştan görünmesin). Ocak, açı sırasında 8. küp olduğu için açılış kaydın sonundan kesildi.
- Elenen, B: "iki zıt tepki" (bölünmüş ekran, −18 °C / 85 °C).
- Elenen, C: "durum makinesi önde".

### Kurgu
1. **Açılış, gerçek hız, 4,2 s:** yukarıdaki A (sim 169,97 → 174,16 s; temas 169,95, karar 171,30, uyarı 172,86).
2. **Sensör kartı, 14 s (3 adım: 4 / 4,5 / 5,5 s; yoğun 3. madde en uzun):** solda algılama bantları (0–1,5 mm TEMAS → GEÇERLİ; 1,5–20 mm YAKIN ALAN → GEÇERSİZ; ≥ 20 mm NESNE YOK → GEÇERSİZ), adımlar: algılama mesafesi, gürültü modeli (ADC'ye Gauss, σ = 0,5 LSB), karar için ölçüm (0,5 s kayan ortalama, oturma, sınır bandı). Sağda bu kayıttan ocak küpüne yaklaşma ve dokunma eğrisi (12,3 s sim), arka planı `status`'a göre boyalı (yeşil TEMAS, sarı YAKIN ALAN). Soldaki gri kutunun içinde "parmak ucu" yazıyor.
3. **Durum makinesi kartı, 20 s (ocak yolu 5 adım × 3 s + GEÇERSİZ yolu 5 s):** 12 durumun diyagramı PIL ile çizildi (`state_machine.GECISLER`'den; `check_sm_edges` çizimin tabloyla tutarlı olduğunu denetliyor). Ocak küpünün yolu adım adım vurgulu: SEÇ → YAKLAŞ → DOKUN-ÖLÇ → SINIFLANDIR → TEPKİ: SICAK UYARI; sağda o adımın kayıttaki sayıları. Son adım GEÇERSİZ yolu: DOKUN-ÖLÇ → ölçüm geçersiz → GEÇERSİZ → tekrar dene (YAKLAŞ) / atla (SEÇ) okları birlikte vurgulu; sayılar rapordaki ayrı boş hedef testinden (`soru1_gecersiz_testi.json`), kartta "Rapordaki ayrı test" ve "Bu video kaydında GEÇERSİZ'e hiç girilmedi (0 geçersiz ölçüm)" diye açıkça ayrılıyor. Altta beş kademenin beş tepkisi. Sadeleştirme: HATA'ya giden 5 "hareket hatası" oku çizilmedi, kartta yazıyla belirtildi.
4. **Tam tur, 3× hız (ekranda "3× hız"), 59,8 s:** sim 6,62 → 185,83 s. Sol üstte Gazebo genel bakış, sağ üstte bilek kamerası. Panel: canlı ham sıcaklık (`/gripper_temperature`), GEÇERLİ/GEÇERSİZ çipi + status (TEMAS / YAKIN ALAN + en yakın parmak mesafesi / NESNE YOK), kademe çubuğu, karar satırı ("Karar (düzeltilmiş): …"), son 15 s grafiği (geçerli bölgeler yeşil). Altta mini durum diyagramı (aktif durum ve son geçiş vurgulu) ve 8 küplük tablo. Tepki sırasında kademe renginde tepki etiketi: genel bakışın sol üstünde, yalnız ÇOK SOĞUK'ta altta (uyarı bandının hemen üstünde), çünkü soğuk uyarı pozu ekranın sağ üstüne kalkıyor; uyarı anında kırmızı `/thermal/warning` bandı (video zamanında 2,5 s).
5. **Sonuç kartı, 8,5 s, iki adımda:** önce 3,5 s yalnız 5 koşu tablosu (`soru1_ozet.md`), toplam 40/40 · %100,0 · ort. 203,7 s (kapanış akoru); sonra 5 s boyunca altta "Bu video kaydı (yerleşim 1, değerlendirmeye dahil değil): 8/8 doğru · görev süresi 178,8 s (sim)", 8 küp kartı (gerçek, tahmin, kademe, doğru), sağda kademe sayımı ve sim süresi farkını açıklayan tek cümlelik dipnot (tık sesiyle açılır).

Ekrandaki durum, status ve uyarı yazıları kodun ASCII değerlerinden Türkçe karşılıklarına çevrilerek basıldı (`STATE_TR`, `STATUS_TR`, `warning_tr`); ROS'ta yayınlanan değerler değişmedi.
Uyarı pozları kameradan ayna görünüyor: robotun soluna giden soğuk uyarı pozu ekranda sağda, sıcak uyarı pozu ekranda solda. Yön dili (v2'de birleştirildi): uzun tepki etiketleri robot yönü + ekran yönü ("kol robotun SOLUNA (ekranda sağa)"); başlık, tablo ve diyagram kutuları yalnız ekran yönü ("uyarı pozu ekranda sağda", "uyarı (ekranda sağ)", "bırak, uyarı: ekranda sağ"). Robot yönü hiçbir yerde "ekranda" karşılığı olmadan geçmiyor. Uyarı pozunun kendisi kadrajda (ham karelerde kontrol edildi). Kol dik duruşa her geçtiğinde bilekten yukarısı ve gripper genel bakış kadrajının üst kenarından çıkıyor (kamera kaydında da öyle): tur başında, dört uyarı tepkisinin (iki soğuk, iki sıcak) sonunda ve EVE DÖN'de. Teslim videosunda beş aralık (yaklaşık 38,2–39,6; 45,2–47,2; 52,8–54,8; 88,7–90,6; 95,4–97,9 s), her biri 1,4–2,6 s, toplam yaklaşık 10 s; uyarı durumlarının içinde kalan kısım durumun son ~2 s'si (sim). Kırpma bunu kötüleştirdiği için genel bakış tam kadraj kullanıldı.

### Sayılar ve kaynakları
| Ekranda | Değer | Kaynak |
| --- | --- | --- |
| Açılış ve sonuç başlığı | 5 yerleşim · 40 küp · 40 doğru | `rapor/sonuclar/soru1_ozet.md` 3. satır (koşu sayısı 5, toplam nesne 40, doğru 40); `compose_video` her çalışmada dosyadan okuyor |
| 5 koşu tablosu | 8/8 ×5, %100,0, 205,5 / 203,2 / 203,5 / 204,4 / 201,6 s, ort. 203,7 s | aynı dosyanın koşu tablosu ("Sure sim [s]" sütunu, 1 ondalığa yuvarlı) ve "Ortalama gorev suresi" satırı |
| Bu kaydın sonucu | 8/8, 178,8 s (sim) | `~/rk6_video_soru1_results/soru1_kosu_video.json` `ozet` (`dogru`, `nesne_sayisi`, `sure_sim_s`) |
| Küp kartları: gerçek / tahmin / kademe | ör. ocak 85 °C / 85,0 °C / ÇOK SICAK | aynı JSON `nesneler` (`gercek_C`, `tahmin_C`, `karar_sinif`, `dogru`); gerçek sıcaklıklar `config/yerlesimler/yerlesim_1.yaml` ile aynı |
| Açılışta "85 °C'lik küp" | 85 | aynı JSON, ocak `gercek_C` |
| Panelde canlı sıcaklık | ör. 79,8 °C | bu kaydın `/gripper_temperature` mesajları (ham, iki parmak ortalaması) |
| Karar satırı, tablo "Karar" sütunu | ör. 85,0 °C, −17,9 °C | bu kaydın `/thermal_pick/event` `decision` olayı `temp` (temas kaybı düzeltilmiş tahmin) |
| GEÇERLİ/GEÇERSİZ, TEMAS/YAKIN ALAN/NESNE YOK, mesafe | kayıt | `/gripper_tip/state` (`valid`, `status`, parmak uzaklıkları); `/gripper_temperature/valid` ve `/status` ayrıca kaydedildi |
| Aktif durum | kayıt | `/thermal/state` (44 kayıt) |
| Uyarı bandı | ör. "ÇOK SICAK · Ocak 85,0 °C ≥ 50 °C · el çekildi" | `/thermal/warning` metni (4 uyarı), sayılar metinden |
| 0–1,5 mm, 20 mm | 1,5 / 20 | `config/sicaklik_kademeleri.yaml` `contact_distance` 0.0015, `near_range` 0.02 |
| σ = 0,5 LSB | 0,5 | `virtual_thermometer` ve `thermal_monitor` parametresi `noise_lsb` (varsayılan 0.5; launch'ta değiştirilmiyor, `ntc_5v.yaml`'da yok) |
| 0,5 s pencere, 0,15 °C/s, 1,0 s, 0,5 °C bant, 2,0 s | | `sicaklik_kademeleri.yaml` `avg_window_s`, `settle_rate`, `touch_min_s`, `hysteresis_c`, `edge_window_s` |
| Eşikler 0 / 15 / 30 / 50 °C | | `start` olayındaki `edges` (= `level_edges_c`) |
| 1,0× / 1,6× / 2,0× | | `level_speed`; taşıma etiketinde `carry` olayının `speed` değeri |
| Durum kartı: ham 82,59 °C, tahmin 85,02 °C, oturma 1,35 s, 8. küp | | `soru1_kosu_video.json` ocak satırı (`temas_C`, `tahmin_C`, `oturma_s`); sıra `touch` olayının `i` değeri |
| Bu kayıtta kademeler: 2/1/2/1/2 küp | | aynı JSON `karar_sinif` sayımı |
| 3× hız | seçim | tur 179,2 s (sim) → 59,8 s video; toplam süre 75–120 s hedefine göre |
| 4,2 s gerçek hız | | açılış penceresi kayıttaki temas ve uyarı anlarından (temas +0,02 s … uyarı +1,3 s) |
| Sonuç kartı dipnotu (v2, tek cümle): gerçekleşen hız 0,83× / 0,21× | 205,51 / 248,35 ve 178,75 / 848,88 | yerleşim 1 değerlendirme koşusu: `soru1_ozet.md` koşu 1 satırı ("Sure sim", "Sure duvar"); video kaydı: `soru1_kosu_video.json` `ozet.sure_sim_s` / `sure_duvar_s`. `compose_video` her çalışmada hesaplıyor. Kanıtlar (durum süreleri, gripper beklemesi) ekranda değil, aşağıda "v2" bölümünde |
| GEÇERSİZ adımı: 160,2 ve 172,0 mm; 2 denemede 219 örnek GEÇERSİZ, 0 GEÇERLİ; deneme 1 → tekrar dene, deneme 2 → atla; 1/1 | | `rapor/sonuclar/soru1_gecersiz_testi.json`: `bos_yer` satırı (`temas_mm`, `denemeler`, `n_gecersiz`, `n_gecerli`), `gecisler` (GECERSIZ'den çıkan olaylar), `ozet` (`gecersiz_tespit` / `bos_hedef_sayisi`); ≥ 20 mm `near_range` |
| GEÇERSİZ adımı: "0 geçersiz ölçüm", "8 küpün hepsi" | 0 / 8 | `soru1_kosu_video.json` `ozet.gecersiz_olcum`, `nesne_sayisi` |
| (v1'de vardı, v2'de kaldırıldı) "0,4× gerçek zaman ayarı" | 0,4 | `layout.world_sdf` video dünyası `real_time_factor`; ayar sim süresi farkını açıklamadığı için dipnottan çıktı |

### Ses
Müzik yok. Sesler numpy ile sentezlendi (`mix_audio`); indirme, lisans ya da ücret yok.

| Olay | Ses | Videoda |
| --- | --- | --- |
| Parmaklar küpe değdi (her `touch` sonrası ilk gerçek temas) | nötr kısa tık | 9 kez |
| Karar | kademeye göre ton (çok soğuk 1320, soğuk 1046,5, ılık 784, sıcak 587,3, çok sıcak 440 Hz) | 9 kez |
| `/thermal/warning` (çok soğuk / çok sıcak) | çift uyarı bipi (soğukta 1320 Hz, sıcakta 660 Hz) | 5 kez (açılış + 4) |
| Küp bölgeye bırakıldı | perdesi düşen tok ses | 4 kez |
| Açıklama kartında yeni adım, sonuç kartının ikinci adımı | kısık arayüz tıkı | 10 kez (sensör 3 + durum 6 + sonuç 1) |
| Sonuç kartı | do-mi-sol kapanış akoru | 1 kez |

Tık sesi ilk denemede 31 kezdi (taşıma sırasında temas bilgisinin titremesi); yalnız her dokunuşun ilk temasına bağlandı. v2: tepe −4,4 dBFS (ffmpeg volumedetect, son kodlamada ölçüldü; sınır −3), ortalama −29,0 dB.

### Nasıl üretildi
Ekran kaydı yok. Karar, sensör ve haritalama kodu değişmedi; yalnız video araçları güncellendi:
- `demo_recorder`: `/thermal/state` (TRANSIENT_LOCAL), `/thermal/warning`, `/gripper_temperature/valid` ve `/status` (değiştiğinde) kaydediliyor; `temp` kaydına `variance`, `tip` kaydına `valid`/`status` eklendi.
- `thermal_record.launch.py`: varsayılan yerleşim `yerlesim_1`; `results_dir` ve `noise_seed` argümanları.
- `compose_video`: 8 küp ve yeni yapı için baştan yazıldı (yukarıdaki kurgu).
- `mix_audio`: `uyari` işareti (çift bip) eklendi.

İzolasyon `ROS_DOMAIN_ID=31`, `GZ_PARTITION=rk6_v1`; derleme `~/rt_final_ws`. Kayıt 884 s duvar saati sürdü. Video dünyası 0,4× gerçek zaman ayarlı, ama kameralar açıkken gerçekleşen hız yaklaşık 0,21× (görev 178,8 s sim / 848,9 s duvar). Değerlendirme koşularında görev 203,7 s sim / 251,3 s duvar. Videodaki görev süresinin değerlendirmedekinden kısa olmasının nedeni v2'de incelendi (aşağıda "v2: izleyici bulguları", madde 4); sonuç kartının dipnotu artık nedeni yazıyor. 2843 genel bakış (15,2 Hz, en büyük boşluk 0,066 s) ve 1895 bilek karesi. Gürültü tohumu 7.

```bash
ros2 launch rk6_thermal thermal_record.launch.py out_dir:=$HOME/rk6_video_raw_soru1 \
    results_dir:=$HOME/rk6_video_soru1_results noise_seed:=7          # gui kapalı; "end" olayında kapatıldı
R="<final_projesi>/rapor/sonuclar"          # yolda boşluk var, tırnak gerekli
python3 -m rk6_thermal.compose_video --raw ~/rk6_video_raw_soru1 --out ~/rk6_video_soru1 \
    --results ~/rk6_video_soru1_results/soru1_kosu_video.json --summary "$R/soru1_ozet.md" \
    --invalid-run "$R/soru1_gecersiz_testi.json" --speed 3
python3 -m rk6_thermal.mix_audio --out ~/rk6_video_soru1
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video_soru1\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_video_soru1\rk6_audio.wav" -map 0:v -map 1:a -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart -shortest rk6_final_soru1_demo.mp4
```

**Kod özeti notu.** `thermal_pick`'in sonuç dosyalarına yazdığı "kod özeti", `rk6_thermal/*.py` dosyalarının hepsini (video araçları dahil) kapsıyor. Video araçları değiştiği için özet değişti: raporun 5 koşusunda `6bd0b3742960`, video kaydının JSON'unda `32881bfe261d` (kayıt bittiğinde araçların o anki hâli), v1 araçlarıyla `bf1740c8ac3f`, v2 araçlarıyla (`compose_video` güncellendi) `e4c9e91cd4f7`. Yalnız `demo_recorder.py`, `compose_video.py` ve `mix_audio.py` git'teki (`a95e3c0` commit'indeki) hâlleriyle değiştirilip hesaplanınca yine `6bd0b3742960` çıkıyor, yani karar ve sensör kodu raporla aynı.

### Kontrol (v1, 94,1 s)
- `ffprobe`: h264 1920×1080 yuv420p 30/1, aac 48 kHz stereo; 94,07 s.
- Ses senkronu: `cues.json`'dan bir `uyari` (28,57 s: buz uyarı bandı ekranda) ve bir `birak` (45,57 s: "İçecek: soğuk bölgeye bırakıldı") anının karesi kontrol edildi.
- `blackdetect`: siyah kare yok.
- Saniyede bir kare çıkarılıp açılış, sensör ve durum kartları, tur boyunca beş tepki ve sonuç kartı incelendi. Düzeltilenler: karar çipi panelin sağından taşıyordu; "YAKIN ALAN · mm" yazısı taşıyordu (mesafe ayrı satıra alındı); diyagramda kısa okların etiketleri kırpılıyordu; açılış yazısı robotu örtüyordu (alta alındı); ilk kare temastan 0,05 s önceydi ve GEÇERSİZ gösteriyordu (temastan sonraya alındı); "en yakın parmak … mm" yazısı sağdan taşıyordu (kısaltıldı).
- Eski bölümlerdeki `compose_video` komutları artık bu hâliyle çalışmaz: `--summary` zorunlu, `thermal_record` varsayılan yerleşimi `yerlesim_1`. Eski 6 küplü videoyu yeniden üretmek için git geçmişindeki `compose_video` gerekir.
- Yukarıdaki maddeler v1 içindir; v2 kontrolü aşağıda.

### v2: izleyici bulguları ve yapılanlar (2026-12-13)
Bağımsız izleyici v1'de 5 önemli, 5 küçük bulgu verdi. Yeniden kayıt alınmadı; aynı ham kayıt (`~/rk6_video_raw_soru1`) yeniden kurgulandı. Değişen tek dosya `compose_video.py` (karar, sensör ve haritalama kodu değişmedi). v1 dosyası `rk6_final_soru1_demo_v1.mp4` olarak saklandı.

| # | Bulgu | Ne yapıldı |
| --- | --- | --- |
| 1 | Çok soğuk uyarı pozu tepki etiketinin altında kalıyor, kol kadrajdan çıkıyor | Ham genel bakış karelerinde Buz ve Dondurma'nın TEPKİ: SOĞUK UYARI aralığı 12'şer karede incelendi: poz (gripper sağ üstte) kadrajın içinde, yalnız etiket örtüyordu. ÇOK SOĞUK etiketi alta (y 652–700, uyarı bandının üstü) taşındı; poz artık tam görünüyor (v2 44,7 s karesi). Kol dik duruşa her geçtiğinde (tur başı, dört uyarı tepkisinin sonu, EVE DÖN; beş aralık, toplam yaklaşık 10 s video) kadrajın üstünden çıkıyor; bu kamera kaydında var, düzeltmek yeni kamera pozuyla yeniden kayıt gerektirdiği için bırakıldı. |
| 2 | Eksi iki basamaklı sıcaklıkta "°C" GEÇERLİ rozetine değiyor | Büyük sıcaklık yazısının boyutu kayıttaki en geniş değere (en düşük / en yüksek okuma) göre bir kez seçiliyor (en çok 392 px; titreme yok). Rozet sabit yerde, aradaki boşluk ≥ 14 px. |
| 3 | Açıklama kartları okunamayacak kadar kısa | Sensör kartı 9,6 → 14 s (4 / 4,5 / 5,5 s), durum makinesi adımları 1,9 → 3 s. |
| 4 | Aynı yerleşimde iki farklı sim süresi (205,5 / 178,8 s), dipnottaki "0,4×" farkı açıklamıyor | Neden bulundu: kodun bir kısmı duvar saatiyle geçer (IK hesabı; `manipulator.gripper()` her gripper hareketinden sonra `time.sleep(0.5)`; action gidiş-dönüşü), simülasyon o sırada gerçekleşen gerçek zaman oranıyla ilerler. Oran yerleşim 1 değerlendirmesinde 205,51 / 248,35 = 0,83, video kaydında 178,75 / 848,88 = 0,21. Durum sürelerinde (`gecisler`) fark IK'lı durumlarda toplanıyor: YAKLAŞ 88,1 → 73,4 s, TEPKİ: TAŞI 52,3 → 44,4 s; DOKUN-ÖLÇ (sim saatiyle bekleyen) yalnız 15,3 → 14,3 s. Hiç hareket içermeyen SINIFLANDIR 0,39 → 0,12 s (oran ~3,2; hız oranı ~3,9). Ekrandaki dipnot tek cümle (iki hız, her çalışmada dosyalardan hesaplanır); bu kanıtlar yalnız bu notta. "0,4× gerçek zaman ayarı" ifadesi kaldırıldı. |
| 5 | GEÇERSİZ durumu videoda hiç yanmıyor | Durum kartına 5 s'lik GEÇERSİZ adımı eklendi (üç ok birlikte vurgulu), sayılar rapordaki boş hedef testinden. Kartta bunun ayrı test olduğu ve bu kayıtta GEÇERSİZ'e girilmediği yazıyor. Boş hedef klibi kaydedilmedi (ayrı bir Gazebo kaydı gerekirdi). |
| 6 | Sol/sağ ifadeleri karışık | Yön dili birleştirildi (yukarıdaki "Yön dili" paragrafı). Tablo sütunları ölçülerek kaydırıldı ("uyarı (ekranda sağ)" sığıyor). |
| 7 | "Parmaklar küpün iki yanında" başlığı panelden önce geliyor | Başlık `near` olayından sonra `/gripper_tip/state` status'u YAKIN_ALAN olana kadar "parmaklar küpün iki yanına iniyor (henüz algılama alanı dışında)" diyor; geçiş panelle aynı karede (Su, 5 fps ile kontrol). |
| 8 | Sonuç kartı 9,8 s sessiz ve donuk | Kart iki adımda (3,5 + 5 s), ikinci adım tık sesiyle; toplam 8,5 s. |
| 9 | "parmak ucu" etiketi alt satıra yapışık | Etiket gri kutunun içine alındı, "Durum konusu" satırı 8 px aşağı indi. |
| 10 | Açılış yazısı alt üçte biri kapatıyor | Yazı 64 → 52 punto, kutu yarı saydam (alfa 140), uyarı bandının (716) üstünde bitiyor; küpler ve bölgeler kutunun arkasından görünüyor. Seçilen açılış A ve metni değişmedi. Ocak dokunuşunun üç kez görünmesi (açılış, durum kartı, tur sonu) kabul edildi; turun hızı baştan sona 3× kaldı. |

Süreler (v2): açılış 4,2 s · sensör kartı 14 s · durum kartı 20 s · tam tur 59,8 s · sonuç kartı 8,5 s · toplam 106,5 s.

#### v2 kontrol
- `ffprobe`: h264 1920×1080 yuv420p 30/1, aac 48 kHz stereo; 106,47 s. `blackdetect`: siyah kare yok. Tepe −4,4 dBFS, ortalama −29,0 dB.
- `freezedetect` (≥ 3 s): yalnız kartlar (sensör 4 / 4,5 / 5,5 s, durum 5 × 3 + 5 s, sonuç 3,5 + 4,8 s).
- Saniyede bir kare çıkarıldı (106 kare); 3×3 sayfalarla açılış, iki kart, turun dokuz anı ve sonuç kartının iki adımı incelendi. Tam çözünürlükte: açılış 3,3 s (yazı kutusu, uyarı bandı ve kol birlikte), GEÇERSİZ adımı, sonuç kartı iki adım, Buz uyarı pozu, eksi sıcaklık + rozet kırpıntısı, 8 küplük tablo (Dondurma kalın satırdayken ve tur sonunda). Bulunup düzeltilen: GEÇERSİZ adım metni not satırına taşıyordu (kısaltıldı), sıcak uyarı kutusunun açıklaması kutudan taşıyordu ("çekil, uyarı: ekranda sol"), "uyarı (ekranda sağ)" panel sınırını aşıyordu ve kalın "Dondurma" karar sütununa değiyordu (sütunlar ölçülerek yeniden yerleşti).
- Ses senkronu: `cues.json`'dan uyarı (43,47 s: Buz uyarı bandı ekranda) ve bırakma (60,47 s: "İçecek: soğuk bölgeye bırakıldı") anlarının kareleri kontrol edildi.
- Bilinen görüntü: taşıma sırasında (TEPKİ: TAŞI) panel kısa sürelerle "GEÇERSİZ · YAKIN ALAN · en yakın: 0,0 mm" gösteriyor (İçecek ~58,4–59,0 s, Su ~66,2–66,5 s, Oda ~73,6 s; Kahve taşınırken de). Panel yalnız en yakın parmağı yazıyor; o anlarda bir parmak temasta (0,0 mm), öteki 1,5–4,3 mm uzakta (ham kayıt `log.jsonl`, 57 örnek). Geçerlilik iki parmağın da temasını ister, bu yüzden GEÇERSİZ doğru. Hepsi karardan sonra; sonuç etkilenmiyor.
- Bilinen görüntü: sensör kartındaki "daha uzakta yalnız oda sıcaklığı okunur" cümlesi denge durumunu anlatır. Sıcak ya da soğuk bir küpten ayrıldıktan sonra okuma oda sıcaklığına τ_ortam = 4 s ile döner (`thermal_model.py`, `tau_ambient`); bu yüzden panel NESNE YOK derken bir süre küpten kalan değeri gösterir (ör. 2,5 s'de 71,9 °C, 93,5 s'de 71,3 °C).
- Düzeltilmeyen gözlemler (2026-12-13 son denetimi; düzeltmek `compose_video.py`'yi değiştirip yeniden kurgu ister): GEÇERSİZ adımı (5 s) ve sonuç kartının ikinci adımı (4,8 s) duraklatmadan okunmuyor; kart metinlerinde satır sonu yer yer sayıyı biriminden ayırıyor.

---

# Soru 2 demo videosu (haritalama): kurgu notu

Dosya: `rk6_final_soru2_demo.mp4` (v7, 2026-12-24). 116,6 s, 1920×1080, 30 fps, H.264 yuv420p (crf 20) + AAC (`-b:a 160k` ile kodlandı, 48 kHz stereo; ölçülen ortalama yaklaşık 119 kb/s), `+faststart`. Konu: diferansiyel robot, kendi yazdığımız log-odds doluluk ızgarası (`rk6_mapping`), otomatik keşif (bonus), temizlenmeyen sınırın başka bakış noktasından yeniden denenmesi, harita kaydı ve gerçek planla karşılaştırma.
Arşiv: `rk6_final_soru2_demo_v6.mp4` (v6, 116,6 s; v7'den tek farkı sonuç kartının son satırı), `rk6_final_soru2_demo_v5.mp4` (v5, 115,6 s; v6'dan tek farkı sonuç kartının son satırı), `rk6_final_soru2_demo_v4.mp4` (v4, 114,3 s; v5'ten tek farkı sonuç kartındaki karşılaştırma satırı), `rk6_final_soru2_demo_v3.mp4` (v3, 103,7 s; notu aşağıda "Arşiv: v3" başlığında), `rk6_final_soru2_demo_v2.mp4` (v2, rapor koşusu k5 ile ayrı bir video koşusu; notu "Arşiv: v2" başlığında), `rk6_final_soru2_demo_v1.mp4` (v1).

**v7'de ne değişti (2026-12-24).** Turu Mahmut klavyeyle sürdü; sonuç kartındaki satır "Keşif kapalı, elle sürülen turda duvar IoU: 0,883" oldu (kaynak `soru2_elle_metrikler.csv`). Başka değişiklik yok. Kareler `~/rk6_q2_video_k7_v7`.

**v6'da ne değişti (2026-12-23).** Sonuç kartındaki "Elle sürüş haritası henüz yok." satırı bayatladı; yerine "Keşif kapalı, komutla sürülen turda duvar IoU: 0,882" geldi (kaynak `soru2_elle_metrikler.csv`). "Elle sürüş" denmedi, çünkü turu bir insan değil, panele komut gönderen betik sürdü. Kart 3 kelime uzadı (43 → 46 kelime, 14,4 → 15,4 s), toplam 116,6 s. Kareler `~/rk6_q2_video_k7_v6`.

**v5'te ne değişti (2026-12-14 13:00).** Mahmut'un geri bildirimi: izleyen için "önceki koşu" diye bir şey yok; ya neyin farklı yapıldığı yazılsın ya da satır hiç olmasın. Sonuç kartındaki "(önceki koşu: 117)" kaldırıldı; yerine ayrı bir satır geldi: "Başka bakış noktasından yeniden deneme olmadan: 117". 117, yeniden denemenin olmadığı k5 koşusunun haritasından (`soru2_k5/soru2_harita.yaml`). Kart 4 kelime uzadı (39 → 43 kelime, 13,0 → 14,4 s); toplam 115,6 s oldu, 115 s hedefi 0,6 s aşıldı (bilerek: açıklık öncelikli). Başka hiçbir kare değişmedi; kareler `~/rk6_q2_video_k7_v5`.

**v4'te ne değişti (2026-12-14).** Yeni kayıt yok: aynı ham kayıt (`~/rk6_q2_video_raw_k7`), aynı koşu (k7), aynı harita ve metrik dosyaları. Değişen yalnız kartlardaki yazı ve kartların süresi (`video_kurgu.py`, `video_ses.py`).
- **Bulgu.** v3'te açılışın sağ sütunu (8 satır renk anahtarı + iki not, 3,2 s) ve sonuç kartının alt satırları (8 metrik satırı + 7 satır `.yaml` + 6 açıklama satırı, 11 s) duraklatmadan okunmuyordu. Aynı ölçüyle bakınca gri kart, algoritma adımları ve parametre kartı da hızlıydı.
- **Ölçüt.** Her sabit kart adımında ekrana yeni gelen metin en fazla 3 kelime/s. Süre artık elle yazılmıyor: `Kurgu.kart` o adımda yeni gelen kelimeyi sayıyor ve kareyi kelime × 10 + 1 kare (30 fps) ekranda tutuyor. Sayım kuralı (`kelime_say`): boşlukla ayrılan, içinde harf ya da rakam olan her parça bir kelime. Sayılar, birimler, renk anahtarı ve tablo etiketleri sayılır; yalnız işaretten oluşan parçalar (`·`, `+=`, `/`) sayılmaz. Önceki adımdan kalıp soluk yazılan satırlar yeniden sayılmaz.
- **Metin kısaldı.** Toplam süre 115 s'yi geçmesin diye uzatmak yerine metin kısaltıldı. Keşif bölümü 61,4 s; kartlara yaklaşık 53 s kalıyor, bu da toplam 156 kelime demek. Karttan çıkanlar aşağıda "Karttan çıkarılanlar" başlığında.
- **Etiket.** Sonuç kartındaki "engel arkasında bilinmeyen kalan gerçek boş hücre: 3 (önceki koşu k5: 117)" satırı "Bilinmeyen kalan boş hücre: 3 (önceki koşu: 117)" oldu. k7'deki 3 hücre gölge değil: gözlenmiş, `/map` değeri 44, 57 ve 59; ara değerde kaldığı için kayıtta bilinmeyen.
- **Keşif bölümü değişmedi.** 1842 karenin hepsi v3 kareleriyle bayt bayt aynı; bölüm yalnız 10,87 s daha geç başlıyor.

## Açılış (seçim Mahmut'un)
- **Seçilen, A: bitmiş harita önce (korundu).** İlk karede rapor haritası (`soru2_harita.pgm`, k7) gerçek planın üstüne çizili. Büyük yazı aynı: "Gerçek planla hücre hücre: %99,7 doğru". Altındaki satır aynı: "duvar hücreleri IoU 0,894 · boş alan IoU 0,996". Harita paneli, başlık ve IoU satırı v3 ile piksel piksel aynı (ilk karede x < 1248 bölgesinde ve üst 160 satırda en büyük fark 0). İlk karede değişen yalnız sağ sütun.
- **Sağ sütun (v4).** 7 satırlık kısa renk anahtarı: Doğru dolu, Doğru boş, Kaçırılan dolu, Yanlış dolu, Bilinmeyen boş, Engel içi, Bina dışı. Altında tek not: "Çoğu hücre boş; asıl ölçüt: IoU". Turuncu ile mor tek satırda, iki renkli kutuyla duruyor: ikisi de haritanın dolu işaretlemediği gerçek dolu hücre (turuncu haritada bilinmeyen, mor haritada boş). Haritayı `video_kurgu` kendisi çiziyor (`metrics.overlay_image`); `rapor/sonuclar/soru2_kesif_ust_uste.png` dosyasını okumuyor.
- Kart 11,4 s kalır (34 kelime). Harita 0,6 s'de griye döner. Gri kart 2,4 s: "Şimdi baştan, aynı koşu: her hücre bilinmeyen".
- v3'te açılış kartı 3,2 s idi. Kanca artık daha uzun bir sabit kare; 3 kelime/s ölçütünün bedeli bu.
- Elenen, B: lazer ışınları önce. Elenen, C: bölünmüş ekran.

## Kurgu
1. **Açılış, 14,3 s** (0–14,3): bitmiş harita 11,37 s, geçiş 0,57 s, gri köprü kartı 2,37 s.
2. **Algoritma, 17,9 s** (14,3–32,2), 5 adım: 4,37 / 2,70 / 2,40 / 3,03 / 5,37 s. Çizim v3 ile aynı (bu kaydın ilk taraması, Bresenham hücreleri, uç hücre, menzil dışı ışın, keşif öncesi `/map`); yazılar kısa. Renk kutuları yalnız 5. adımda (boş, dolu, bilinmeyen). 4. adımda panel içindeki "10 m: uç hücre dolu değil" etiketi kalktı; çarpı işareti duruyor, açıklaması adım satırında.
3. **Keşif, 7× hız, 61,4 s** (32,2–93,6; harita kaydı 91,5 s, sonda 2 s bekleme): v3 ile aynı kareler. Yeniden deneme etiketi ~75,5–78,5 s, keşif uyarısı ~60,4 s. Ayrıntısı "Arşiv: v3" başlığında.
4. **Parametre kartı, 7,7 s** (93,6–101,3): 0,05 / 0,10 / 0,20 m haritaları; altında tek tablo: Duvar IoU ve Boş alan IoU.
5. **Sonuç kartı, 15,4 s** (101,3–116,6): `soru2_harita.pgm` küçük resmi ve "soru2_harita.pgm + .yaml (nav2 biçimi)"; Duvar precision / recall; Kapsama; "Keşif: 415 s, 99,9 m, 42 hedef"; "Bilinmeyen kalan boş hücre: 3" ve altında "Başka bakış noktasından yeniden deneme olmadan: 117"; "Poz: gürültüsüz odometri." ve "Keşif kapalı, elle sürülen turda duvar IoU: 0,883".

## Okuma hızı
| Kart adımı | Başlangıç | Yeni kelime | Süre | Kelime/s |
| --- | --- | --- | --- | --- |
| Açılış: bitmiş harita | 0,00 s | 34 | 11,37 s | 2,99 |
| Açılış: gri köprü kartı | 11,93 s | 7 | 2,37 s | 2,96 |
| Algoritma, adım 1 | 14,30 s | 13 | 4,37 s | 2,98 |
| Algoritma, adım 2 | 18,67 s | 8 | 2,70 s | 2,96 |
| Algoritma, adım 3 | 21,37 s | 7 | 2,40 s | 2,92 |
| Algoritma, adım 4 | 23,77 s | 9 | 3,03 s | 2,97 |
| Algoritma, adım 5 | 26,80 s | 16 | 5,37 s | 2,98 |
| Parametre kartı | 93,57 s | 23 | 7,70 s | 2,99 |
| Sonuç kartı | 101,27 s | 39 | 13,03 s | 2,99 |

Toplam 163 kelime (v6 ve v7; v5'te 160, v4'te 156). Açılış metni 0,57 s'lik geçiş boyunca da ekranda; bu süre sayıma katılmadı. Sayılan metin adım adım `~/rk6_q2_video_k7_v7/kaynaklar.json` dosyasında, `okuma` altında.

**Bu ölçütün dışında kalan.** Keşif bölümü hareketli; olay satırı sayılmadı ve hâlâ hızlı: yeniden deneme etiketi 18 kelime / 3 s, keşif uyarısı 19 kelime / 2,5 s, "KEŞİF TAMAMLANDI …" 9 kelime / 2,1 s, "Yeni hedef …" satırı ortalama 1,2 s'de bir değişiyor (48 satır). Bu bölüme dokunulmadı.

### Karttan çıkarılanlar
- Açılış: "Renkler (harita × gerçek plan)" başlığı; "Bu harita: rapor koşusu k7 (soru2_harita.pgm), bu videodaki koşunun sonu. Birazdan aynı koşu baştan oynatılacak." notu (gri karttaki "aynı koşu" kaldı). Sınıf dengesizliği notu kısaldı. Renk anahtarında turuncu ile mor ayrı satırlardı, tek satır oldu.
- Gri kart: alt satır ("Önce yöntem: lazer bir hücreyi nasıl boş ya da dolu yapar? Sonra bu harita robotla dolacak.").
- Algoritma: başlıktaki dosya adları (`grid.py`, `mapper_node.py`), 0,25° ışın aralığı, "her tarama kendi anındaki robot pozundan işlenir", "5 ışın vurgulandı", `l_free` / `l_occ` adları, p değerleri (0,40 / 0,70 / 0,12 / 0,97), ölçekteki "hücre 0,05 m".
- Parametre kartı: dengeli doğruluk, bilinen hücre ve işlem süresi satırları, iki alt açıklama satırı. İşlem süresi kalktığı için kart artık `soru2_param_metrikler.md` dosyasını okumuyor; yalnız `.csv`.
- Sonuç kartı: `.yaml` içeriği (7 satır); tablodan duvar IoU, 1 hücre toleranslı recall, boş alan IoU, dengeli doğruluk, doğruluk, yanlış dolu / bina dışında bilinen; "Rapor koşusu = bu videodaki koşu (k7)" ifadesi; yeniden deneme (22) ve gözlenemez sınır (2) satırı; "Hazır SLAM paketi yok …" satırı.
- Sonuç kartı: 415 s ile 427,7 s farkını açıklayan iki satır. Üst şeritte "Simülasyon zamanı" sonda 427,7 s, sonuç kartında "Keşif: 415 s" yazıyor. Fark (keşif düğümü ilk hedefini sim 12,6 s'de seçti) artık ekranda açıklanmıyor.

Çıkarılan bilgilerin hepsi `ros2_ws/src/rk6_mapping/README.md` ve `rapor/sonuclar/soru2_*` dosyalarında duruyor.

## Sayılar ve kaynakları
| Ekranda | Değer | Kaynak |
| --- | --- | --- |
| Açılış: doğruluk | %99,7 | `soru2_kesif_metrikler.csv` `dogruluk` 0.9966 (`evaluate_file` ile yeniden hesaplanıp dosyayla aynı olduğu denetlendi) |
| Açılış: duvar / boş alan IoU | 0,894 / 0,996 | aynı dosya, `dolu_iou` 0.8940, `bos_iou` 0.9963 |
| Algoritma: 1440 ışın, 10 Hz | kayıt | bu kaydın `/scan` mesajları (ışın sayısı, zaman damgası aralığı) |
| Algoritma: −0,4; +0,85; 10 m; [−2,0; 3,5] | ayar | `config/haritalama.yaml`: `l_free`, `l_occ`, `max_range`, `l_min`, `l_max` |
| Keşif üst şeridi: simülasyon zamanı, yol, kapsama, hedef | kayıt | v3 ile aynı (sonda 427,7 s, 99,9 m, %99,8, 42) |
| Yeniden deneme etiketi, keşif uyarısı, 7× hız | | v3 ile aynı ("Arşiv: v3" tablosu) |
| Parametre kartı: duvar IoU | 0,894 / 0,852 / 0,734 | `soru2_param_metrikler.csv` R005, R010, R020 `dolu_iou` 0.8940, 0.8519, 0.7335 (tam değerler 0.894009, 0.851930, 0.733529) |
| Parametre kartı: boş alan IoU | 0,996 / 0,987 / 0,950 | aynı dosya, `bos_iou` 0.9963, 0.9869, 0.9503 (tam değerler 0.996319, 0.986886, 0.950291) |
| Sonuç: duvar precision / recall | 0,9988 / 0,8950 | `soru2_harita.yaml` için `evaluate_file` (tam hassasiyet), `soru2_kesif_metrikler.csv` `dolu_precision` 0.9988, `dolu_recall` 0.8950 ile karşılaştırıldı |
| Sonuç: kapsama | 0,9977 | aynı dosya, `kapsama` 0.9977 |
| Sonuç: 415 s, 99,9 m, 42 hedef | | `soru2_kesif_ozeti.md` tablosu; keşif düğümünün bitiş satırıyla aynı |
| Sonuç: 3 (yeniden deneme olmadan: 117) | | `evaluate.golge_sayilari(soru2_harita.yaml)` ve `(soru2_k5/soru2_harita.yaml)`; 3, `soru2_kesif_metrikler.md` sonundaki "Toplam: 3 hucre" ile aynı |

Tüm kaynak eşlemesi ayrıca `~/rk6_q2_video_k7_v4/kaynaklar.json` dosyasına yazılıyor.

## Üstten Gazebo görüntüsü
v3 ile aynı kayıt ve aynı kareler (1730 kare, 4 Hz, 1280×960). Yeni kayıt yapılmadı.

## Ses
v3 ile aynı sentez (`video_ses`, müzik yok), 54 işaret. Kart süreleri değiştiği için iki ses kartın süresine uyuyor: açılış tonu açılış kartı boyunca sürüyor (11,4 s; v3'te 3 s), kapanış akoru 12,0 s (v3'te 7 s; sönüm zaman sabiti aynı oranda uzadı). `volumedetect`: tepe −3,8 dB, ortalama −28,8 dB. `silencedetect` (−50 dB, 1 s): gri kart 2,3 s; algoritma adımları 4,3 / 2,7 / 2,4 / 3,0 / 5,4 s (aralarında yalnız adım tıkı); keşif sonu ile parametre kartı arası 1,7 s; parametre kartı 7,7 s; sonda 1,1 s. Bu sessiz aralıklar bilerek böyle bırakıldı.

## Nasıl üretildi
Yeni kayıt ve derleme yok. `~/rt_q2_ws` `--symlink-install` ile kurulu olduğu için araçlar kaynak klasörden çalışıyor. v3'ün kayıt komutları "Arşiv: v3" başlığında.

```bash
source /opt/ros/lyrical/setup.bash && source ~/rt_q2_ws/install/setup.bash
ros2 run rk6_mapping video_kurgu --raw ~/rk6_q2_video_raw_k7 --kosu ~/rt_q2_logs/k7 --out ~/rk6_q2_video_k7_v7 --tekrar_kume 7.37,1.15
ros2 run rk6_mapping video_ses --out ~/rk6_q2_video_k7_v7
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video_k7_v7\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video_k7_v7\soru2_ses.wav" -map 0:v -map 1:a -vf "scale=in_range=full:out_range=limited,format=yuv420p" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart -shortest rk6_final_soru2_demo.mp4
```

`video_kurgu` çıktısının sonunda her kart adımının kelime sayısı, süresi ve kelime/s değeri yazılır. v3 kareleri `~/rk6_q2_video_k7` altında duruyor.

Aynı turda `rapor/sonuclar` altındaki 9 üst üste çizim (renk anahtarı sağ kenarda kesikti; `metrics.save_overlay_png`) ve `soru2_kesif_metrikler.md` içindeki başlık yenilendi. Video bu dosyaları okumuyor; okuduğu `.csv`, `.pgm` ve `.yaml` dosyaları değişmedi.

## Kontrol
- `ffprobe` (teslim dosyası): h264 1920×1080 yuv420p 30/1, 3499 kare, aac 48 kHz stereo, 116,63 s. `blackdetect` (0,05 s, eşik 0,10): siyah kare yok.
- Teslim dosyasından saniyede bir kare çıkarıldı (114 kare) ve hepsine bakıldı; kart adımları ayrıca tam boyda incelendi. Taşan, kırpılan ya da okunmayan yazı yok, Türkçe karakterler doğru.
- v3 kareleriyle karşılaştırma: keşif bölümünün 1842 karesi bayt bayt aynı. İlk karede harita paneli, başlık ve IoU satırı aynı; yalnız sağ sütun farklı.
- Ekrandaki sayılar `soru2_kesif_metrikler.csv`, `soru2_kesif_ozeti.md` ve `soru2_param_metrikler.csv` ile karşılaştırıldı; fark yok.
- `rk6_mapping` birim testleri: 43/43 geçti (40 eski + 3 yeni: renk anahtarının kesilmemesi, yansız başlık ve CSV sütun adları, kelime sayımı). pytest, WSL'de ROS ortamı source edilerek.

## Arşiv: v3 kurgu notu (`rk6_final_soru2_demo_v3.mp4`)

Dosya (o zamanki adı): `rk6_final_soru2_demo.mp4`, şimdi `rk6_final_soru2_demo_v3.mp4` (v3, 2026-12-13 gece). 103,7 s, 1920×1080, 30 fps, H.264 yuv420p (crf 20) + AAC (`-b:a 160k` ile kodlandı, 48 kHz stereo; ölçülen ortalama yaklaşık 111 kb/s), `+faststart`. Konu: diferansiyel robot, kendi yazdığımız log-odds doluluk ızgarası (`rk6_mapping`), otomatik keşif (bonus), temizlenmeyen sınırın başka bakış noktasından yeniden denenmesi, harita kaydı ve gerçek planla karşılaştırma.
Arşiv: `rk6_final_soru2_demo_v2.mp4` (v2, rapor koşusu k5 ile ayrı bir video koşusu; notu aşağıda "Arşiv: v2" başlığında), `rk6_final_soru2_demo_v1.mp4` (v1).

**v3'te ne değişti.** Keşif artık bir sınırı temizleyemezse onu hemen atmıyor, başka bir bakış noktasından yeniden deniyor (Mahmut'un kararı). Bunun için yeni bir keşif koşusu (k7) yapıldı. Rapor koşusu ile video koşusu bu kez **aynı koşu**: açılıştaki harita, keşif bölümü, parametre kartı ve sonuç kartı hep k7'den. v2'deki "iki koşu" açıklamasına gerek kalmadı. `video_kurgu`, rapor koşusunun (`soru2_kesif_ozeti.md`) süre, yol ve hedef sayısı video kaydının bitiş satırıyla aynıysa tek koşu anlatıyor; değilse eski iki koşulu anlatıma dönüyor.

### Açılış (seçim Mahmut'un)
- **Seçilen, A: bitmiş harita önce (korundu).** İlk karede rapor haritası (`soru2_harita.pgm`, k7) gerçek planın üstüne çizili. Büyük yazı: "Gerçek planla hücre hücre: %99,7 doğru". Altındaki ikinci satır: "duvar hücreleri IoU 0,894 · boş alan IoU 0,996". Sağ sütunda: "Bu harita: rapor koşusu k7 (soru2_harita.pgm), bu videodaki koşunun sonu. Birazdan aynı koşu baştan oynatılacak." 3,2 s sonra harita 0,6 s'de griye döner. Gri kart 2 s kalır: "Şimdi baştan, aynı koşu: her hücre bilinmeyen".
- IoU'lar v3'te 3 basamak. 2 basamakta boş alan IoU 0,9963 "1,00" görünüyordu (kusursuz gibi).
- Elenen, B: lazer ışınları önce. Elenen, C: bölünmüş ekran.

### Kurgu
1. **Açılış, 5,8 s** (0–5,8).
2. **Algoritma, 15,5 s** (5,8–21,3): bu kaydın ilk taraması, Bresenham ile boş, uç hücre dolu, menzil dışı ışın, bilinmeyen ve log-odds sınırlama (v2 ile aynı kod).
3. **Keşif, 7× hız, 61,4 s** (21,3–82,7; harita kaydı 80,6 s, sonda 2 s bekleme): solda üstten Gazebo, sağda canlı `/map` + yol + hedef. Hız çarpanı kaydın uzunluğundan hesaplanıyor (415,6 s sim / ~57 s hedef → 7×; v2'de 6×).
   - **Yeniden deneme etiketi (bir kez, 3 s, ~64,6–67,6 s):** olay satırında açık mavi: "Engel arkasındaki sınır temizlenmedi → başka bakış noktasından tekrar (deneme 2/3): kesikli halka sınır, dolu halka yeni bakış noktası". Sağ haritada temizlenmeyen kümenin merkezinde kesikli halka, yeni bakış noktasında dolu halka, aralarında çizgi. Gösterilen olay B odasındaki tezgâhın arkası (küme merkezi (7,37; 1,15), bakış (7,05; 1,05), sim 317,1 s). Mahmut'un saydığı yerlerden biri olduğu için `--tekrar_kume 7.37,1.15` ile seçildi. Bu kümede sonrasında başka deneme ya da vazgeçme yok; tezgâh çevresi son haritada 0 bilinmeyen hücre. Koşudaki öteki 21 yeniden deneme olay satırında ayrıca etiketlenmiyor; onlar "Yeni hedef" satırı olarak görünüyor.
   - Keşif uyarısı (turuncu, ~2,5 s, ~49,5 s): "hedefe ilerleme yok → kara liste (x 10,05 m, y 5,55 m)". Sim 209,2 s; bu koşudaki tek uyarı.
4. **Parametre kartı, 10 s** (82,7–92,7): 0,05 / 0,10 / 0,20 m haritaları, k7 bag'inden.
5. **Sonuç kartı, 11 s** (92,7–103,7): `soru2_harita.pgm` + `.yaml`, k7 metrik tablosu. Altında: "Rapor koşusu = bu videodaki koşu (k7): 415 s, 99,9 m yol, 42 sınır hedefi". 415 s ile üst şeritteki 427,7 s'nin farkı iki satırda açıklanıyor (ilk hedef sim 12,6 s'de seçildi). Bir satırda yeniden deneme sayısı (22) ve gözlenemez sayılan sınır (2). Bir satırda da engel arkasında bilinmeyen kalan gerçek boş hücre: 3 (önceki koşu k5: 117).

### Sayılar ve kaynakları
| Ekranda | Değer | Kaynak |
| --- | --- | --- |
| Açılış: doğruluk | %99,7 | `soru2_kesif_metrikler.csv` `dogruluk` 0.9966 (`evaluate_file` ile yeniden hesaplanıp dosyayla aynı olduğu denetlendi) |
| Açılış: duvar / boş alan IoU | 0,894 / 0,996 | aynı dosya, `dolu_iou` 0.8940, `bos_iou` 0.9963 |
| Keşif üst şeridi: simülasyon zamanı, yol, kapsama, hedef | kayıt | `/odom` zaman damgaları ve noktaları (sonda 99,9 m), her `/map` için `metrics.compare` kapsaması (sonda %99,8), robotun `/kesif/yol` son noktasına 0,25 m yaklaştığı anlar (42; keşif günlüğündeki "ulasilan hedef 42" ile aynı) |
| Yeniden deneme etiketi | sim 317,1 s, deneme 2/3 | keşif düğümünün `/rosout` satırı "sinir temizlenmedi -> baska bakis noktasindan tekrar (deneme 2/3): kume merkezi (7.37, 1.15), bakis (7.05, 1.05), gorulen hedef 3/4" |
| Keşif uyarısı | sim 209,2 s | `/rosout` "hedefe ilerleme yok, kara listeye: (10.05, 5.55)" |
| 7× hız | seçim | keşif bölümü 415,6 s (sim) / hedef ~57 s video, tam sayıya yuvarlandı |
| Parametre kartı | 0,894 / 0,852 / 0,734 duvar IoU; 52 232 / 13 642 / 3 417 bilinen hücre; 19,9 / 8,5 / 5,2 s | `soru2_param_metrikler.csv` / `.md` (k7 bag'i) |
| Sonuç tablosu | 0,894; 0,9988 / 0,8950; 0,948; 0,996; 0,947; 0,997; 0,9977; 3 / 0 | `soru2_harita.yaml` için `evaluate_file` (tam hassasiyet), `soru2_kesif_metrikler.csv` ile karşılaştırıldı |
| 415 s, 99,9 m, 42 hedef | | `soru2_kesif_ozeti.md` ve keşif düğümünün bitiş satırı ("KESIF TAMAMLANDI … sure 415 s (sim), yol 99.9 m, ulasilan hedef 42"); ikisi aynı olduğu için tek koşu |
| ilk hedef sim 12,6 s, simülasyon saati sonda 427,7 s | | ilk `/rosout` satırının zamanı (12,646 s); keşif bölümünün son karesindeki `/odom` zamanı |
| 22 yeniden deneme, 2 gözlenemez sınır | | `/rosout` satırları: `sinir temizlenmedi …` satırlarındaki tekil (küme, bakış) çiftleri 22. 23 satır var; biri aynı bakış noktasının, hedef değişip geri dönünce yeniden seçilmesi, düğümün bitiş satırı bu seçimleri sayar ("yeniden deneme 23"). `sinir gozlenemez sayildi …` satırı 2. Sayıya, başka hedefe giderken yanından geçilip temizlenmeyen kümelerin ilk gerçek hedeflenmesi de girer (ziyaret kuralı bunu 1 deneme sayar); ayrıntı `rk6_mapping/README.md` Sonuçlar |
| 3 (k5: 117) bilinmeyen gerçek boş hücre | | `evaluate.golge_sayilari(soru2_harita.yaml)` ve `(soru2_k5/soru2_harita.yaml)` |

Tüm kaynak eşlemesi ayrıca `~/rk6_q2_video_k7/kaynaklar.json` dosyasına yazılıyor.

### Üstten Gazebo görüntüsü
v2 ile aynı yöntem (çalışan dünyaya geçici kamera, 30 m yükseklik, 1280×960, 4 Hz). Bu koşuda 1730 kare alındı. Yalnız sunucu kipinde (`gui:=false`); pencere açılmadı.

### Ses
v2 ile aynı sentez (`video_ses`, müzik yok). Bu koşuda 54 işaret: açılış tonu 1, griye geçiş 1, arayüz tıkı 6, hedefe ulaşma tıkı 42, lazer başı/sonu, harita kaydı 1, kapanış akoru 1. Yeniden deneme etiketine ayrı ses eklenmedi. `volumedetect`: tepe −4,0 dB, ortalama −30,7 dB. Sessizlik ölçümü (`silencedetect`) v3'te yapılmadı.

### Nasıl üretildi
Ekran kaydı yok. İzolasyon: `ROS_DOMAIN_ID=22`, `GZ_PARTITION=rk6_q2`; derleme `~/rt_q2_ws`'de (`colcon build --symlink-install --packages-select rk6_mapping`).

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false kayit:=$HOME/rt_q2_bags/k7          # keşif kapalı, bag kaydı açık
ros2 run rk6_mapping video_kaydedici --ros-args -p use_sim_time:=true -p out_dir:=$HOME/rk6_q2_video_raw_k7
# ~/rk6_q2_video_raw_k7/hazir oluşunca (ilk kamera karesi):
ros2 run rk6_mapping kesif --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/kesif.yaml \
    -p use_sim_time:=true -p harita_dosyasi:=$HOME/rt_q2_logs/k7/kesif_sonu_harita
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/rt_q2_logs/k7/harita                # bitişten ~8 s sonra
# harita rapor/sonuclar/soru2_harita.* olarak kopyalandı; harita_degerlendir ve parametre_karsilastir (k7 bag'i) çalıştırıldı
ros2 run rk6_mapping video_kurgu --raw ~/rk6_q2_video_raw_k7 --kosu ~/rt_q2_logs/k7 --out ~/rk6_q2_video_k7 --tekrar_kume 7.37,1.15
ros2 run rk6_mapping video_ses --out ~/rk6_q2_video_k7
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video_k7\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video_k7\soru2_ses.wav" -map 0:v -map 1:a -vf "scale=in_range=full:out_range=limited,format=yuv420p" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart -shortest rk6_final_soru2_demo.mp4
```

**Kayıt sırasında olanlar.** Launch kapanırken `ros2 bag record` 10 s içinde durmadı, launch onu SIGKILL ile kapattı ve `metadata.yaml` yazılmadı. Kayıt `ros2 bag reindex` ile kurtarıldı; bag'den çevrimdışı üretilen harita kaydedilen haritayla hücre hücre aynı. Video ham kaydı (`video_kaydedici`) bundan etkilenmedi.

### Kontrol
- `ffprobe` (teslim dosyası): h264 1920×1080 yuv420p 30/1, aac 48 kHz stereo, 103,70 s. `blackdetect`: siyah kare yok. `volumedetect`: tepe −4,0 dB, ortalama −30,7 dB.
- Kareler çıkarılıp tek tek bakıldı. Üç kodlama yapıldı; aradaki farklar yalnız açılıştaki IoU basamağı (2. kodlama) ve sonuç kartındaki yeniden deneme sayısı (3. kodlama: 23 seçim yerine 22 tekil deneme). Teslim dosyasından: KEŞİF TAMAMLANDI (81 s), sonuç kartı (98 s). 2. kodlamadan: açılış (0,5 s), keşif uyarısı (49,8 s), yeniden deneme etiketi (65 s). 1. kodlamadan: gri köprü kartı (4,5 s), algoritma 5. adım (19,5 s), keşif ortası (52 s), parametre kartı (86 s). Ham karelerden etiketin başı ve sonu (sim 320 s ve 337 s). Taşan, kırpılan ya da okunmayan yazı yok, Türkçe karakterler doğru. İlk kodlamada açılıştaki boş alan IoU "1,00" görünüyordu; 3 basamağa çevrildi.
- `rk6_mapping` birim testleri: 40/40 geçti (pytest, WSL'de ROS ortamı source edilerek).

## Arşiv: v2 kurgu notu (`rk6_final_soru2_demo_v2.mp4`)

Dosya (o zamanki adı): `rk6_final_soru2_demo.mp4`, şimdi `rk6_final_soru2_demo_v2.mp4` (v2, izleyici bulguları sonrası; ilk sürüm `rk6_final_soru2_demo_v1.mp4` olarak duruyor). 102,9 s, 1920×1080, 30 fps, H.264 yuv420p (crf 20) + AAC (`-b:a 160k` ile kodlandı, 48 kHz stereo), `+faststart`. Üretim: 2026-12-13. Konu: diferansiyel robot, kendi yazdığımız log-odds doluluk ızgarası (`rk6_mapping`), otomatik keşif (bonus), harita kaydı ve gerçek planla karşılaştırma.

### Açılış (seçim Mahmut'un)
- **Seçilen, A: bitmiş harita önce.** İlk karede rapordaki keşif haritası (`soru2_harita.pgm`, kayıt k5) gerçek planın üstüne çizili (`metrics.overlay_image` renkleri, Türkçe lejant). Büyük yazı: "Gerçek planla hücre hücre: %99,5 doğru". Hemen altında küçük ikinci satır: "duvar hücreleri IoU 0,85 · boş alan IoU 0,99". İkinci satır dürüstlük için: denetimde %99,5'in sınıf dengesizliğinden (bilinen hücrelerin çoğu boş) yüksek çıktığı bulundu; sağ sütunda da kısa not var; aynı sütunda "Bu harita: rapor koşusu k5 … Birazdan aynı kodla yeni bir koşu baştan dolacak" yazıyor. 3,2 s sonra harita 0,6 s'de griye (bilinmeyen) döner, robot başlangıçta görünür; gri kart 2 s kalır: "Şimdi baştan, yeni bir koşu: her hücre bilinmeyen" / "Önce yöntem: lazer bir hücreyi nasıl boş ya da dolu yapar? Sonra bu harita robotla dolacak." Harita keşif bölümünde baştan dolar.
- Elenen, B: lazer ışınları önce (algoritma ilk saniyede).
- Elenen, C: bölünmüş ekran, "kimse sürmüyor".

### Kurgu
1. **Açılış, 5,8 s:** yukarıdaki A (3,2 s bitmiş harita, 0,6 s geçiş, 2 s gri köprü kartı).
2. **Algoritma, 15,5 s (5 adım, 3 s; son adım 3,5 s):** bu kaydın ilk taraması (robot başlangıçta dururken), sönük üstten Gazebo görüntüsü üstünde 0,05 m hücre ızgarası. 1) lazer taraması, 5 ışın vurgulu; 2) Bresenham ile geçilen hücreler boş (`l_free`); 3) uç hücre dolu (`l_occ`); 4) dönüşü olmayan ışın: 10 m'ye kadar boş, ucu dolu değil; 5) bilinmeyen (−1), log-odds sınırlama, keşif başlamadan önce robot dururken biriken gerçek `/map`. Hücreler `grid.bresenham`, `mask_beams` ve `grazing_filter` ile, haritalama düğümüyle aynı kodla hesaplandı.
3. **Keşif, 6× hız (ekranda "6× hız"), 60,6 s (bitişte 2 s bekleme dahil):** solda üstten Gazebo (gerçek kamera kareleri, 4 Hz), sağda canlı `/map` + robot yolu + seçilen sınır hedefi ve planlanan yol. Üst şerit: simülasyon zamanı, kat edilen yol, kapsama, ulaşılan hedef. İlk 7 s'de not: "Gezinim: keşif algoritması (bonus). Elle sürüş: teleop_twist_keyboard". Sim 189,7 s'de (video ~52 s) olay satırında yaklaşık 2,5 s turuncu uyarı: "Keşif uyarısı: hedefe ilerleme yok → kara liste (x 9,05 m, y 5,65 m); robot geri çekilip yeni sınır seçiyor" (keşif düğümünün bu koşudaki tek uyarısı, `/rosout`). Bitişte "KEŞİF TAMAMLANDI … harita kaydedildi". Bölüm, keşif düğümünün haritayı kaydettiği anda biter. Ekrandaki son `/map`, düğümün kaydettiği `kesif_sonu_harita.pgm` ile hücre hücre aynı (76 800 hücrenin 0'ı farklı).
4. **Parametre kartı, 10 s:** 0,05 / 0,10 / 0,20 m haritaları yan yana, altlarında duvar IoU, boş alan IoU, dengeli doğruluk, bilinen hücre, işlem süresi.
5. **Sonuç kartı, 11 s:** `soru2_harita.pgm` küçük resmi ve `.yaml` içeriği; rapor koşusu (k5) metrik tablosu; altında rapor koşusu ile bu videodaki koşunun süre / yol / hedef sayısı, 352 s ile üst şeritteki 357,9 s'nin farkını açıklayan iki satır ve bu koşunun kendi haritasının metrikleri.

### İki koşu: hangi sayı hangi haritanın
Videoda iki ayrı keşif koşusu var; sayılar karışmasın diye ekranda etiketli:
- **Rapor koşusu k5** (`rapor/sonuclar`): açılıştaki harita ve sayılar, parametre kartı, sonuç tablosu.
- **Bu videonun koşusu** (2026-12-13 akşam, yeni kayıt): algoritma bölümü, keşif bölümündeki her şey ve sonuç kartındaki "Bu videodaki koşu" satırları.
Aynı kod ve ayarlarla yapılan iki koşu farklı çıktı: bu koşu 352 s, 80,0 m, 51 hedef sürdü (k5: 337 s, 80,3 m, 46 hedef). Farkın nedeni ayrıca incelenmedi.
Keşif bölümündeki "Simülasyon zamanı" simülasyon saatinin kendisi (sonda 357,9 s); sonuç kartındaki 352 s ise keşif düğümünün kendi ölçtüğü keşif süresi (düğüm sim 5,8 s civarında başladı). İkisi de doğru, farklı şeyleri gösteriyor.
Sonuç kartındaki harita küçük resminin altında "(rapor koşusu k5)" yazıyor; izleyici hemen önce başka bir koşunun haritasının kaydedildiğini görüyor.

### Sayılar ve kaynakları
| Ekranda | Değer | Kaynak |
| --- | --- | --- |
| Açılış: doğruluk | %99,5 | `soru2_kesif_metrikler.csv` `dogruluk` 0.9954 (`evaluate_file` ile yeniden hesaplanıp dosyayla aynı olduğu denetlendi) |
| Açılış: duvar / boş alan IoU | 0,85 / 0,99 | aynı dosya, `dolu_iou` 0.8549, `bos_iou` 0.9928 |
| 1440 ışın, 0,25°, 10 Hz | kayıt | bu kaydın `/scan` mesajları (ışın sayısı, `angle_increment`, zaman damgası aralığı) |
| l_free −0,4, l_occ +0,85, [−2,0; 3,5], 10 m | ayar | `config/haritalama.yaml` |
| p = 0,40 / 0,70 / 0,12 / 0,97 | hesap | `p = 1 / (1 + e^−L)`, yukarıdaki ayarlardan |
| Keşif üst şeridi: simülasyon zamanı | kayıt | `/odom` zaman damgaları (simülasyon saati) |
| Kat edilen yol | kayıt | `/odom` noktaları arası toplam uzaklık (sonda 79,98 → "80,0 m") |
| Kapsama | kayıt | her `/map` için `metrics.compare` `kapsama` (raporla aynı tanım); sonda %99,6 |
| Ulaşılan hedef | 51 | robotun `/kesif/yol` son noktasına 0,25 m (`hedef_toleransi`) yaklaştığı anlar; keşif günlüğündeki sayıyla aynı ("ulasilan hedef 51") |
| Yeni hedef satırı (x, y, Dijkstra yolu) | kayıt | keşif düğümünün `/rosout` satırları ("yeni hedef …") |
| 6× hız | seçim | keşif bölümü yaklaşık 351 s (sim) / hedef ~57 s video, tam sayıya yuvarlandı |
| Parametre kartı | 0,855 / 0,993 / 0,926 / 52 067 / 21,8 s vb. | `soru2_param_metrikler.csv` (R005, R010, R020); işlem süreleri `soru2_param_metrikler.md` "Ayarlar" satırları; duvar kalınlığı 0,15 m `config/ortam.yaml` |
| Sonuç tablosu (k5) | 0,855; 0,9996 / 0,8552 (precision 3 basamakta 1,000 görünüp "1 yanlış dolu hücre" satırıyla çelişmesin diye 4 basamak); 0,917; 0,993; 0,926; 0,995; 0,9945; 1 / 0 | `soru2_harita.yaml` için `evaluate_file` (tam hassasiyet), `soru2_kesif_metrikler.csv` ile karşılaştırıldı. Kapsama v2'de 4 basamak (0,9945), csv'deki 0.9945 ile birebir; tam değer 0.994499 (3 basamakta 0,994, v1 bunu gösteriyordu) |
| Rapor koşusu k5: 337 s, 80,3 m, 46 hedef | | `soru2_kesif_ozeti.md` tablosu |
| Bu videodaki koşu: 352 s, 80,0 m, 51 hedef | | keşif düğümünün bitiş satırı ("KESIF TAMAMLANDI … sure 352 s (sim), yol 80.0 m, ulasilan hedef 51") |
| "ilk hedef sim 5,8 s'de seçildi", "simülasyon saati sonda 357,9 s" | | ilk "yeni hedef" `/rosout` satırının zamanı (5,817 s); keşif bölümünün son karesindeki `/odom` zamanı (357,9 s, `kaynaklar.json` `t_shown`) |
| Keşif uyarısı: kara liste (x 9,05 m, y 5,65 m) | sim 189,7 s | keşif düğümünün `/rosout` satırı "hedefe ilerleme yok, kara listeye: (9.05, 5.65)"; bu koşuda başka uyarı yok. (k5 özetindeki "0 uyarı" yalnız k5 için) |
| Bu koşunun haritası: duvar IoU 0,859, boş alan IoU 0,994, kapsama 0,996 | | `evaluate_file(~/rk6_q2_video/kesif_sonu_harita.yaml)` (bitiş anında kaydedilen harita). `harita_kaydet` ile ~30 s sonra alınan `harita.pgm` bundan 25 hücre farklı |

Tüm kaynak eşlemesi ayrıca `~/rk6_q2_video/kaynaklar.json` dosyasına yazılıyor (`video_kurgu` her çalışmada yeniler).

### Üstten Gazebo görüntüsü
`gazebo_goruntu` ile aynı yöntem: çalışan dünyaya geçici, statik bir kamera modeli eklenir (`ros_gz_sim create`), görüntü `ros_gz_bridge` ile alınır. Kamera koşu boyunca açık kaldı: 30 m yükseklikte, harita alanını (16 × 12 m) tam görecek açıda, 1280×960, 4 Hz (simülasyon saati). 1515 kare alındı. Yalnız sunucu kipinde (`gui:=false`) çalışıyor; pencere açılmadı. Yedek yola (yalnız baş/son kare) gerek kalmadı.

### Ses
Müzik yok. Sesler numpy ile sentezlendi (`video_ses`); indirme, lisans ya da ücret yok.

| Olay | Ses | Videoda |
| --- | --- | --- |
| Keşif boyunca lazer taraması | çok kısık, 10 Hz'de nabız atan bant geçiren gürültü (1,5–6 kHz), tepe yaklaşık −29 dBFS | keşif başından harita kaydına kadar |
| Keşif hedefine ulaşıldı | kısa yumuşak tık (1568 Hz) | 51 kez |
| Harita kaydedildi | iki notalı yükselen "kaydet" sesi (880 → 1318,5 Hz) | 1 kez |
| Algoritma adımı, parametre kartı | kısık arayüz tıkı | 6 kez |
| Sonuç kartı | do-mi-sol kapanış akoru (v2: 7 s, 1,9 s zaman sabitiyle sönüm, sonda yumuşak kapanış) | 1 kez |
| Açılış kartı (v2) | çok kısık, yavaş yükselen tek giriş tonu (196 Hz + 2. harmonik, 3 s); müzik değil | 0 s'de 1 kez |
| Harita griye dönerken (v2) | kısık, 660 → 330 Hz aşağı kayan ton (0,6 s) | 3,2 s'de 1 kez |

v2: tepe −4,0 dBFS (sınır −3, sınırlayıcı devreye girmedi), ortalama −30,6 dB. (v1: tepe −4,4, ortalama −34,4.) Tek tek efektler `~/rk6_q2_video/sfx/` altında.

### Nasıl üretildi
Ekran kaydı yok. Kayıt aracı ve kurgu araçları `rk6_mapping` paketine eklendi (`video_kaydedici`, `video_kurgu`, `video_ses`); haritalama, keşif ve değerlendirme kodu değişmedi. İzolasyon için `ROS_DOMAIN_ID=32`, `GZ_PARTITION=rk6_v2`; derleme `~/rt_q2_ws`'de.

```bash
ros2 launch rk6_mapping haritalama.launch.py gui:=false                      # terminal 1 (keşif kapalı)
ros2 run rk6_mapping video_kaydedici --ros-args -p use_sim_time:=true \
    -p out_dir:=$HOME/rk6_q2_video_raw                                        # terminal 2: üstten kamera + kayıt
# ~/rk6_q2_video_raw/hazir oluşunca (ilk kamera karesi) keşif ayrı başlatıldı (k5 ile aynı yol):
ros2 run rk6_mapping kesif --ros-args --params-file $(ros2 pkg prefix rk6_mapping)/share/rk6_mapping/config/kesif.yaml \
    -p use_sim_time:=true -p harita_dosyasi:=$HOME/rk6_q2_video/kesif_sonu_harita
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/rk6_q2_video/harita   # bitişten sonra
ros2 run rk6_mapping video_kurgu      # ~/rk6_q2_video/frames, cues.json, kaynaklar.json
ros2 run rk6_mapping video_ses        # ~/rk6_q2_video/soru2_ses.wav
```
```powershell
ffmpeg -framerate 30 -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video\frames\%06d.jpg" -i "\\wsl.localhost\Ubuntu-26.04\home\oflu\rk6_q2_video\soru2_ses.wav" -map 0:v -map 1:a -vf "scale=in_range=full:out_range=limited,format=yuv420p" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart -shortest rk6_final_soru2_demo.mp4
```
`-vf scale=…` satırı JPEG karelerin tam aralığını yayın aralığına çeviriyor; olmadan çıktı `yuvj420p` oluyordu.

**Kayıt sırasında olanlar.** Keşif, kamera hazır olmadan yaklaşık 0,5 s önce başladı (betik bir önceki deneme kaydından kalan `hazir` dosyasını gördü; düzeltildi: kayıt dizini başta siliniyor). Robot o sürede yaklaşık 0,1 m ilerledi (/odom, sim 6,26 s: x 1,10 m); keşif bölümü ilk kamera karesiyle (sim 6,3 s) başlıyor. Keşif düğümünün "mod: kesif" satırı bu yüzden kayıtta yok. Kayıt betiği koşu sırasında düzenlendiği için bitişte durdu; `harita_kaydet` ve süreçlerin kapatılması elle, bitişten yaklaşık 30 s sonra yapıldı.

### Kontrol
- `ffprobe`: h264 1920×1080 yuv420p 30/1, aac 48 kHz stereo, 101,83 s.
- `blackdetect`: siyah kare yok.
- Saniyede bir kare çıkarılıp açılış, algoritma adımları, keşif ortası ve sonu, parametre kartı ve sonuç kartı tek tek incelendi: taşan ya da kırpılan yazı yok, Türkçe karakterler doğru. İlk denemede 4. adımdaki "10 m: dolu değil" etiketi panelin sağından kırpılıyordu; düzeltildi.

### Soru 2 v2 düzeltmeleri: bağımsız izleyici bulguları (2026-12-13)
Video yeniden kurgulanıp kodlandı; yeni kayıt yapılmadı (aynı ham kayıt `~/rk6_q2_video_raw`). Haritalama, keşif ve değerlendirme koduna dokunulmadı; değişen yalnız `video_kurgu.py` ve `video_ses.py`.

| Bulgu | Karar | Ne yapıldı / gerekçe |
| --- | --- | --- |
| Elle sürüş (teleop) gezinimi videoda yok (önemli) | Bu videoda düzeltilemez, açık kaldı | Elle sürüş kaydı yok; robotu kullanıcının kendisinin sürmesi gerekiyor. Betikle tuş basıp bunu "elle sürüş" diye göstermek dürüst olmaz. Ekrandaki not (keşif başı) ve sonuç kartındaki "elle sürüş haritası henüz yok" satırı duruyor. |
| Kapsama 0,994 (video) / 0.9945 (csv) / 0,995 (`istenenler_yapilanlar.md`) | Düzeltildi | Sonuç tablosunda kapsama 4 basamak: 0,9945 (csv ile aynı). Tam değer 0.994499; tablodaki 0,995, 0.9945'in yeniden yuvarlanmasından çıkıyor (3 basamakta doğrusu 0,994). Tablo dosyası bu adımın değil; değiştirilmedi, raporda bildirildi. |
| İki koşu karışabilir; 352 s ile 357,9 s farkı ekranda yok | Düzeltildi | Açılışın sağ sütununda "Bu harita: rapor koşusu k5 … Birazdan aynı kodla yeni bir koşu baştan dolacak". Sonuç kartında iki satır: "352 s: keşif düğümünün ölçtüğü süre (ilk hedef sim 5,8 s'de seçildi); üst şeritteki simülasyon saati ise sonda 357,9 s." Değerler kayıttan okunuyor. |
| Gri harita 1,3 s; açılış ile dolum arasında köprü yok | Düzeltildi | Geçiş 0,6 s, gri kart 2 s ekranda (v1'de yazılı gri kart yalnız ~0,4 s görünüyordu). Köprü yazısı: "Şimdi baştan, yeni bir koşu …" / "Önce yöntem … Sonra bu harita robotla dolacak." |
| 6× keşifte "neredeyse hiçbir şey değişmeyen" iki aralık | Kısmen reddedildi; uyarı eklendi | Kayıt, robotun beklemediğini gösteriyor: sim 56→76 s'de yol 11,07 → 15,85 m, sim 119→138 s'de ~26 → 30 m. Robot önceden haritalanmış alandan geri dönüyor; yalnız kapsama sabit. Hız değişimi (ör. 12×) yapılmadı: tek ve tutarlı "6×" etiketi korunsun, ekrandaki sayaçlar aynı zaman tabanında kalsın. Bu koşudaki tek keşif uyarısı (sim 189,7 s, kara liste) artık videoda olay satırında gösteriliyor ve yukarıdaki tabloda kaynağıyla yazılı (izleyici notundaki ~176 s değil, 189,7 s). |
| Açılış sessiz, sonda ~10 s tam sessizlik | Kısmen düzeltildi | Açılışta çok kısık giriş tonu (0–3 s), griye geçişte kısık aşağı kayan ton (3,2 s); kapanış akoru 7 s'ye uzatıldı. `silencedetect` (−50 dB, 1 s) ile ölçüldü: sonda sessizlik ~10 s'den ~4,1 s'ye indi (98,8 s'den sona). Parametre kartının 10 s'si (tek tık dışında) ve algoritma adımları arası (~3 s) hâlâ sessiz; müzik eklemeden bunlar bilerek böyle bırakıldı. |
| Lejantta turuncu ile mor anlamca çakışıyor | Düzeltildi | `metrics.overlay_image`'da mor (yanlış boş) turuncunun üstüne çiziliyor; turuncu kalan = görülebilir duvar, haritada bilinmeyen. Etiket "Görülebilir duvar, haritada bilinmeyen" oldu (yalnız `video_kurgu.py`; `metrics.py` değişmedi). |
| 5. adımdaki "keşif başlamadan önce, robot dururken biriken /map" ifadesi | Reddedildi (ifade doğru) | Gösterilen `/map`'in zaman damgası sim 5,002 s; keşfin ilk hedefi sim 5,817 s'de; `/odom` yol toplamı 5,8 s'ye kadar 0,0 m, robot ilk kez ~5,9 s'de kıpırdıyor. 0,1 m'lik kayma ilk kamera karesinden (6,3 s) önce, bu haritadan sonra. |

**v2 süreleri:** açılış 5,8 s · algoritma 15,5 s (5,8–21,3) · keşif 6× 60,6 s (21,3–81,9; harita kaydı 79,9 s) · parametre kartı 10 s (81,9–91,9) · sonuç kartı 11 s (91,9–102,9).

**v2 kontrol (teslim dosyasının kendisi üzerinde):** `ffprobe` h264 1920×1080 yuv420p 30/1, aac 48 kHz stereo, 102,93 s; `blackdetect` siyah kare yok; `volumedetect` tepe −4,0 dB, ortalama −30,6 dB. Saniyede bir kare çıkarıldı (103 kare); son kodlamadan açılış (0,0 s), gri köprü kartı (4,5 s), keşif uyarısı (52,3 s), sonuç kartı (99 s); bir önceki ara kodlamadan (kurgu aynı, yalnız açılış sağ sütunu ve ses farklı) geçiş (3,5 s), algoritma 5. adım (19,5 s), KEŞİF TAMAMLANDI (81 s) incelendi: taşan, kırpılan ya da okunmayan yazı yok, Türkçe karakterler doğru. Ara sürümde sonuç kartındaki açıklama tek satırdı ve okunmayacak kadar küçülüyordu; iki satıra bölündü. Açılış sağ sütunu "…yeni bir koşu baştan dolacak" yerine "Birazdan aynı kodla yapılan yeni bir koşuda harita baştan dolacak" oldu. `rk6_mapping` birim testleri (ROS ortamı, domain 32 / `rk6_v2`) bu turda yeniden koşuldu: 32/32 geçti. "Son ekrandaki `/map` = `kesif_sonu_harita.pgm`" denetimi ilk turdan; keşif bölümünün zamanlaması v2'de değişmedi.

**v2 üretim:** yukarıdaki `video_kurgu` + `video_ses` + ffmpeg komutu aynı. Betikler `ROS_DOMAIN_ID=32`, `GZ_PARTITION=rk6_v2` ile; `colcon build --symlink-install --packages-select rk6_mapping` yalnız `~/rt_q2_ws`'de.
