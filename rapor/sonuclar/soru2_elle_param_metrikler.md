# Soru 2: haritalama parametrelerinin harita kalitesine etkisi (ayni rosbag surusu)

| Metrik | R005 | R010 | R020 | BOS_GUCLU | BOS_ZAYIF | FILTRE_YOK | MENZIL4 | ISIN4 |
|---|---|---|---|---|---|---|---|---|
| Cozunurluk [m] | 0.0500 | 0.1000 | 0.2000 | 0.0500 | 0.0500 | 0.0500 | 0.0500 | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9956 | 0.9889 | 0.9686 | 0.9908 | 0.9988 | 0.8704 | 0.9966 | 0.9957 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9424 | 0.9414 | 0.9122 | 0.8848 | 0.9868 | 0.9268 | 0.9562 | 0.9352 |
| Dolu precision | 0.9976 | 0.9968 | 0.9947 | 0.9991 | 0.9938 | 0.8639 | 0.9969 | 0.9992 |
| Dolu recall (gorulebilir yuzeyler) | 0.8850 | 0.8833 | 0.8255 | 0.7697 | 0.9741 | 0.8549 | 0.9127 | 0.8705 |
| Dolu IoU | 0.8828 | 0.8808 | 0.8219 | 0.7689 | 0.9679 | 0.7258 | 0.9101 | 0.8695 |
| Dolu precision (1 hucre tolerans) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8766 | 1.0000 | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9443 | 0.9564 | 0.9677 | 0.8368 | 0.9947 | 0.9258 | 0.9645 | 0.9631 |
| Bos precision | 0.9955 | 0.9881 | 0.9635 | 0.9904 | 0.9991 | 0.8708 | 0.9965 | 0.9956 |
| Bos recall | 0.9998 | 0.9996 | 0.9989 | 0.9999 | 0.9995 | 0.9987 | 0.9998 | 0.9999 |
| Bos IoU | 0.9953 | 0.9877 | 0.9625 | 0.9904 | 0.9986 | 0.8698 | 0.9963 | 0.9955 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9981 | 0.9975 | 0.9919 | 0.9967 | 0.9993 | 0.9966 | 0.9985 | 0.9972 |
| Haritada bos alan [m2] | 124.3800 | 124.1300 | 115.0400 | 125.0300 | 123.8925 | 142.0375 | 124.2425 | 124.3850 |
| Gercek bos alan [m2] | 123.8400 | 122.7000 | 110.9600 | 123.8400 | 123.8400 | 123.8400 | 123.8400 | 123.8400 |
| Bilinen hucre | 52253 | 13673 | 3442 | 52184 | 52320 | 59725 | 52277 | 52210 |
| Haritada dolu hucre | 2501 | 1260 | 566 | 2172 | 2763 | 2910 | 2580 | 2456 |
| Yanlis dolu hucre | 6 | 4 | 3 | 2 | 17 | 396 | 8 | 2 |
| Engel uzerinde bos isaretli hucre | 225 | 148 | 105 | 479 | 45 | 3356 | 172 | 221 |
| Bina disinda bilinen hucre | 0 | 0 | 0 | 0 | 0 | 4360 | 0 | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 225 | 133 | 91 | 479 | 45 | 270 | 172 | 221 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 99 | 33 | 28 | 170 | 28 | 139 | 74 | 144 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 | 232 | 578 | 104 | 104 | 104 | 104 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5385 | 0.5647 | 0.8253 | 0.4519 | 0.7788 | 0.5577 | 0.5577 | 0.5000 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 | 0 | 0 | 2562 | 2562 | 2562 | 2562 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.9091 | nan | nan | 0.7920 | 0.9848 | 0.8755 | 0.9372 | 0.8903 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 | 1190 | 104 | 152 | 152 | 152 | 152 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7171 | 0.9454 | 0.8269 | 0.6118 | 0.9276 | 0.7105 | 0.7434 | 0.7895 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

Bag: `/home/oflu/rk6_demo/20261224_170058_soru2_elle/surus_kaydi`

Ayarlar:
- **R005**: cozunurluk 0.05 m (varsayilan); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 23.1 s
- **R010**: cozunurluk 0.10 m; parametreler: resolution=0.1, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 10.2 s
- **R020**: cozunurluk 0.20 m; parametreler: resolution=0.2, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 6.2 s
- **BOS_GUCLU**: 0.05 m, l_free = -1.0 (tek bos gozlem baskin); parametreler: resolution=0.05, l_occ=0.85, l_free=-1.0, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 18.8 s
- **BOS_ZAYIF**: 0.05 m, l_free = -0.1 (bos icin cok gozlem gerekir); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.1, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 19.0 s
- **FILTRE_YOK**: 0.05 m, siyirma filtresi ve ek isin maskesi kapali; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=0.0, ignore_beam_angles=[]; islenen tarama 3751/3752, sure 18.6 s
- **MENZIL4**: 0.05 m, max_range = 4 m; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=4.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 13.1 s
- **ISIN4**: 0.05 m, beam_step = 4 (360 isin); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=4, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3751/3752, sure 11.9 s
