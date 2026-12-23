# Soru 2: kullanılan parametreler (2026-12-13, kayıt k7)

Kaynak dosyalar `ros2_ws/src/rk6_mapping/config/` altında. Aşağıdaki içerik, rapor koşusu k7'de kullanılan dosyaların aynısıdır. Önceki rapor koşusu k5'in parametreleri `soru2_k5/soru2_parametreler.md` dosyasında (k5'te bakış noktası parametreleri yoktu).

## Haritalama düğümü (`config/haritalama.yaml`)

```yaml
# Haritalama dugumu (rk6_mapping/haritalama) parametreleri.
# Harita alani config/ortam.yaml 'harita' bolumuyle ayni olmalidir (gercek izgarayla karsilastirma).
haritalama:
  ros__parameters:
    resolution: 0.05        # hucre boyu [m]
    width: 16.0             # harita genisligi [m]
    height: 12.0            # harita yuksekligi [m]
    origin_x: -1.0          # sol alt kose [m]
    origin_y: -1.0
    l_occ: 0.85             # dolu gozlem log-odds artisi  (p = 0.70)
    l_free: -0.4            # bos gozlem log-odds artisi   (p = 0.40)
    l_min: -2.0             # log-odds alt siniri (p = 0.12)
    l_max: 3.5              # log-odds ust siniri (p = 0.97)
    max_range: 10.0         # bu mesafeden uzak donusler engel sayilmaz, isin buraya kadar bos [m]
    beam_step: 1            # isin alt ornekleme (1 = 1440 isinin hepsi, 4 = 360 isin)
    min_incidence_deg: 10.0 # siyirma/karisik piksel filtresi: yuzeye bu acidan dik olmayan donusler atilir (0 = kapali)
    ignore_beam_angles: [-135.0, -45.0, 45.0, 135.0]  # gpu_lidar kamera eki isinlari (olculen sistematik hata), atlanir
    laser_x: 0.0            # base_footprint -> base_scan ofseti (yatay duzlemde)
    laser_y: 0.0
    laser_yaw: 0.0
    publish_rate: 1.0       # /map yayin hizi [Hz]
```

## Keşif düğümü (`config/kesif.yaml`)

```yaml
# Kesif dugumu (rk6_mapping/kesif) parametreleri. mod: 'kesif' (sinir tabanli) ya da 'rota'.
kesif:
  ros__parameters:
    mod: kesif
    # mod: rota icin ornek (koridor -> A -> B -> E -> D -> C):
    rota: [0.0]
    plan_cozunurluk: 0.10      # planlama izgarasi [m]
    robot_yaricap: 0.22        # sisirme yaricapi [m] (govde yari kosegeni ~0.23)
    temizlik_mesafesi: 0.5     # duvara bu mesafeden yakin hucrelere ek maliyet [m]
    temizlik_agirligi: 2.0
    min_sinir_boyu: 4          # bundan kucuk sinir kumeleri yok sayilir [hucre]
    kazanc_agirligi: 0.05      # puan = yol [m] - agirlik * kume boyu [hucre]
    degistirme_payi: 1.5       # yeni sinir ancak yolu bu kadar kisaysa hedef degisir [m]
    v_max: 0.30                # [m/s]
    w_max: 1.2                 # [rad/s]
    ileri_bakis: 0.45          # saf takip ileri bakis mesafesi [m]
    hedef_toleransi: 0.25      # [m]
    dur_mesafesi: 0.30         # lazer merkezinden onde bu mesafede engel -> dur [m]
    yeniden_plan_suresi: 2.0   # [s]
    ilerleme_zaman_asimi: 12.0 # hedefe yaklasilamazsa kara liste [s]
    # bakis noktasi: robot hedefe vardigi halde sinir temizlenmezse kume atilmaz, baska bir
    # bakis noktasindan yeniden denenir (planning.choose_frontier / choose_viewpoint)
    bakis_deneme_sayisi: 3     # kume basina en fazla deneme; sonra kume gozlenemez sayilir (1 = eski atlama kurali)
    bakis_ayrimi: 0.8          # yeni bakis noktasi denenmis noktalara en az bu kadar uzak [m]
    gorus_menzili: 3.5         # bakis noktasi kumeye bu mesafe icinde ve gorus hatti engelsiz [m]
    min_gorunen: 3             # bakis noktasinin gormesi gereken en az hedef (bilinmeyen) hucre
    maks_sure: 1500.0          # [s, sim]
    harita_dosyasi: ''         # bos degilse kesif bitince harita buraya kaydedilir (uzantisiz)
```

Kodda sabit tutulan keşif değerleri (`planning.choose_frontier` / `choose_viewpoint`): `reach_m` 0.6 m (ilk denemede kümeye uzaklık), `black_radius_m` 0.6 m (kara liste çevresi), `visited_radius_m` 1.0 m (başka hedef için yanından geçilen küme 1 deneme sayılır), `match_radius_m` 0.5 m (deneme ile küme eşleştirme; kaydedilen hücrelerin en az yarısı bir sınıra bu kadar yakınsa küme temizlenmemiş sayılır), küme başına en çok 32 hedef hücre, aday bakış noktası aralığı 0.2 m (`stride` 2), `good_frac` 0.7. Çarpışma sektörü ±0.6 rad. Hedefe varıştan sonra yeni `/map` için en çok 1.5 s beklenir (`explorer.py`).

## Robot ve sensör (`models/rk6_diffbot.sdf`)

| Özellik | Değer |
|---|---|
| Sürüş | gz-sim-diff-drive-system, tekerler arası 0.30 m, teker yarıçapı 0.05 m, `/cmd_vel` |
| Lazer | `gpu_lidar`, 1440 ışın (0.25°), 360°, 0.12–12 m, 10 Hz, z = 0.20 m, `<noise>` yok |
| Odometri | gz-sim-odometry-publisher-system, gerçek dünya pozu, 50 Hz, gürültü yok, `/odom` + `odom → base_footprint` |
| Dünya | 14 m × 10 m, 5 oda + koridor, 6 kutu + 5 silindir, 1.2 m kapılar (`config/ortam.yaml`, kendi üretimimiz) |
