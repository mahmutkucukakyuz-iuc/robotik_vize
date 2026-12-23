# Soru 2: haritalama parametrelerinin harita kalitesine etkisi (ayni rosbag surusu)

| Metrik | R005 | R010 | R020 | BOS_GUCLU | BOS_ZAYIF | FILTRE_YOK | MENZIL4 | ISIN4 |
|---|---|---|---|---|---|---|---|---|
| Cozunurluk [m] | 0.0500 | 0.1000 | 0.2000 | 0.0500 | 0.0500 | 0.0500 | 0.0500 | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9951 | 0.9899 | 0.9656 | 0.9912 | 0.9976 | 0.9013 | 0.9973 | 0.9951 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9414 | 0.9409 | 0.8992 | 0.8832 | 0.9746 | 0.9258 | 0.9634 | 0.9304 |
| Dolu precision | 0.9984 | 0.9992 | 0.9963 | 0.9995 | 0.9944 | 0.8903 | 0.9989 | 1.0000 |
| Dolu recall (gorulebilir yuzeyler) | 0.8829 | 0.8819 | 0.7991 | 0.7665 | 0.9496 | 0.8531 | 0.9269 | 0.8609 |
| Dolu IoU | 0.8816 | 0.8812 | 0.7968 | 0.7662 | 0.9446 | 0.7278 | 0.9259 | 0.8609 |
| Dolu precision (1 hucre tolerans) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9000 | 1.0000 | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9546 | 0.9634 | 0.9457 | 0.8339 | 0.9915 | 0.9425 | 0.9713 | 0.9610 |
| Bos precision | 0.9949 | 0.9890 | 0.9598 | 0.9908 | 0.9977 | 0.9019 | 0.9972 | 0.9949 |
| Bos recall | 0.9999 | 0.9999 | 0.9993 | 1.0000 | 0.9997 | 0.9985 | 0.9999 | 1.0000 |
| Bos IoU | 0.9948 | 0.9889 | 0.9592 | 0.9908 | 0.9974 | 0.9007 | 0.9971 | 0.9949 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9985 | 0.9969 | 0.9902 | 0.9962 | 0.9994 | 0.9968 | 0.9987 | 0.9974 |
| Haritada bos alan [m2] | 124.4575 | 124.0600 | 115.5200 | 124.9850 | 124.0800 | 137.1050 | 124.1775 | 124.4750 |
| Gercek bos alan [m2] | 123.8400 | 122.7000 | 110.9600 | 123.8400 | 123.8400 | 123.8400 | 123.8400 | 123.8400 |
| Bilinen hucre | 52275 | 13661 | 3435 | 52155 | 52323 | 57731 | 52286 | 52216 |
| Haritada dolu hucre | 2492 | 1255 | 547 | 2161 | 2691 | 2889 | 2615 | 2426 |
| Yanlis dolu hucre | 4 | 1 | 2 | 1 | 15 | 317 | 3 | 0 |
| Engel uzerinde bos isaretli hucre | 252 | 137 | 116 | 459 | 113 | 2805 | 140 | 255 |
| Bina disinda bilinen hucre | 0 | 0 | 0 | 0 | 0 | 2880 | 0 | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 252 | 125 | 103 | 458 | 113 | 311 | 140 | 255 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 78 | 43 | 34 | 200 | 29 | 103 | 66 | 137 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 | 232 | 578 | 104 | 104 | 104 | 104 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5865 | 0.6078 | 0.8062 | 0.5288 | 0.7788 | 0.6058 | 0.5769 | 0.4712 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 | 0 | 0 | 2562 | 2562 | 2562 | 2562 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.9032 | nan | nan | 0.7865 | 0.9594 | 0.8712 | 0.9520 | 0.8798 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 | 1190 | 104 | 152 | 152 | 152 | 152 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7434 | 0.9353 | 0.7596 | 0.5921 | 0.9013 | 0.7171 | 0.7434 | 0.8092 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

Bag: `/home/oflu/rk6_demo/20261223_042629_soru2_elle/surus_kaydi`

Ayarlar:
- **R005**: cozunurluk 0.05 m (varsayilan); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 44.7 s
- **R010**: cozunurluk 0.10 m; parametreler: resolution=0.1, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 24.1 s
- **R020**: cozunurluk 0.20 m; parametreler: resolution=0.2, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 12.6 s
- **BOS_GUCLU**: 0.05 m, l_free = -1.0 (tek bos gozlem baskin); parametreler: resolution=0.05, l_occ=0.85, l_free=-1.0, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 40.6 s
- **BOS_ZAYIF**: 0.05 m, l_free = -0.1 (bos icin cok gozlem gerekir); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.1, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 34.1 s
- **FILTRE_YOK**: 0.05 m, siyirma filtresi ve ek isin maskesi kapali; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=0.0, ignore_beam_angles=[]; islenen tarama 3542/3543, sure 35.4 s
- **MENZIL4**: 0.05 m, max_range = 4 m; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=4.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 24.2 s
- **ISIN4**: 0.05 m, beam_step = 4 (360 isin); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=4, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3542/3543, sure 25.0 s
