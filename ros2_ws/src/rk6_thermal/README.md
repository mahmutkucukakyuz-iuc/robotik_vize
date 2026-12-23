# rk6_thermal: parmak ucu sıcaklık sensörü ve sıcaklığa göre karar (Final, Soru 1)

Gripper'ın iki parmağının ucunda temaslı sıcaklık sensörü var. Robot insan eli gibi davranıyor: nesneye yaklaşır, dokunur, sıcaklığı hisseder ve sıcaklığın 5 kademeden hangisine düştüğüne göre gözle ayırt edilir bir tepki verir. Uzaktayken yalnız oda sıcaklığını hisseder, nesnenin hemen yanında hafifçe ısınır ya da soğur, dokununca nesnenin sıcaklığını öğrenir. Sensör kamera ya da uzaktan ölçen IR termometre değildir.

## Senaryo

Robotun etrafındaki iki yayda (r = 0,27 ve 0,32 m) sıcaklıkları farklı 8 küp duruyor. Robot küpleri kendi etrafında açı sırasıyla tek tek yoklar:

1. Küpün üstüne gider, parmaklar açık halde küpün iki yanına iner (dokunmadan, 8,5 mm).
2. Gripper'ı kapatıp küpe dokunur, ölçüm oturana kadar bekler.
3. Oturan ölçümle küpü sınıflandırır ve sınıfa göre tepki verir:

| Kademe | Aralık [°C] | Tepki (gözle görülen) |
|---|---|---|
| Çok soğuk | T < 0 | Küpü bırakır, **yavaşça** kalkar, kol **sola** "soğuk uyarı" pozuna kalkar ve 1,5 s bekler, `/thermal/warning` |
| Soğuk | 0 ≤ T < 15 | Küpü alır, **soğuk bölgesine** (mavi, sağ ön) taşır, normal hız |
| Ilık | 15 ≤ T < 30 | Küpü alır, **normal bölgeye** (gri, tam ön) taşır, normal hız |
| Sıcak | 30 ≤ T < 50 | Küpü alır, **sıcak bölgesine** (turuncu, sol ön) **1,6 kat hızlı** taşır |
| Çok sıcak | T ≥ 50 | Küpü **hemen** bırakır (gripper 0,6 s'de açılır), **hızlı** geri çekilir (hız çarpanı 2), kol **sağa** "sıcak uyarı" pozuna kalkar, `/thermal/warning` |

PDF'in üç sınıfı (soğuk / ılık / sıcak) üç farklı bölgeye ve farklı hızla gider; "fazla soğuk" ve "fazla sıcak" küpler hiç taşınmaz ve kol ters yönlere kalkar. Eşikler ve tepkiler [`config/sicaklik_kademeleri.yaml`](config/sicaklik_kademeleri.yaml) dosyasında.

**Nesneler (beş değerlendirme yerleşiminin her birinde 8 küp):** en az 2 çok sıcak (≥ 50 °C), en az 2 çok soğuk (< 0 °C), 2 ılık, ayrıca 1 soğuk ve 1 sıcak. "Fazla" kelimesinin iki okumasına da uyar: 2 küp sıcak kademenin bile üstünde, 2 küp soğuk kademenin bile altında. Değerlendirme yerleşimlerinde eşiğe en yakın küp, yerleşime göre 2–5 °C uzakta; eşiğe 0,5 °C uzaklıktaki küpler ayrı bir denemede (`esik_testi`, aşağıda) sınandı.

### Hareket kuralı: hız sınırı, zaman aşımı, başarısız hareket

Kol hareketlerinin hepsi (`goto`, `linear`, `goto_joints`, `go_home`) tek bir sarmalayıcıdan geçer ([`hiz_siniri.py`](rk6_thermal/hiz_siniri.py)). Ayarlar `thermal_pick` düğümünün parametreleridir ve [`config/sicaklik_kademeleri.yaml`](config/sicaklik_kademeleri.yaml) dosyasında durur; launch argümanı değildir.

| Parametre | Değer | Anlamı |
|---|---|---|
| `level_speed` | 1,0 / 1,0 / 1,0 / 1,6 / 2,0 | kademe başına hız çarpanı; hareket süreleri buna bölünür |
| `joint_peak_speed_max` | 0,8 rad/s | normal hareketlerde konum komutunun tepe eklem hızı üst sınırı |
| `fast_joint_peak_speed_max` | 1,0 rad/s | hızlı tepkilerde (sıcak, çok sıcak) aynı sınır |
| `min_sim_rate` | 0,1 | zaman aşımı hesabında dayanılacak en düşük simülasyon / duvar saati oranı |
| `move_timeout_margin_s` | 15 s | zaman aşımına eklenen sabit pay |

- **Tepe hız sınırı.** Gönderilen her kol yörüngesinin süreleri, komutun tepe eklem hızı sınırı aşmayacak şekilde aynı oranda uzatılır; yol değişmez, zaten yavaş olan hareket hızlanmaz (URDF hız sınırı 2,0 rad/s). Kısa hareketler çarpan kadar hızlanır, uzun eklem dönüşleri sınıra takılır: yerleşim 1'de soğuk uyarı pozuna dönüş (`joint1`'de 3,0 rad) 5,63 s sürer; sınır konmadan önce 3,0 s idi. Eski `fast_joint_speed_max` parametresi (ortalama en çok 1,1 rad/s) kaldırıldı. Sınırın nedeni [Bilinen notlar](#bilinen-notlar) bölümünde.
- **Gripper.** Çok sıcak tepkisinde gripper 0,6 s'de açılır (önce 0,4 s idi; parmak komutunun tepe hızı 0,066 m/s'den 0,044 m/s'ye indi, sınır 0,1 m/s). Çok soğukta 1,0 s'de açılır.
- **Zaman aşımı.** Yörünge süresi simülasyon zamanıdır, sonucu ise duvar saatiyle beklenir. Kol ve gripper için bekleme sınırı `süre / min_sim_rate + move_timeout_margin_s`: 5,63 s'lik hareket için 71,3 s, 1,5 s'lik gripper hareketi için 30 s. Simülasyon / duvar saati oranı 0,10'un üstünde kaldıkça hiçbir hareket zaman aşımına düşmez; yerleşim 1'in en uzun hareketi yaklaşık 0,08'e kadar dayanır (5,63 / 71,3). Ölçülen oranlar: 10 rapor koşusunda 0,81–0,84 (5 değerlendirme koşusunda 0,82–0,84), kameralı video kaydında 0,226, pencereli kısa denemede 0,97. 0,22'nin altı simülasyonda denenmedi; 0,10 ve 0,08 hesaptır. Vize paketi `rk6_control`'ün kendi kuralı ("süre + 15 s") değişmedi; yeni kuralı `rk6_thermal` kendi çağrılarında verir.
- **Başarısız hareket.** Bir kol hareketi başarısız olursa (zaman aşımı, ret, hata kodu) önce kolun durması beklenir: art arda 10 `/joint_states` örneğinde bütün kol eklem hızları 0,02 rad/s'nin altında, en çok 3 s simülasyon zamanı. Sonra planlanan eklem durumu gerçek konumdan tazelenir ve logda `kol hareketi basarisiz (...); kol durdu (...); eklem durumu gercek konumdan tazelendi (plandan sapma X rad)` uyarısı çıkar. Durum makinesi `HATA` durumuna geçer. Elde nesne yoksa (son gripper komutu açma idi) kol yere inmez, yalnız gripper açılır; nesne tutuluyorsa küp bulunduğu yerden yere indirilir, bırakılır ve kol 5 cm çekilir. Ardından sıradaki nesneye geçilir. Durum diyagramı ve geçiş tablosu değişmedi. Bu yol simülasyonda bir kez, zaman aşımı parametreleri bilerek eski kurala çekilerek denendi (gripper açıkken 2 başarısızlık; sonuç [Bilinen notlar](#bilinen-notlar) bölümünde). Nesne tutulurken başarısızlık simülasyonda denenmedi; o dal yalnız birim testleri ve kod okumasıyla destekli.
- **Görev başı ve log.** `thermal_pick` ilk `/joint_states` mesajı için 60 s'ye kadar (duvar saati) ek bekler; geç açılan simülasyonda görev baştan düşmez. Görev başında `hareket sonucu en cok sure / 0.1 + 15 s (duvar saati) beklenir; komut tepe hizi en cok 0.8 / 1 rad/s`, görev sonunda `en uzun kol yorungesi 5.63 s (sonucu en cok 71.3 s duvar saati beklenir), en uzun gripper yorungesi 1.50 s` satırı yazılır (sayılar yerleşime göre değişir; 10 rapor koşusunda en uzun kol yörüngesi 3,77–5,63 s). Logda `zaman asimi` sözü yalnız gerçek bir zaman aşımında ve görev sürerken Ctrl+C ile kapatmada geçer.

## Paketler ve düğümler

| Paket / düğüm | Görevi |
|---|---|
| `virtual_thermometer` (bu paket) | **Sanal sensör düğümü** (Soru 1'in istediği "kendi yazdığınız sanal sensör node'u"). Parmak ucu konumunu TF'ten, küplerin canlı konumunu Gazebo'dan alır; ısıl model + NTC bölücü + 10 bit ADC + Gauss gürültüsü. Varsayılan kaynak. |
| `ntc_converter` | Ham ADC sayısı → °C (gerçek mikrodenetleyicinin işi, yalnız katalog değerleriyle) |
| `thermal_monitor` | İki parmak ortalaması `/gripper_temperature`, **geçerlilik** (`/gripper_temperature/valid`, `status`), canlı kademe |
| `thermal_pick` | **Karar düğümü**: açık durum makinesi ([`state_machine.py`](rk6_thermal/state_machine.py)), tepkiler, sonuç tabloları |
| `soru1_degerlendir` | 5 yerleşimi otomatik koşturup özet çıkarır ([`eval_runs.py`](rk6_thermal/eval_runs.py)) |
| `soru1_esik_analizi` | Eşik yakınında karar doğruluğu, çevrimdışı benzetim (aynı model ve karar kodu, ROS'suz) |
| `durum_diyagrami` | Durum diyagramını koddaki geçiş tablosundan üretir |
| [`rk6_fingertip_thermometer`](../rk6_fingertip_thermometer) | Aynı modelin Gazebo C++ özel sensör eklentisi. Depoda duruyor, `sensor_source:=gazebo` ile seçilir. |
| `rk6_description` | `thermal:=true` ile parmak uçlarına sensör linklerini ekler ([`urdf/rk6_thermal.xacro`](../rk6_description/urdf/rk6_thermal.xacro)); `thermal_source:=node` iken Gazebo eklentisi yüklenmez |

Veri akışı:

```
Gazebo ── /joint_states ─> robot_state_publisher ── TF (gripper_<side>_tip_sensor)
   │                                                       │
   └─ küplerin PosePublisher'ı ─> /thermal/object_poses ───┤
                                                           v
 yerleşim YAML ──────────────────────────────> virtual_thermometer  (sanal sensör)
                                                  │ /gripper_tip/<side>/adc, contact, distance
                                                  v
                                             ntc_converter ── /gripper_tip/<side>/temperature
                                                  v
                                             thermal_monitor ── /gripper_temperature (+ valid, status)
                                                  v
                                             thermal_pick (durum makinesi) ── /thermal/state,
                                                  /thermal/warning, kol ve gripper hareketleri
```

Sensör ve karar ayrı düğümler; sıcaklık kararı yalnız `/gripper_temperature` ile verilir (geçerlilik aynı mesajın `variance` alanından). Karar düğümü ayrıca küplerin canlı konumu için `/thermal/object_poses`, sonuç tablosundaki parmak mesafesi için `/gripper_tip/state` konusunu okur; `/gripper_contact` konusuna da abonedir ama kararda kullanmaz.

## Sensör modeli

Her parmak ucu sensörü tek düğümlü bir ısıl kütle ([`thermal_model.py`](rk6_thermal/thermal_model.py), C++ eklentisiyle aynı denklemler):

`dT/dt = G_ortam (T_ortam − T) + Σ G(dᵢ) (Tᵢ − T)`

`dᵢ` sensör noktasının i. küpün yüzeyine en kısa uzaklığı (dönük kutu; içindeyse 0). Küp konumu Gazebo'dan canlı okunduğu için taşınan küp de doğru hesaplanır.

| Uzaklık | G(d) | Anlamı |
|---|---|---|
| d ≤ 1,5 mm | temas iletimi, τ_temas = 0,15 s | dokunuyor: okuma ~0,5 s'de nesne sıcaklığına yaklaşır |
| 1,5 < d < 20 mm | zayıf: `1,9 · G_ortam · (1 − d/20 mm)²` | elini bardağa yaklaştırmak gibi: hafif ısınır/soğur |
| d ≥ 20 mm | 0 | yalnız oda sıcaklığı (20 °C) |

Dokunmadığında ortama dönüş zaman sabiti τ_ortam = 4 s. Güncelleme kesin üstel: `T += (T_denge − T)(1 − e^(−dt·ΣG))`, bu yüzden sonuç adım süresinden bağımsız (100 Hz entegrasyon, 20 Hz yayın, simülasyon zamanı). Temasta denge okuması nesneden ortama doğru `k = τ_temas/τ_ortam = %3,75` sapar: `T_okuma = T_ortam + (1 − k)(T_nesne − T_ortam)`; 85 °C → 82,6 °C, 51,5 °C → 50,3 °C, −18 °C → −16,6 °C. Gerçek temaslı termometrelerde de görülen bu sistematik sapmayı karar düğümü kalibrasyonla geri çevirir (aşağıda "Temas kaybı düzeltmesi").

### Algılama mesafesi

- **Karar için algılama mesafesi: 1,5 mm (temas).** Ölçüm yalnız iki parmak da küpe 1,5 mm'den yakınken geçerli.
- **Yakın alan: 20 mm.** 1,5–20 mm arasında okuma nesneye doğru yalnız zayıfça kayar (8,5 mm'de 85 °C küp için dengede ~45 °C); karar için kullanılmaz.
- 20 mm'den uzakta sensör yalnız ortamı ölçer.

### Geçersiz ölçüm

`thermal_monitor` her ölçümün durumunu yayınlar:

| `/gripper_temperature/status` | Koşul | `/gripper_temperature/valid` | `Temperature.variance` |
|---|---|---|---|
| `TEMAS` | iki parmak da d ≤ 1,5 mm | true | gürültü varyansı |
| `YAKIN_ALAN` | en az bir parmak d < 20 mm, ama temas yok | false | −1 |
| `NESNE_YOK` | algılama alanında nesne yok | false | −1 |
| `SENSOR_YOK` | bir parmaktan 0,5 s (`stale_s`) boyunca veri gelmedi: sensör düğümü durdu, TF yok, kablo koptu | false | −1 |

Geçerliyken `variance` gürültü modelinden hesaplanır: her parmak için `(σ_LSB² + 1/12) · (dT/dADC)²`, iki parmak ortalaması için toplamın 1/4'ü (`dT/dADC` o sıcaklıktaki bir ADC adımı; 20 °C'de ~0,10 °C, 85 °C'de ~0,36 °C). Böylece 85 °C'de bildirilen standart sapma ~0,15 °C, ölçülen pencere standart sapmasıyla (en çok ~0,15 °C) uyumlu. Gazebo'suz tek başına denendi (2026-12-13): iki parmaktan 85 °C ve temas gelirken `status` = `TEMAS`, `variance` = 0,0214 °C²; yayın kesildikten 0,8 s sonra `SENSOR_YOK`, `variance` = −1; node SIGINT ile 0 koduyla, Traceback'siz kapandı.

Karar düğümü yalnız geçerli örnekleri sayar. Dokunuşta hiç geçerli örnek gelmezse durum makinesi `GECERSIZ` durumuna geçer, `/thermal/warning` yayınlar, bir kez yeniden dener, yine olmazsa nesneyi atlar. Temas bilgisi gerçek donanımda parmak ucundaki dokunma anahtarına ya da gripper kuvvet ölçümüne karşılık gelir.

### Elektrik zinciri ve gürültü modeli (5 V)

```
5 V ── R_sabit 10 kΩ ──┬── ADC girişi (10 bit, Vref 5 V → 0..1023)
                       NTC 10 kΩ @ 25 °C, B = 3950
                       │
                      GND
```

1. **Sensör (sanal donanım):** `R = R0 (1 + hata) · exp(B (1/T − 1/T0))`, `V = 5 · R / (10 k + R)`, `ADC = round(V/5 · 1023 + n)`.
2. **Gürültü modeli:** `n ~ N(0, σ²)`, σ = 0,5 LSB, her örnekte bağımsız (toplamsal Gauss ADC gürültüsü), ardından tamsayıya yuvarlama (nicemleme, ±0,5 LSB). 0,5 LSB sıcaklıkta 25 °C civarında ~0,045 °C, 85 °C'de ~0,18 °C eder (NTC eğrisi sıcakta yatıklaşır). Ayrıca her NTC'nin %1 tolerans içinde **sabit** bir hatası var (sol +%0,4, sağ −%0,6); bu rastgele değil, sistematik bir sapma (sol parmak biraz soğuk, sağ biraz sıcak okur) ve iki parmak ortalamasıyla kısmen birbirini götürür. Gürültü tohumu `noise_seed` launch argümanıyla sabitlenebilir.
3. **Yazılım (`ntc_converter`):** yalnız katalog değerlerini bilir: `R = 10 k · ADC / (1023 − ADC)`, `1/T = 1/T0 + ln(R/R0)/B`. ADC 0 ya da 1023 ise sensör kopuk/kısa devre sayılır, değer yayınlanmaz.

| Sıcaklık | ADC | Bir ADC adımı |
|---|---|---|
| −18 °C | 924 | 0,18 °C |
| 6 °C | 728 | 0,09 °C |
| 24 °C | 523 | 0,09 °C |
| 42 °C | 336 | 0,11 °C |
| 85 °C | 100 | 0,36 °C |

## Karar mekanizması: durum makinesi

Durum diyagramı: [`rapor/sonuclar/soru1_durum_diyagrami.png`](../../../rapor/sonuclar/soru1_durum_diyagrami.png) (SVG ve Mermaid `.md` aynı yerde; PNG/SVG Graphviz ile üretilip kontrol edildi, Mermaid bloğu bir görüntüleyicide render edilip **denenmedi**). Diyagram koddaki `GECISLER` tablosundan `ros2 run rk6_thermal durum_diyagrami` ile üretilir; kod ile diyagram ayrışamaz. Anlık durum `/thermal/state` konusunda (JSON, latched).

```
BASLA ─hazir─> SEC ─nesne_var─> YAKLAS ─yaklasildi─> DOKUN_OLC ─olcum_gecerli─> SINIFLANDIR
                ^                  ^                     │                          │
                │                  └──tekrar_dene── GECERSIZ <─olcum_gecersiz─┘      │
                │                                       │ atla                        │
                ├───────────────────────────────────────┘                             │
                │<─tepki_bitti── TEPKI_SOGUK_UYARI <─cok_soguk──────────────────────────┤
                │<─tepki_bitti── TEPKI_TASI <─soguk | ilik | sicak──────────────────────┤
                │<─tepki_bitti── TEPKI_SICAK_UYARI <─cok_sicak──────────────────────────┘
                └─nesne_kalmadi─> EVE_DON ─evde─> BITTI      (hareket hatası: hareket içeren 5 durumdan HATA ─atla─> SEC)
```

### Gürültüye dayanıklılık ve gerekçesi

Karar [`state_machine.OlcumFiltresi`](rk6_thermal/state_machine.py) ile ve her küpte yeni bir filtreyle verilir:

| Yöntem | Ne yapar | Neden |
|---|---|---|
| İki parmak ortalaması | iki bağımsız sensör ortalanır | bağımsız ADC gürültüsü √2 kat azalır; iki NTC'nin ters işaretli tolerans hatası kısmen sıfırlanır |
| Geçerlilik kapısı | yalnız iki parmak temasta iken gelen örnekler | yakın alandaki ya da ortamdaki okuma nesnenin sıcaklığı değildir; karar ona dayanmamalı |
| Kayan pencere ortalaması | son 0,5 s (20 Hz'de 10 örnek) | beyaz gürültüyü ~√10 kat azaltır; 0,5 s, τ_temas'ın (0,15 s) üç katı olduğu için oturmuş değeri fazla geciktirmez |
| Oturma koşulu | pencerede eğim \|dT/dt\| < 0,15 °C/s, temastan en az 1 s sonra, en çok 8 s | ısıl geçiş bitmeden karar verilmez; örneğin 85 °C küpe dokunurken okuma 20 °C'den yükselirken arada "ılık" ve "sıcak" geçer. Geçiş sırasındaki örnekler kararı etkilemez |
| Temas kaybı düzeltmesi | `T_nesne ≈ T_ortam + (T_okuma − T_ortam) / (1 − k)`, k = 0,0375 (`contact_loss`); `T_ortam` görev başında, hiçbir küpe dokunmadan 1 s ölçülür | temaslı sensör dengede nesne sıcaklığına tam ulaşmaz, hep ortama doğru %3,75 eksik okur. Düzeltilmezse her eşiğin ortam tarafında yanlış sınıflanan bir bant kalır (51,5 °C küp 50,3 °C okunur). k gerçek donanımda iki referans sıcaklığa dokunularak bulunur; burada sensör modelinden |
| Eşik koruma bandı 0,5 °C (uzatılmış ölçüm) | düzeltilmiş tahmin bir eşiğe 0,5 °C'den yakınsa tek 0,5 s'lik ortalamaya güvenilmez: ölçüm 2 s'ye uzatılır ve karar 2 s ortalamayla verilir (gürültü ~2 kat daha az) | eşiğin hemen yanında kalan gürültü kararı rastgele çevirebilir; ölçümü yalnız gereken küplerde uzatmak, diğerlerinde süreyi kısa tutar |
| Canlı kademe histerezisi 0,5 °C | `thermal_monitor` `/gripper_temperature/level` yayınında kademe, sınır 0,5 °C aşılmadıkça değişmez | ekranda/izlemede sınır civarında kademe titremez |

**Karar düğümünde histerezis yok.** Her küp için tek bir karar verilir; histerezis, art arda gelen kararlar arasında titremeyi önleyen bir araçtır ve tek seferlik kararda yalnız sapma ekler (bir önceki kademeye doğru). Bu yüzden, denetimin önerdiği gibi, karar oturmuş ve düzeltilmiş ortalamadan `classify()` ile verilir; eşik yakınındaki gürültüye karşı histerezis yerine koruma bandı (daha uzun ortalama) kullanılır. Klasik histerezis yalnız sürekli yayınlanan canlı kademede (`thermal_monitor`) kalır. `hysteresis_c` parametresi (0,5 °C) iki yerde de aynı genişliği verir.

**Düzeltilen hata (bağımsız denetim bulgusu):** önceki sürümde histerezis daha ilk geçerli örnekte, ısıl geçiş sırasında başlıyordu ve temas sapması düzeltilmiyordu. Geçiş hep ortamdan geldiği için her eşik 0,5 °C ortam tarafına kayıyor, %3,75 sapma da aynı yöne ekleniyordu. Denetimin eşik yakını Gazebo koşusunda 6 küpün 6'sı yanlış sınıflandı (örnek: 51,5 °C küp "sıcak" sayılıp taşındı). Değerlendirme yerleşimleri bu bölgeden uzak olduğu için 40/40 bu hatayı göstermiyordu. Şimdi karar yalnız oturmuş ve düzeltilmiş ortalamadan veriliyor; aynı yerleşim yeniden koşturuldu (sonuçlar aşağıda).

## Ortam ve yerleşimler (tek yapılandırma)

Küplerin adı, sıcaklığı [°C] ve konumu **yalnız** yerleşim dosyasında yazılır: [`config/yerlesimler/yerlesim_1..5.yaml`](config/yerlesimler). Launch, seçilen yerleşimden Gazebo dünyasını (Kelvin'e çevirerek) ve poz köprüsünü üretir; sanal sensör ve karar düğümü aynı çözülmüş dosyayı okur ([`layout.py`](rk6_thermal/layout.py)). Eski elle yazılmış dünya dosyaları ve `thermal_pick` içindeki sıcaklık listesi kaldırıldı.

```yaml
ad: yerlesim_1
ortam_c: 20.0
kup_kenar_m: 0.03
nesneler:
  - {ad: buz, sicaklik_c: -18.0, x: -0.1141, y: -0.2447, yaw_deg: 0.0}
  ...
```

- Her çalıştırmada değiştirmek için: `layout:=yerlesim_3`, `layout:=/yol/benim.yaml` ya da `seed:=N` (aynı küpler, aday yuvalara rastgele dağıtılır, yaw ±25°).
- Doğrulama (`ros2 run rk6_thermal yerlesim <yaml>`): her küp robota 0,22–0,34 m ve açısı ±125° içinde (J1 sınırı ±135°; taramada ±140°'de IK yok), küpler ve bırakma yuvaları arasında en az 6 cm; küp sıcaklığı bir eşiğe 0,5 °C'den (karar düğümünün belirsizlik bandı) yakınsa uyarı. IK'yi launch sırasında çağırmıyor; bu sınırlar erişim taramasından geliyor.
- **Erişim:** 14 aday yuva (r 0,27 m'de ±55…±115°, r 0,32 m'de ±65…±105°) ve 8 bırakma yuvası, dik aşağı kavramada üç yaw açısında (0, ±25°) IK ile denendi; hepsi kavrama yüksekliğinde ve 8 cm yaklaşma yüksekliğinde çözüldü ([`rapor/sonuclar/soru1_erisim_testi.txt`](../../../rapor/sonuclar/soru1_erisim_testi.txt)).

| Yerleşim | Sıcaklıklar [°C] | Konumlar |
|---|---|---|
| 1 | −18, −6, 8, 20, 26, 40, 60, 85 | iç yay; soğuklar sağda (−y), sıcaklar solda (+y) |
| 2 | −22, −2, 13, 17, 28, 33, 52, 70 | iç yay, karışık (sıcak ve soğuk yan yana); her sınıfta eşiğe 2–3 °C yakın |
| 3 | −12, −3, 11, 18, 27, 36, 55, 95 | iç ve dış yay karışık |
| 4 | −20, −8, 5, 22, 24, 44, 65, 80 | çoğu dış yayda |
| 5 | −15, −4, 10, 19, 28, 38, 58, 90 | yerleşim 1'in aynası |
| `esik_testi` | −0,5, 0,5, 14,5, 15,5, 29,5, 30,5, 49,5, 50,5 | her eşiğin iki yanında 0,5 °C; değerlendirmeye katılmaz |
| `esik_denetim` | −1, −0,5, 14,5, 30,5, 51, 51,5 (6 küp) | denetimde eski kodun 6 küpün 6'sını yanlış sınıfladığı (0/6 doğru) yerleşimin aynısı; değerlendirmeye katılmaz |

Bırakma bölgeleri robotun önünde: soğuk 3 yuva (sağ ön), normal 2 yuva (ön), sıcak 3 yuva (sol ön).

## Derleme ve çalıştırma

Çalışma alanı (`~/rt_final_ws`, `src` deponun `ros2_ws/src` klasörüne bağlı) yoksa önce [CALISTIRMA_KILAVUZU.md §0.1](../../../CALISTIRMA_KILAVUZU.md#01-final-çalışma-alanı-rt_final_ws). `--packages-up-to` bağımlılıkları da derler (`rk6_description`, `rk6_control`, `rk6_manipulation`, `rk6_fingertip_thermometer`, `rk6_thermal`: 5 paket). `~/.bashrc` vize alanını (`~/rt_ws`) yüklediği için her yeni terminalde `source ~/rt_final_ws/install/setup.bash` gerekir.

```bash
source /opt/ros/lyrical/setup.bash
cd ~/rt_final_ws && colcon build --symlink-install --packages-up-to rk6_thermal    # Summary: 5 packages finished
source ~/rt_final_ws/install/setup.bash

ros2 launch rk6_thermal thermal_demo.launch.py                          # yerleşim 1, tek komut
ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_3       # başka yerleşim
ros2 launch rk6_thermal thermal_demo.launch.py seed:=7                  # rastgele konumlar
ros2 launch rk6_thermal thermal_demo.launch.py survey_only:=true        # yalnız ölçer; küpleri taşımaz, uyarı tepkisi vermez
ros2 launch rk6_thermal thermal_demo.launch.py sensor_source:=gazebo    # C++ Gazebo eklentisi
```

Argümanlar: `gui:=false` (Gazebo penceresi açılmaz), `show_camera:=false`, `rviz:=true`, `start_delay:=10.0`, `noise_seed:=N`, `results_dir:=~/rk6_results`, `run_id:=...`, `exit_on_done:=true`.

İzleme (ikinci terminal):

```bash
ros2 topic echo /thermal/state                   # durum makinesinin anlık durumu
ros2 topic echo /thermal/warning                 # uyarılar
ros2 topic echo /gripper_temperature             # iki parmak ortalaması (variance -1 = geçersiz)
ros2 topic echo /gripper_temperature/status      # TEMAS | YAKIN_ALAN | NESNE_YOK | SENSOR_YOK
ros2 topic echo /gripper_tip/left/adc            # ham ADC (gürültülü)
```

Değerlendirme (5 yerleşim, otomatik; her koşu kendi süreç grubunda, bitince kapanır):

```bash
DEPO="/mnt/c/Users/mahmu/OneDrive/Desktop/Robotik dersi/Robotik dersi/final_projesi"   # deponun yolu (başka makinede kendi yolunuz)
ros2 run rk6_thermal soru1_degerlendir --out ~/rk6_results/soru1          # soru1_kosu_<n>.* + soru1_ozet.md
ros2 run rk6_thermal soru1_degerlendir --layouts esik_testi esik_denetim --runs esik_testi esik_denetim \
    --out ~/rk6_results/soru1_esik --prefix soru1_esik_ozet                 # eşik yakını, AYRI klasör
ros2 run rk6_thermal soru1_degerlendir --layouts gecersiz_testi --runs gecersiz_testi --out ~/rk6_results/soru1_gecersiz   # geçersiz ölçüm denemesi
ros2 run rk6_thermal soru1_esik_analizi --out ~/rk6_results/soru1_esik_analizi   # çevrimdışı benzetim
python3 "$DEPO/ros2_ws/src/rk6_thermal/scripts/esik_ince_tarama.py" --out ~/rk6_results/soru1_esik_ince_tarama
ros2 run rk6_thermal durum_diyagrami --out "$DEPO/rapor/sonuclar/soru1_durum_diyagrami"
cd "$DEPO/ros2_ws/src/rk6_thermal" && python3 -m pytest -q test         # birim testleri (138 test, ROS gerektirmez)
```

`soru1_ozet` bir klasördeki bütün `soru1_kosu_*.json` dosyalarını toplar; ek denemeleri ayrı `--out` klasörüne yazın. Geçersiz ölçüm denemesi `soru1_kosu_gecersiz_testi.*` yazar; rapordaki `soru1_gecersiz_testi.*` bu koşunun sonucudur (`run_id` = `gecersiz_testi`). Her koşunun JSON/MD'sinde kod özeti (`rk6_thermal/*.py` sha256, ilk 12 karakter) ve tarih var; özet, koşu loglarından eklem hız sınırı aşımı (`out of limits`), Traceback ve node'ların hatalı çıkışını sayar. `soru1_degerlendir` her koşuyu en çok `--timeout` kadar bekler (varsayılan 1500 s, duvar saati); simülasyon / duvar saati oranı yaklaşık 0,15'in altına düşerse tam koşu bu sınıra takılır, argümanla büyütülür. Çevrimdışı araçlar (`soru1_esik_analizi`, `esik_ince_tarama.py`, `durum_diyagrami`) çıktı klasörünü kendileri oluşturur.

## Sonuçlar (2026-12-14, kod özeti `97877287541c`, sanal sensör düğümü, Gazebo Jetty yalnız sunucu, WSL2)

Bu bölümdeki Gazebo koşuları (5 değerlendirme, eşik yakını, geçersiz ölçüm, seed 7, eklenti, sanal sensör / eklenti karşılaştırması) 14 Aralık 2026'da 07:53–08:47 arasında, tek tek ve birer kez yapıldı; hiçbir koşu tekrarlanmadı. Tablolar `rapor/sonuclar/soru1_*` dosyalarında. Özet: [`soru1_ozet.md`](../../../rapor/sonuclar/soru1_ozet.md), koşular: `soru1_kosu_1..5.csv/.md/.json`.

**Kod özeti.** Rapor koşuları, video kaydı ve depodaki kod aynı özettedir: `97877287541c` (`rk6_thermal/rk6_thermal/*.py`, 18 dosya, sha256'nın ilk 12 karakteri). Değer her koşunun JSON/MD dosyasında ve video kaydının sonuç dosyasında yazılıdır; özet bütün `.py` dosyalarını kapsadığı için video araçlarından biri değişse de değişir.

**Önceki sonuçlar (arşiv).** 13 Aralık'ta kod özeti `6bd0b3742960` ile alınan özgün sonuçların bütün dosyaları (46 dosya) eski adlarıyla [`rapor/sonuclar/soru1_onceki_6bd0b3742960/`](../../../rapor/sonuclar/soru1_onceki_6bd0b3742960) klasöründe duruyor. Yenilenme nedeni: o koşulardan sonra hareket kodu değişti (tepe hız sınırı, zaman aşımı kuralı, başarısız hareketten sonra eklem durumunun tazelenmesi; yukarıda "Hareket kuralı", ayrıntı [Bilinen notlar](#bilinen-notlar)) ve rapor sayıları teslim edilen kodla aynı özette olsun diye bütün koşular yeniden yapıldı. Sınıflandırma iki kümede aynı: 40/40, eşik yakını 8/8 ve 6/6, geçersiz ölçüm 3/3, seed 7 ve eklenti 8/8; sensör modeli, eşikler ve ölçüm filtresi değişmedi. Değişen hareket süresi: ortalama görev 203,7 → 211,9 s simülasyon (duvar saati 251,3 → 255,8 s), çok soğuk tepkisi 12,1 → 13,7 s, çok sıcak tepkisi 8,6 → 9,8 s; çünkü uyarı pozuna uzun `joint1` dönüşleri uzadı (yerleşim 1'de 3,0 → 5,63 s). Aradaki özetler (`e4c9e91cd4f7`, `6d8010a10153`, `55e5cc70a963`) ara sürümlerdir; sonuç dosyaları depoda yoktur.

**5 yerleşim, 5 koşu, 40 küp** (`ros2 run rk6_thermal soru1_degerlendir`, gürültü tohumu = koşu no):

| Koşu | Yerleşim | Doğru | Görev süresi sim [s] | Duvar saati [s] | Alma hatası | Bırakma hatası | Hız sınırı aşımı (log) |
|---|---|---|---|---|---|---|---|
| 1 | yerlesim_1 | 8/8 | 214,56 | 255,63 | 0 | 0 | 0 |
| 2 | yerlesim_2 | 8/8 | 213,24 | 257,19 | 0 | 0 | 0 |
| 3 | yerlesim_3 | 8/8 | 213,25 | 259,87 | 0 | 0 | 0 |
| 4 | yerlesim_4 | 8/8 | 212,34 | 256,59 | 0 | 0 | 0 |
| 5 | yerlesim_5 | 8/8 | 205,93 | 249,65 | 0 | 0 | 0 |
| **Toplam** | | **40/40 (%100)** | ort. 211,9 | ort. 255,8 | 0 | 0 | 0 |

- Görev süresi: kontrolcüler hazır olduktan sonra (oda sıcaklığı ölçümü dahil) ilk küpe gidişten home dönüşüne kadar; küp başına ortalama 26,5 s simülasyon zamanı. Simülasyon 0,82–0,84× gerçek zamanlı koştu. 10 koşunun hepsinde hareket hatası 0.
- Görev süresi (sim) oturumdan oturuma birkaç saniye oynar; sınıflandırma etkilenmez. Aynı yerleşim ve tohumlarla ara sürümde (`55e5cc70a963`, depoda yok) alınan kümenin ortalaması 211,6 s idi (yerleşim başına fark en çok %0,4). Özgün kodla 13 Aralık'ta yerleşim 3 ve aynı tohumla yapılan dört tekrar koşusu da 206,5–213,5 s vermişti (o günkü rapor koşusu 203,5 s; bu belgenin önceki sürümünden, dosyaları depoda yok). Video kaydı düzeltmesi sırasında yerleşim 1 ile teslim koduyla yapılan iki tam koşu ise 220,12 ve 220,46 s sürdü (rapor koşusu 1: 214,56 s). O aşamanın A/B ölçümüne göre fark koddan değil, Python kaynaklarının `/mnt/c` üzerinden çalışmasından geliyor: `rclpy` logger her log satırında çağıran dosyanın yolunu çözüyor (`/mnt/c`'de 13–15 ms, ext4'te 0,01 ms); aynı oturumda yeni kodun ext4 kopyası 215,75 s, eski kodun ext4 kopyası 216,15 s verdi. Gecikmenin o oturumda neden daha büyük olduğu araştırılmadı; bu koşular rapor dosyalarına eklenmedi.
- Kameralı video kaydında aynı yerleşim 190,44 s simülasyon / 843,57 s duvar saati sürdü (oran 0,226): kodun duvar saatiyle geçen kısımları simülasyon yavaşken simülasyon zamanında kısalır (ayrıntı [`video/KURGU-NOTU.md`](../../../video/KURGU-NOTU.md), "Sayılar ve kaynakları").
- Karışıklık matrisi köşegen: 10 çok soğuk, 5 soğuk, 10 ılık, 5 sıcak, 10 çok sıcak. Yerleşimlerde en yakın eşiğe uzaklık 2–5 °C (yerleşim 2 ve 5'te 2 °C).
- Ham temas okuması beklenen %3,75 kadar ortama doğru sapıyor (95 → 92,23; −22 → −20,37 °C); düzeltilmiş tahminin gerçek sıcaklıktan farkı ortalama +0,025 °C, en çok 0,133 °C (40 küp; en büyük fark koşu 1'deki 85 °C küpte, tahmin 84,87). Görev başında ölçülen oda sıcaklığı 20,01–20,03 °C.
- Oturma süresi (ilk geçerli örnekten oturmaya) 1,00–1,70 s, ortalama 1,20 s; karar penceresindeki standart sapma 0,013–0,197 °C (büyükleri 90 ve 95 °C küplerde, NTC sıcakta yatıklaştığı için). Değerlendirme küplerinin hiçbiri eşiğe 0,5 °C'den yakın tahmin edilmediği için ölçüm uzatılmadı.
- Taşınan 20 küp hedef yuvaya ortalama 0,8 mm, en fazla 1,1 mm uzakta kaldı; uyarı verilen 20 küp yerinden kıpırdamadı (0,0 mm). Konumlar Gazebo'dan okundu.
- Tepki süreleri (tepki durumunda kalınan süre, sim; ortalama ve en kısa–en uzun):

  | Karar | n | Tepki durumunda süre [s] | Küp başına toplam [s] |
  |---|---|---|---|
  | Çok soğuk | 10 | 13,7 (12,2–14,8) | 27,3 |
  | Soğuk | 5 | 13,6 (13,4–14,2) | 26,6 |
  | Ilık | 10 | 14,2 (14,0–14,9) | 27,0 |
  | Sıcak | 5 | 10,4 (9,9–11,2) | 23,4 |
  | Çok sıcak | 10 | 9,8 (8,3–11,3) | 23,2 |

  En kısa tepki yine çok sıcak, ama sıcakla arası daraldı (özgün kümede 8,6 ve 10,0 s). Hız çarpanı 2 olsa da tepki süresi yarıya inmez: hızlı olan kısım gripper'ın açılması ve küpten geri çekilmedir; uyarı pozuna uzun eklem dönüşü tepe hız sınırına (1,0 rad/s) takılır ve süresi küpün açısına bağlıdır (çok sıcakta 8,3–11,3 s aralığının nedeni).
- Bu bölümdeki 10 koşunun loglarında eklem hız sınırı aşımı (`out of limits`) 0, Traceback 0, `zaman asimi` 0, rk6_thermal node'larının hatalı çıkışı 0 (loglar bu belge yazılırken yeniden sayıldı). Launch kapanırken gz sim / ros_gz_bridge'in −11/−15 kodlu çıkışı sürüyor (sonuçlar daha önce yazılır). Daha zor koşullarda (iki simülasyon birden, kameralı kayıt, zorlanmış hata yolu) görülenler: [Bilinen notlar](#bilinen-notlar).

**Eşik yakını denemeleri** ([`soru1_esik_ozet.md`](../../../rapor/sonuclar/soru1_esik_ozet.md); değerlendirmeye katılmaz):

| Yerleşim | Küpler | Doğru | Not |
|---|---|---|---|
| `esik_testi` | her eşiğin iki yanında 0,5 °C (−0,5 … 50,5) | 8/8 | 14,5 °C küpün (`e15_alt`) tahmini (14,52) eşiğe 0,5 °C'den yakın olduğu için ölçüm 2 s'ye uzatıldı |
| `esik_denetim` | −1, −0,5, 14,5, 30,5, 51, 51,5 (denetimdeki yerleşimin aynısı) | 6/6 | eski kodla denetimde 0/6; ham okumalar ortama doğru kayık (51,5 → 50,29; −0,5 → 0,26 °C), doğru sınıf düzeltmeden sonra çıkıyor; bu koşuda ölçüm uzatılan küp yok |

Hangi küpte ölçümün uzatıldığı koşudan koşuya değişir: eşiğe tam 0,5 °C uzaktaki küplerin tahmini 0,5 °C'lik bandın kenarına düşer, hangi tarafta kalacağını gürültü belirler. Bu kümede `esik_denetim`'deki 14,5 °C küpün tahmini 14,499 °C çıktı (bandın hemen dışı). Arşivdeki özgün kümede `esik_testi`'nde 49,5 °C, `esik_denetim`'de 14,5 °C küpte ölçüm uzatılmıştı. Sınıflar iki kümede de aynı ve doğru. Görev süreleri: `esik_testi` 215,39 s simülasyon / 265,62 s duvar saati, `esik_denetim` 159,62 / 189,34 s; tahmin hatası ortalama +0,008 °C, en çok 0,065 °C (14 küp).

**Çevrimdışı eşik analizi** ([`soru1_esik_analizi.md`](../../../rapor/sonuclar/soru1_esik_analizi.md), `.png`; ince tarama [`soru1_esik_ince_tarama.md`](../../../rapor/sonuclar/soru1_esik_ince_tarama.md)): aynı ısıl model, ADC gürültüsü, NTC çevirici ve karar kodu ROS'suz, her sıcaklıkta 20 (ince taramada 40) gürültü tohumuyla. **Bu bir benzetimdir, Gazebo ölçümü değildir.** Eski yöntem her eşiğin ortamdan (20 °C) uzak tarafında, eşiğe göre 0,7–1,6 °C genişliğinde bir bantta (≈ 0,5 °C histerezis + |eşik − 20| × 0,0375) her tohumda yanlış karar veriyor (örnek: 50 °C eşiğinde +0,1 … +1 °C hepsi 0/20, +2 °C doğru); yeni yöntem ±0,1 °C'ye kadar taranan bütün sapmalarda hatasız. Gazebo'daki 14 eşik yakını küpten bu kümede yalnız 1'inde (`esik_testi`, 14,5 °C) ölçüm uzatıldı; diğerlerinin tahmini banda girmedi (en yakını eşiğe 0,501 °C). İnce taramada (40 tohum) hata yalnız eşiğin 0,03 °C ve daha az altındaki küplerde görülüyor (örnek: 50 °C eşiğinin 0,03 °C altında 23/40, 0,01 °C altında 0/40 doğru); eşiğin üstünde +0,01 °C'de bile hatasız. Yani simülasyondaki kalan belirsiz bant tek taraflı, eşiğin hemen altında ~0,03 °C genişliğinde (−0,01 °C: 0–1/40, −0,02 °C: 6–20/40, −0,03 °C: 23–39/40 doğru). Kalan belirsizliğin kaynağı NTC tolerans hatalarının ve nicemlemenin bıraktığı ~+0,02 °C sistematik sapma ile pencere gürültüsü; gerçek donanımda kalibrasyon hatası bu bandı genişletir.

**Geçersiz ölçüm denemesi** ([`soru1_gecersiz_testi.md`](../../../rapor/sonuclar/soru1_gecersiz_testi.md), `layout:=gecersiz_testi`): yerleşimde orada küp olmayan bir "boş" hedef var. Sonuç iki ayrı sayıyla: **küp sınıflama 2/2** (8 °C soğuk, 60 °C çok sıcak) ve **geçersiz ölçüm tespiti 1/1** (boş hedef, 2 dokunuş denemesi). Boş hedefte parmaklar en yakın küpten 160,2 / 172,0 mm uzaktaydı; birinci dokunuşta 109, ikincide 109 örneğin (toplam 218) hiçbiri geçerli değildi (`status` = `NESNE_YOK`). Durum makinesi `DOKUN_OLC → GECERSIZ → YAKLAS` (tekrar) `→ DOKUN_OLC → GECERSIZ → SEC` (atla) yolunu izledi ve iki kez `/thermal/warning` yayınladı. Görev 97,42 s simülasyon, 117,83 s duvar saati.

**Rastgele yerleşim** (`seed:=7`, [`soru1_rastgele_seed7.md`](../../../rapor/sonuclar/soru1_rastgele_seed7.md), çözülmüş yerleşim `soru1_rastgele_seed7_yerlesim.yaml`; aynı seed aynı konumları üretiyor; yerleşim dosyası arşivdekiyle bayt bayt aynı): yerleşim 1'in küpleri aday yuvalara rastgele dağıtıldı, gürültü tohumu 7; 8/8 doğru, 211,45 s simülasyon, 255,16 s duvar saati, alma/bırakma hatası 0. Özete katılmadı.

**Gazebo C++ eklentisiyle tam koşu** (`sensor_source:=gazebo`, yerleşim 1, [`soru1_gazebo_eklentisi_kosu.md`](../../../rapor/sonuclar/soru1_gazebo_eklentisi_kosu.md)): 8/8 doğru, 214,09 s simülasyon, 255,97 s duvar saati, alma/bırakma hatası 0. Ham okumalar sanal sensör düğümününkilere (koşu 1) yakın: en büyük fark 85 °C küpte 0,20 °C (eklenti 82,64, sanal sensör 82,44 °C), öteki yedi küpte en çok 0,05 °C (ör. −18 °C: −16,56 ve −16,52 °C). Kararlar aynı. İki koşunun gürültü tohumu farklıdır (31 ve 1).

**Sanal sensör ile Gazebo eklentisinin karşılaştırması** ([`soru1_sensor_karsilastirma.md`](../../../rapor/sonuclar/soru1_sensor_karsilastirma.md)): aynı simülasyonda (yerleşim 1, yalnız ölçüm turu) iki kaynak yan yana yayınladı; 14 Aralık'ta `scripts/sensor_karsilastir.sh` ile yeniden koşturuldu (tek koşu). Eşleşen 2788 örnekte eleman sıcaklığı farkı ortalama 0,074 °C (%95: 0,18 °C; en çok 12,4 °C sol, 12,6 °C sağ), 50 mm altındaki mesafe farkı ortalama 0,52 mm (en çok 5,1 mm), ADC farkı ortalama 0,95 / 0,99 LSB (en çok 102 / 100 LSB), temas bayrağı farkı ortalama 0,004 (örneklerin yaklaşık %99,6'sında aynı).

Bu sayılar 13 Aralık'taki ilk karşılaştırmadan kötü (arşivdeki dosya: 2708 örnek, ortalama 0,031 °C, %95 0,11 °C, en çok 1,74 °C; mesafe 0,23 mm, en çok 2,4 mm). Sensör kodu iki koşu arasında değişmedi. İki kayıt dosyası çevrimdışı incelendi: ortalama farkı kayıt fazı açıklıyor (düğüm örneği ilk kayıtta eklenti örneğinden 10 ms, bu kayıtta 40 ms sonra geliyor ve araç en yakın örneği eşliyor; iki seri aynı anlara enterpolasyonla getirilince ortalama fark iki kayıtta eşit: 0,051 ve 0,047 °C). Büyük farklar yalnız dokunma geçişlerinde: 0,5 °C üstü 39 örnek 6 olayda, 5 °C üstü 3 örnek tek olayda (85 °C küpe dokunma). En büyük fark temasın görülme anındaki gecikmeden geliyor (iki kayıt dosyasından ölçüldü): sanal sensör düğümü teması eklentiden ilk kayıtta 10–60 ms, bu kayıtta −11 ile 90 ms sonra gördü; 90 ms'lik gecikme 85 °C küpte. O küpte eleman temasla 50 ms'de yaklaşık 12 °C ısındığı için (eklenti 41,7 → 53,3 °C) gecikme o anda 12,4 °C fark yapıyor; fark 0,3 s içinde 2,4 °C'ye iniyor ve iki eğri aynı biçimde, yalnız kaymış. Gecikmenin koşudan koşuya neden değiştiği simülasyonda yeniden sınanmadı (tek koşu). Kararlar etkilenmedi: eklentiyle tam koşu (yukarıda) 8/8 doğru ve her küpte sanal sensör koşusuyla (koşu 1) aynı sınıfı verdi; bu karşılaştırma koşusunda kararı eklenti verdi, ölçüm turu 8/8 doğru. Karşılaştırma ham sensör sinyallerini kapsar, karar kodundan bağımsızdır; kararı etkileyen oturmuş okumalar için yukarıdaki eklenti koşusuna bakılmalı.

Ölçüm betikleri [`scripts/`](scripts) klasöründe: `erisim_testi.py` (IK erişim taraması), `esik_ince_tarama.py`, `sensor_karsilastir.sh` + `sensor_kayit.py` + `sensor_analiz.py` (sanal sensör / Gazebo eklentisi karşılaştırması).

## Vize sonrası değişiklikler (vize: commit `638086f`)

- **Robot:** aynı 6 DoF kol ve gripper. Her iki parmak pedinin iç yüzüne birer sensör linki (`gripper_<side>_tip_sensor`, küçük altın kare, çarpışmasız) eklendi; `thermal:=true` olmadan vize modeli değişmez.
- `rk6_description/gazebo.launch.py`: `gui:=false` (yalnız sunucu), `thermal`, `thermal_source` argümanları.
- Yeni paketler: `rk6_thermal` (sanal sensör, NTC çevirici, monitör, durum makineli karar düğümü, yerleşimler, değerlendirme, video araçları), `rk6_fingertip_thermometer` (aynı modelin Gazebo C++ eklentisi), `rk6_ir_thermometer` (ilk denenen temassız IR termometre; kullanıcı kuralı gereği gripper'dan çıkarıldı, kullanılmıyor).
- `rk6_manipulation` (IK, kavrama) ve `rk6_control` vizeden değişmeden kullanılıyor (`git diff 638086f` bu iki pakette boş).
- İlk rapor koşularından sonra eklenenler (2026-12-14, hepsi `rk6_thermal` içinde): [`rk6_thermal/hiz_siniri.py`](rk6_thermal/hiz_siniri.py) (tepe hız sınırı, zaman aşımı kuralı, `DurmaIzleyici`, `ZamanAsimliIstemci`; ROS gerektirmez), `ros_util.py`'de kapanış düzeltmesi, `thermal_pick.py`'de bu sarmalayıcıların kullanımı ve beş yeni test dosyası: `test_hiz_siniri.py` (27 test), `test_ros_util.py` (11), `test_demo_recorder.py` (5), `test_durum_diyagrami.py` (4), `test_esik_cikti.py` (3). Toplam 138 birim testi. Vize paketleri bu değişikliklerde de aynı kaldı.

## Önceki ölçümler (C++ eklentisiyle, 2026-12-05/06)

Bu bölüm sanal sensör düğümünden önce, aynı modeli çalıştıran Gazebo eklentisiyle 6 küplü eski dünyada ölçüldü ([`rapor/sonuclar/parmak_*`](../../../rapor/sonuclar)). Eski 6 küp `config/yerlesimler/eski_alti_kup.yaml` dosyasında korunuyor.

- **Dokunarak ölçüm:** altı küpün altısı doğru kademede, okuma ~1,0 s'de oturdu (−18 → −16,56; 6 → 6,52; 24 → 23,88; 31 → 30,58; 42 → 41,15; 85 → 82,54 °C).
- **Mesafe testi** (eski τ_temas 0,6 s, τ_ortam 10 s ile): 85 °C küp için 2 mm'de dengede 59,4, 8,5 mm'de 45,0, 20 mm ve üstünde 20,00 °C.

## Demo videosu

Soru 1 videosu: [`video/rk6_final_soru1_demo.mp4`](../../../video/rk6_final_soru1_demo.mp4) (v3, 113 s; yerleşim 1, 8 küp, sanal sensör düğümü, durum makinesi). 14 Aralık'ta teslim koduyla (`97877287541c`) alınan yeni kayıttan kurgulandı: kayıtta 8/8 doğru, hareket hatası 0, görev 190,44 s simülasyon / 843,57 s duvar saati. Sonuç kartındaki ortalama görev süresi (211,9 s) ve durum kartındaki boş hedef testi sayısı (218) `rapor/sonuclar` dosyalarından okunur. 5 koşuluk tablo, küp kartları ve oturma kuralı sayıları artık kartlarda yok; bu belgede ve `rapor/sonuclar` dosyalarında duruyor. Önceki sürümler arşiv olarak duruyor: `video/rk6_final_soru1_demo_v1.mp4` (94 s) ve `video/rk6_final_soru1_demo_v2.mp4` (106 s; hız sınırından önceki kayıt, karar ve hareket kodu özgün koşularla aynı). Kurgu, ekrandaki sayıların kaynakları, karttan çıkarılanlar ve üretim komutları: [`video/KURGU-NOTU.md`](../../../video/KURGU-NOTU.md) ("Soru 1 demo videosu" bölümü). Kısaca: `ros2 launch rk6_thermal thermal_record.launch.py` (varsayılan `layout:=yerlesim_1`, genel bakış kameralı, pencere açmaz), ardından `python3 -m rk6_thermal.compose_video` ve `python3 -m rk6_thermal.mix_audio`, en son Windows'ta FFmpeg. Bu komutlar argümansız çalışmaz (`compose_video` için `--summary` zorunlu, üç aracın varsayılan dizinleri birbirini tutmuyor); tam komutlar KURGU-NOTU'nda, "Soru 1 demo videosu" bölümünün "Nasıl üretildi" başlığında.

Eski [`video/rk6_final_demo.mp4`](../../../video/rk6_final_demo.mp4) 6 küplü eski dünyayla ve Gazebo eklentisiyle kaydedilmişti; arşiv olarak duruyor (`layout:=eski_alti_kup`). Bugünkü `compose_video` onu yeniden üretmez (KURGU-NOTU'na göre git geçmişindeki sürüm gerekir).

## Bilinen notlar

- Tüm değerlendirme koşuları `gui:=false` ile yapıldı; tepkiler ekranda izlenerek **denetlenmedi**. Davranış farkı durum geçişleri, `/thermal/warning` kayıtları ve Gazebo'dan okunan küp konumlarıyla doğrulandı. Pencereli çalıştırma bir kez, yalnız ilk iki küp için denendi (2026-12-14, `gui:=true show_camera:=true`): iki küp 76 s'de bitti (ikisi de çok soğuk; uyarı pozu ve home tamamlandı), simülasyon / duvar saati oranı 0,97, logda `zaman asimi` 0, `out of limits` 0, Traceback 0. Gazebo arayüz süreci çalıştı, ama pencerelerin ekranda gerçekten göründüğü gözle doğrulanmadı; tam tur pencereli denenmedi. Bu denemede süreç grubuna SIGINT ile kapanışta `gazebo-1` 139 koduyla çıktı; rk6_thermal düğümleri temiz kapandı.
- Model tek düğümlü: küplerin sıcaklığı zamanla değişmiyor, dokunulan küp parmağı ısıtıp soğutsa da kendisi soğumuyor/ısınmıyor.
- Bu makinede `gz sim --headless-rendering` her kamerada Ogre'de çöküyor; `gui:=false` (yalnız sunucu) sorunsuz.
- Kapanışta köprüler `-11` ile (10 rapor koşusunun loglarında 20 kez `-11`, bir kez `-6`: "double free or corruption"), `exit_on_done` ile kapanan koşularda `gazebo-1` `-15` ile çıkıyor (launch, SIGINT'ten 5 s sonra SIGTERM yolluyor); hepsi görev bitip sonuçlar yazıldıktan sonra oluyor. Rapor koşularının loglarında rk6_thermal node'ları Traceback'siz çıktı.
- **Hız sınırı aşımı (`out of limits`): ne görüldü, neden, ne düzeltildi.** 13 Aralık'taki son denetimde iki koşunun logunda birer `gz_ros_control` `out of limits` satırı görüldü: ikisi de `joint1` için, çok soğuk tepkisinde soğuk uyarı pozuna dönerken. Hareket tamamlandı, küp doğru sınıflandı. Neden 14 Aralık'ta ölçüldü. Eklem limitleyicisi konum komutunun bir kontrol adımındaki değişimini hız sınırı × nominal periyot ile sınırlar (2,0 rad/s × 10 ms = 0,02 rad). Makine yüklüyken iki kontrolcü güncellemesi arasındaki simülasyon süresi 10 ms yerine 19 ms'ye kadar çıkıyor; komut zamana göre örneklendiği için hız sınırının altındaki 1,5 rad/s'lik komut 15 ms'lik aralıkta 0,0225 rad'lık adım veriyor. Hata yüke bağlı: tek simülasyonda 3 koşuda 0; iki simülasyon aynı anda koşarken, ilk küpe kadar yapılan 16 koşunun 7'sinde birer satır. Güncelleme aralığının neden kaydığı kaynak koddan doğrulanmadı, yalnız ölçüldü. Düzeltme: komutun tepe eklem hızı 0,8 rad/s (hızlı tepkilerde 1,0 rad/s) ile sınırlandı; limit artık ancak 25 ms'den (20 ms'den) uzun aralıkta aşılır. Kabul testi, aynı iki simülasyon koşuluyla: ilk küpe kadar 22 koşuda ve görev bitene kadar süren 2 koşuda 0 satır; en büyük komut adımı ilk küp koşularında 0,0225 rad'dan 0,0120 rad'a, tam koşularda 0,0230 rad'dan 0,0131 rad'a indi (sınır 0,0200). Teslim koduyla 10 rapor koşusunun ve video kaydının loglarında da 0 satır. Hızlı tepkilerin payı ince: 20 ms'ye karşı, iki simülasyonla görev sırasında ölçülen en uzun aralık 19 ms; daha ağır yükte denenmedi.
- **Video kaydında zaman aşımı ve düzeltmesi.** Hız sınırından sonra alınan ilk video kaydı (ara sürüm `55e5cc70a963`) kullanılamadı. Kameralar açıkken simülasyon / duvar saati oranı 0,22'ye düştü; yörünge sonucu "süre + 15 s" duvar saatiyle beklendiği için dört uyarı pozu hareketinin üçü (4,5–5,6 s'ye uzamış olanlar) zaman aşımıyla iptal edildi; dördüncüsü (3,98 s) sınıra yakın bitti. Ardından güvenli bırakma hareketi eski (bayat) eklem durumundan planlandı; logda 19 `out of limits` satırı çıktı (o aşamanın dökümüyle 16'sı bayat eklem durumundan, 3'ü iptal anından) ve kol sınır hızında (2,0 rad/s) küpe doğru savruldu. Sınıflandırma yine 8/8 idi. Değerlendirme koşuları 0,81–0,84 oranında koştuğu için bunu göstermemişti. Düzeltmeler "Hareket kuralı" başlığında: yeni zaman aşımı kuralı, başarısız hareketten sonra eklem durumunun tazelenmesi, elde nesne yokken kolun yere inmemesi. Yeni kayıtta (teslim kodu, oran 0,226): 8/8, hareket hatası 0, logda `zaman asimi` 0, `out of limits` 0, Traceback 0; dört uyarı pozu hareketi duvar saatiyle 17,5–24,6 s sürdü, eski kuralla üçü yine düşerdi.
- **Zorlanmış hata yolu denemesi (tek koşu).** Kod değiştirilmeden, zaman aşımı parametreleri eski kurala çekilerek (`min_sim_rate` = 1,0; kayıt launch dosyasının depo dışındaki geçici bir kopyasıyla, depodaki launch dosyaları bu parametreyi argüman olarak almaz) kameralı koşulda 2 gerçek zaman aşımı üretildi. Kol iptalden 0,23 ve 0,14 s (sim) sonra durdu, eklem durumu tazelendi (plandan sapma 2,78 ve 2,60 rad), kurtarma bitti ve sonraki küplere gerçek konumdan gidildi. İptalden sonra en büyük eklem hızı 0,80 rad/s (düzeltmeden önce 1,99–2,00); küpler en çok 0,04 mm oynadı; Traceback 0. **Kalan:** hareket halindeki bir yörünge iptal edilince iptal anında 1 `out of limits` satırı çıkıyor (2 iptalde 2 satır): kontrolcü kolu bulunduğu yerde tutar ve bu tek adım 0,04 rad'dır (sınır 0,02). İptali `rk6_control` gönderir, tutma adımı kontrolcüdedir; ikisi de `rk6_thermal` dışında olduğu için kapatılamadı. Kol savrulmaz. Yeni zaman aşımı kuralıyla iptal ancak oran yaklaşık 0,08'in altına düşerse ya da gerçek bir arızada olur; rapor koşularında ve video kaydında hiç olmadı.
- **Kapanış Traceback'leri.** 13 Aralık'ta bir koşunun kendi kapanışında `virtual_thermometer`, `RuntimeError: Unable to convert call argument '0' to Python object` ile 1 koduyla çıkmıştı (sonuç dosyaları daha önce yazılmıştı). Neden: SIGINT, rclpy bir mesajı Python nesnesine çevirirken gelirse hata böyle görünür. `ros_util.spin_until_shutdown` artık `KeyboardInterrupt` ve dış kapanışı sessiz geçer; başka bir istisnada bağlamın kapanmasını en çok 1 s bekler, kapanırsa yutar, kapanmazsa yeniden fırlatır. Bu hata launch içinde yeniden üretilemedi; düzeltme ayrı bir deneme düğümüyle (eski kod 100 denemenin 8'inde Traceback, yeni kod 140 denemede 0) ve hata enjeksiyonlu birim testleriyle doğrulandı. Video kayıt düğümü `demo_recorder` da kapanışta `RCLError` Traceback'i veriyordu (düzeltmeden önce 2 kapanışın 2'sinde); aynı kapanış yoluna alındı, sonra 3 kapanışın 3'ünde temiz. 14 Aralık rapor koşularının loglarında Traceback 0.
- **Ctrl+C ile kapatma.** Gerçek terminalde Ctrl+C denenmedi; bütün denemeler süreç grubuna SIGINT ile yapıldı (görev sürerken, ilk küpten sonra). Bu belgenin önceki sürümünde yazan dört düğümdeki `KeyboardInterrupt` Traceback'i 14 Aralık denemelerinde görülmedi (hız sınırı düzeltmesinden önce 16, sonra 22 koşuda 0). Yeniden üretilemediği için "düzeltildi" denemez; "görülmedi". "Sonuç klasörü boş kaldı ya da yalnız `.csv`" gözlemi de görülmedi: bu 38 koşunun hepsinde üç sonuç dosyası yazıldı. Launch çıkış kodu yalnız son 6 koşuda ölçüldü (0). Düzeltmeden önce 16 koşunun 1'inde `thermal_pick` görev thread'i `RCLError: Failed to publish` Traceback'i verdi; artık bağlam kapalıyken gelen istisna görev iptaline çevriliyor (sonra 22 koşuda 0; deterministik üretimi ve birim testi yok). Görev sürerken kapatılan koşuda görülebilecek satırlar: `Sonuc beklenirken zaman asimi` (hareket ortasında kesilince `rk6_control` basar; hata değildir), `Failed to publish log message to rosout`, `parameter_bridge` `-11`, gz sim `-15`. Tam sonuç için yine en güvenlisi görevin bitmesini beklemek ya da `soru1_degerlendir` kullanmak.
- **Açıklanamayan tek olay.** Düzeltmeden sonraki 28 Ctrl+C benzeri kapanışın 1'inde `ntc_converter` SIGINT ve SIGTERM'e yanıt vermedi; launch 15 s sonra SIGKILL ile kapattı (çıkış `-9`). O koşuda sistem genelinde yaklaşık 2,4 s'lik bir takılma izi vardı. Neden bulunamadı; ayrı deneme düğümüyle 480 denemede yinelenmedi, değişikliklerle ilgisi ne doğrulandı ne dışlandı.
- **Kapanıştan sonra kalan `gz-sim-main`.** `exit_on_done:=true` ile kendi kapanan launch'tan sonra Gazebo sunucusu, launch'ın dışında başka bir ROS düğümü bağlıyken çalışır kalabiliyor: yalnız dinleyen bir ölçüm düğümü açıkken 1 koşunun 1'inde kaldı (önceki aşamada 4 koşunun 4'ünde), launch çıktıktan 10 s sonra hâlâ çalışıyordu. Değerlendirme komutu tek başına çalışırken 3 koşunun 3'ünde ve 10 rapor koşusunda kalmadı. `ros2 topic echo` ya da RViz açıkken denenmedi; neden kaynak koddan doğrulanmadı. Kontrol: `pgrep -a -f gz-sim-main`. Temizlik (başka simülasyon çalışmıyorken; bütün Gazebo sunucularını kapatır): `pkill -INT -f gz-sim-main; sleep 5; pkill -KILL -f gz-sim-main` ([Kılavuz §4](../../../CALISTIRMA_KILAVUZU.md#4-sorun-giderme)).
- Gerçek donanımda temas kaybı katsayısı k ve NTC tolerans hataları kalibrasyonla bulunmalı; simülasyonda k sensör modelinden alındı (0,0375), bu yüzden düzeltme simülasyonda neredeyse kusursuz.
