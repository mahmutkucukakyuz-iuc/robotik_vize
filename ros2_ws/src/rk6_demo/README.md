# rk6_demo: canlı demo paneli

Final projesinin iki sorusunu tarayıcıdaki tek bir sayfadan başlatır; robotu Gazebo ve RViz pencerelerinde izlersiniz. Sunumdaki canlı demo ve elle sürüş turu için yazıldı. Panel yalnız var olan launch dosyalarını ve araçları çalıştırır; `rk6_thermal`, `rk6_mapping` ve vize paketlerinin kodu değişmedi (Soru 1 kod özeti `97877287541c` aynı kalır, çünkü panel ayrı pakette).

## Başlatma

**Windows (WSL):** depo kökündeki `demo_paneli.cmd` dosyasına çift tıklayın. Panel WSL'de başlar, birkaç saniye sonra tarayıcı `http://127.0.0.1:8765` adresini açar. Kapatmak için o siyah pencerede Ctrl+C: panel, açık simülasyonu da kapatır. WSL dağıtımının adı `Ubuntu-26.04` değilse önce `set RK6_WSL=<ad>`.

**Linux ya da WSL terminali:**

```bash
source ~/rt_final_ws/install/setup.bash
ros2 run rk6_demo demo_paneli            # sonra tarayıcıda http://127.0.0.1:8765
```

Adres olarak `localhost` değil `127.0.0.1` yazın: Windows'ta `localhost` önce IPv6'yı dener ve WSL'e giden her istek yaklaşık 2 s gecikir (ölçüldü: `localhost` ~2000 ms, `127.0.0.1` ~8 ms). Sayfa `localhost` ile açılırsa kendisi `127.0.0.1`'e geçer.

**Derleme** (bir kez; çalışma alanı yoksa önce [Kılavuz §0.1](../../../CALISTIRMA_KILAVUZU.md#01-final-çalışma-alanı-rt_final_ws)):

```bash
cd ~/rt_final_ws && colcon build --symlink-install --packages-up-to rk6_demo
```

## Soru 1 sekmesi

- Yerleşim 1–5, istenirse rastgele konum (tohum), sensör kaynağı (kendi düğümümüz ya da Gazebo C++ eklentisi), Gazebo ve bilek kamerası pencereleri seçilir.
- Küplerin sıcaklığı tabloda değiştirilebilir (−25 … 95 °C) ya da küp çıkarılabilir; konumlar yerleşimdeki gibi kalır. Değişiklik varsa panel yerleşimi `rk6_thermal.layout` ile doğrular (erişim, aralık; eşiğe 0,5 °C'den yakın sıcaklık için uyarı) ve çıktı klasörüne `ozel_yerlesim.yaml` yazar. Sayfa her küpün beklenen sınıfını eşiklere göre (0 / 15 / 30 / 50 °C) gösterir.
- Görev sürerken sayfada durum makinesinin anlık durumu, sıradaki küp, parmak ucu sıcaklığı ve ölçümün geçerliliği, uyarılar ve küp küp kararlar (beklenen sınıfla karşılaştırmalı) görünür.
- Seçilemeyen: küplere dokunma sırası ya da "yalnız şu küpe dokun". Bunlar karar düğümünde değişiklik ister ve rapordaki koşuların kod özetini değiştirir; bu yüzden eklenmedi.

## Soru 2 sekmesi

- **Elle sürüş** (PDF'in ana şartı) ya da **otomatik keşif** (bonus) seçilir; Gazebo, RViz ve sürüş kaydı (rosbag2) açılıp kapatılabilir.
- **Sürüş:** ok tuşları ya da W A S D (Q, E ileri dönerek); ekrandaki düğmeler de basılı tutularak kullanılır. Tuş basılıyken robot gider, bırakınca durur; boşluk ve DUR düğmesi robotu durdurur. Hızlar kaydırıcıyla (ileri en çok 0,5 m/s, dönüş 1,5 rad/s). Elle sürüş keşif modunda kapalıdır (ikisi de `/cmd_vel` yayınlar).
- **Ara kontrol:** o anki haritayı kaydedip gerçek planla karşılaştırır ve üst üste çizimi sayfada gösterir (açık mavi: henüz görülmemiş).
- **/map yayınını ölç:** 30 s boyunca yayın hızını ölçer (`ros2 topic info /map -v` ve `ros2 topic hz /map`).
- **Turu bitir:** haritayı kaydeder, önce kayıt sürecini durdurup diske yazmasını bekler, sonra simülasyonu kapatır, kaydı denetler (`ros2 bag info`; okunamazsa `reindex`), haritayı gerçek planla ve sürüşü 8 parametre ayarıyla karşılaştırır. Bunlar [Kılavuz §6.3](../../../CALISTIRMA_KILAVUZU.md#63-elle-sürüş--pdfin-ana-şartı)'teki komutların aynısıdır.
- **Turu bitir ve rapora yaz:** önce `/map` yayınını rapora ölçer, sonra aynı zinciri çıktıları depodaki `rapor/sonuclar/soru2_elle_*` ve `soru2_map_yayini.txt` dosyalarına yazarak çalıştırır. Bu dosyalar zaten varsa üzerine yazmadan önce sorar.

## Çıktılar

Her başlatma `~/rk6_demo/<tarih_saat>_<soru>/` klasörünü açar: `launch.log`, işlem günlükleri, Soru 1 sonuç dosyaları (`soru1_kosu_<tarih>.*`), özel yerleşim, sürüş kaydı (`surus_kaydi/`), ara kontroller ve turun çıktıları. Rapor klasörüne yalnız "rapora yaz" düğmesi yazar. Sayfanın gösterdiği dosyalar yalnız bu iki yerden sunulur.

## Güvenlik ve sınırlar

- Sunucu yalnız bu makineye (`127.0.0.1`) bağlanır. Sayfadan gelen değerler beyaz listeyle ve sayı sınırlarıyla doğrulanır; komutlar liste olarak kurulur, kabuğa (shell) metin gönderilmez.
- Aynı anda tek simülasyon çalışır. Durdurma: panelin başlattığı süreç grubuna SIGINT, kapanmazsa SIGTERM ve SIGKILL. Geride kalan Gazebo süreçleri yalnız bu panelin `GZ_PARTITION` değeriyle aranır; başka oturumların simülasyonlarına dokunulmaz.
- Elle sürüş kilitlenmez (teleop_twist_keyboard son komutu sürdürür, panel sürdürmez): tuş bırakılınca, sayfa arka plana geçince ve sayfadan 0,4 s komut gelmezse robot durur.
- Pencereli çalıştırmada WSL'de GPU ile çizim ayarları (`GALLIUM_DRIVER=d3d12`, `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`) panel tarafından verilir; terminalde zaten tanımlıysa onlar kullanılır.
- `ROS_DOMAIN_ID` panelin başlatıldığı ortamdan gelir; ayrı bir terminalden `ros2 topic echo` ile izlemek için aynı değeri kullanın.

## Denenenler (2026-12-14, WSL Ubuntu-26.04, ROS 2 Lyrical, Gazebo Jetty)

- Windows tarayıcısı WSL'deki panele ulaştı; sayfa açıldı, sekmeler ve tablolar çalıştı.
- Soru 2, elle sürüş, Gazebo ve RViz açık, kayıtlı: harita 5 s'de yayınlandı, simülasyon gerçek zamanlı koştu (Gazebo `real_time_factor` 1,00). Sürüş isteğiyle 4 s'de 1,17 m gidildi; komut kesilince robot 0,1 m içinde durdu, 4 s sonra yeri aynıydı. Sayfada W tuşu basılıyken 0,3 m/s, bırakınca 0.
- Ara kontrol ve `/map` ölçümü (~1,02 Hz) çalıştı.
- Turu bitir (deneme klasörüne), 61 s'lik sürüşle: kayıt 0,5 s'de kapandı, `ros2 bag info` onarımsız okudu, 587 tarama (10 Hz), harita karşılaştırması ve 8 ayarlı parametre karşılaştırması üretildi. İlk sürümde kayıt launch'ın 15 s'lik bekleme süresinde kapanmamış, öldürülmüştü (6 dakikalık sürüşten yalnız 768 tarama kurtarıldı); bu yüzden kayıt artık ayrı ve önce kapatılıyor.
- Soru 1, Gazebo ve kamera pencereleri açık, özel sıcaklıklarla (yerleşim 1'den 4 küp: buz −18, içecek 14,8, kahve 35, ocak 70 °C): 4/4 doğru. 14,8 °C'lik küp için panel önceden "eşiğe yakın" uyarısı verdi, karar SOĞUK (doğru). Görev 133 s.
- Soru 2 otomatik keşif: robot kendiliğinden hareket etti; keşif sürerken elle sürüş ve "turu bitir" istekleri reddedildi.
- Her durdurmadan sonra geride Gazebo, köprü, kayıt ya da RViz süreci kalmadı. Panel `ros2 run` ile çalışırken SIGINT gelince açık simülasyonu ve kaydı düzgün kapattı.
- Hatalı istekler reddedildi: aralık dışı sıcaklık, yerleşimde olmayan küp, sınır dışı hız, simülasyon açıkken ikinci başlatma, izin verilmeyen dosya yolu (`/etc/passwd`).
- Birim testleri: `python3 -m pytest -q test` (22 test, ROS gerekmez).

## Denenmeyenler

- Pencerelerin (Gazebo, RViz, bilek kamerası) ekranda göründüğü gözle doğrulanmadı; süreçlerin açıldığı ve konuların aktığı doğrulandı.
- Bir insanın tuşlarla sürdüğü tam tur yapılmadı. Turu 23 Aralık 2026'da Mahmut'un isteğiyle yapay zekâ yardımcısı sürdü: komutları panelin elle sürüş arayüzüne betikle gönderdi, robotu elle seçilen ara noktalara yöneltti; keşif algoritması kapalıydı. "Rapora yaz" yolu bu turda ilk kez kullanıldı ve çalıştı; parametre karşılaştırması panel erken kapatıldığı için aynı komutla ayrıca çalıştırıldı.
- `demo_paneli.cmd` çift tıkla açılmadı; içindeki WSL komutu aynı biçimde ayrı bir portta denendi.
- Başka bir makinede (hocanın bilgisayarı, Linux) denenmedi.
