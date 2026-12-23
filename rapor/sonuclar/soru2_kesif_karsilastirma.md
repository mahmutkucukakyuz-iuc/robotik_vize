# Soru 2: bakış noktasından yeniden denemenin etkisi (keşif koşuları k5, v2 video, k6, k7)

Sorun: önceki keşif, sınır kümesinin yanındaki en kısa yollu hücreye gidiyordu ve görüş hattına bakmıyordu. Robot oraya gidip engel yüzünden sınırı göremeyince "ziyaret edilmiş küme" kuralı kümeyi kalıcı olarak atlıyordu. Engel arkalarında gri (bilinmeyen) kuyruklar kalıyordu.

Yeni kural (`planning.choose_frontier` / `choose_viewpoint`, README "Keşif"): bakış noktası görüş hattıyla seçilir. Sınır temizlenmezse küme atılmaz; başka bir bakış noktasından yeniden denenir (küme başına en çok 3 deneme).

| Koşu | Kod | Keşif süresi (sim) | Yol | Ulaşılan hedef | Yeniden deneme | Gözlenemez küme | Uyarı |
|---|---|---|---|---|---|---|---|
| k5 (önceki rapor koşusu) | ziyaret kuralı, bakış noktası yok | 337 s | 80.3 m | 46 | – | – | 0 |
| v2 video koşusu | k5 ile aynı kod | 352 s | 80.0 m | 51 | – | – | 1 kara liste |
| k6 | bakış noktası, ilk sürüm (kısmen temizlenen küme de deneme sayılıyordu) | 372 s | 88.3 m | 40 | 23 | 9 | 0 |
| **k7 (rapor koşusu)** | **bakış noktası, son sürüm** | **415 s** | **99.9 m** | **42** | **22** | **2** | 1 kara liste |

Yeniden deneme: farklı (küme merkezi, bakış noktası) çifti sayısı. Keşif düğümünün bitiş satırı seçimleri sayar (k6 24, k7 23); fark, hedef değişip geri dönünce aynı bakış noktasının yeniden seçilmesi. Bu sayıya, başka bir hedefe giderken 1 m yakınından geçilip temizlenmeyen bir kümenin ilk gerçek hedeflenmesi de girer (korunan ziyaret kuralı bunu 1 deneme sayar, günlükte "deneme 2/3"); kaçının böyle olduğu ayrıca ayrılmadı.

Hücre bazında (0.05 m; k5, v2 ve k7 için `harita_kaydet` ile kaydedilen harita, k6 için keşif düğümünün bitişte kaydettiği harita):

| | k5 | v2 video | k6 | k7 |
|---|---|---|---|---|
| Dolu IoU | 0.8549 | 0.8581 | 0.8776 | 0.8940 |
| Dolu recall | 0.8552 | 0.8602 | 0.8779 | 0.8950 |
| Dolu precision | 0.9996 | 0.9971 | 0.9996 | 0.9988 |
| Dolu recall (1 hücre tolerans) | 0.9170 | 0.9070 | 0.9301 | 0.9482 |
| Boş IoU | 0.9928 | 0.9941 | 0.9954 | 0.9963 |
| Dengeli doğruluk | 0.9264 | 0.9296 | 0.9388 | 0.9474 |
| Doğruluk | 0.9954 | 0.9950 | 0.9958 | 0.9966 |
| Kapsama | 0.9945 | 0.9966 | 0.9973 | 0.9977 |
| Yanlış dolu hücre | 1 | 7 | 1 | 3 |
| Kaçırılan görülebilir dolu: bilinmeyen | 171 | 142 | 129 | 119 |
| Kaçırılan görülebilir dolu: boş | 237 | 252 | 215 | 177 |
| **Bilinmeyen kalan gerçek boş hücre (toplam)** | **117** | **37** | **11** | **3** |
| ↳ A dolap çevresi | 72 | 9 | 0 | 0 |
| ↳ B tezgâh çevresi | 15 | 13 | 0 | 0 |
| ↳ B sandık çevresi | 6 | 7 | 0 | 0 |
| ↳ C raf çevresi | 0 | 0 | 0 | 0 |
| ↳ D kutu çevresi | 8 | 0 | 8 | 0 |
| ↳ E masa çevresi | 0 | 2 | 0 | 1 |
| ↳ A silindir çevresi | 14 | 0 | 2 | 2 |
| ↳ B silindir çevresi | 0 | 0 | 0 | 0 |
| ↳ koridor kolonu çevresi | 1 | 0 | 1 | 0 |
| ↳ D silindir çevresi | 1 | 6 | 0 | 0 |
| ↳ E silindir çevresi | 0 | 2 | 0 | 1 |

"Bilinmeyen kalan gerçek boş hücre": gerçek planda boş (başlangıçtan ulaşılabilir) olup haritada bilinmeyen kalan hücre (`evaluate.golge_sayilari`). Engel satırlarında engelin sınır kutusu her yönde 1 m genişletildi; komşu bölgeler örtüşebilir, bu yüzden satırların toplamı toplamdan büyük olabilir. v2 video koşusunda D silindirinin arkasında keşif düğümünün bitişte kaydettiği haritada 18 hücre vardı; ~30 s sonra `harita_kaydet` ile alınan haritada 6 kaldı.

Sonuç:

- Gri gölgeler kalktı: bilinmeyen kalan gerçek boş hücre 117 → 3. k5'teki 117 hücrenin 102'si hiç gözlenmemişti (gölge); k7'de kalan 3 hücre gölge değil (gözlenmiş, `/map` değeri 44, 57, 59; ara değerde kaldığı için kayıtta bilinmeyen). A dolap (72 → 0), B tezgâh (15 → 0), D silindir (1 → 0; v2 videoda 6) temizlendi.
- Dolu IoU 0.855 → 0.894, 1 hücre toleranslı dolu recall 0.917 → 0.948, kapsama 0.9945 → 0.9977.
- Bedeli süre ve yol: 337 s → 415 s (+%23), 80.3 m → 99.9 m (+%24).
- Dolu IoU artışının bir kısmı engel arkasındaki yüzlerin görülmesinden geliyor (bilinmeyen kaçırılan dolu 171 → 119). Bir kısmı da robotun engellerin etrafında daha çok dolaşıp yüzleri farklı açılardan görmesinden geliyor olabilir (boş işaretli kaçırılan dolu 237 → 177; yorum, ayrıca ölçülmedi).
- Aynı kodla iki koşu da farklı çıkabiliyor (k5 ile v2 video: 337 / 352 s). Tek koşuluk karşılaştırma süre farkının ne kadarının kuraldan geldiğini kesin göstermez; harita farkı (117 → 3) ise bu dalgalanmadan çok büyük.

Yeniden üretme: `ros2 run rk6_mapping harita_degerlendir --harita <harita.yaml> --cikti <önek>` (metrikler.md sonunda engel tablosu). k5 haritası `soru2_k5/soru2_harita.yaml`, k7 haritası `soru2_harita.yaml`. v2 video koşusu ve k6 haritaları yalnız WSL'de: `~/rk6_q2_video/harita.yaml`, `~/rt_q2_logs/k6/kesif_sonu_harita.yaml`.
