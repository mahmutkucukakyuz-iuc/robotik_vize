# Soru 2: haritalama parametrelerinin harita kalitesine etkisi (ayni rosbag surusu)

| Metrik | R005 | R010 | R020 | BOS_GUCLU | BOS_ZAYIF | FILTRE_YOK | MENZIL4 | ISIN4 |
|---|---|---|---|---|---|---|---|---|
| Cozunurluk [m] | 0.0500 | 0.1000 | 0.2000 | 0.0500 | 0.0500 | 0.0500 | 0.0500 | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9966 | 0.9881 | 0.9579 | 0.9896 | 0.9985 | 0.8577 | 0.9970 | 0.9963 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9474 | 0.9267 | 0.8669 | 0.8619 | 0.9850 | 0.9114 | 0.9542 | 0.9406 |
| Dolu precision | 0.9988 | 0.9975 | 0.9980 | 0.9995 | 0.9931 | 0.9044 | 0.9992 | 1.0000 |
| Dolu recall (gorulebilir yuzeyler) | 0.8950 | 0.8537 | 0.7346 | 0.7239 | 0.9705 | 0.8240 | 0.9084 | 0.8811 |
| Dolu IoU | 0.8940 | 0.8519 | 0.7335 | 0.7237 | 0.9640 | 0.7341 | 0.9078 | 0.8811 |
| Dolu precision (1 hucre tolerans) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9108 | 1.0000 | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9482 | 0.9529 | 0.9164 | 0.7853 | 0.9901 | 0.9017 | 0.9578 | 0.9606 |
| Bos precision | 0.9964 | 0.9872 | 0.9509 | 0.9892 | 0.9988 | 0.8556 | 0.9969 | 0.9961 |
| Bos recall | 0.9999 | 0.9997 | 0.9993 | 1.0000 | 0.9995 | 0.9989 | 0.9999 | 1.0000 |
| Bos IoU | 0.9963 | 0.9869 | 0.9503 | 0.9892 | 0.9983 | 0.8548 | 0.9968 | 0.9961 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9977 | 0.9942 | 0.9847 | 0.9954 | 0.9994 | 0.9957 | 0.9980 | 0.9973 |
| Haritada bos alan [m2] | 124.2675 | 124.2500 | 116.6000 | 125.1825 | 123.9275 | 144.5800 | 124.2125 | 124.3250 |
| Gercek bos alan [m2] | 123.8400 | 122.7000 | 110.9600 | 123.8400 | 123.8400 | 123.8400 | 123.8400 | 123.8400 |
| Bilinen hucre | 52232 | 13642 | 3417 | 52114 | 52325 | 60499 | 52247 | 52213 |
| Haritada dolu hucre | 2525 | 1217 | 502 | 2041 | 2754 | 2667 | 2562 | 2483 |
| Yanlis dolu hucre | 3 | 3 | 1 | 1 | 19 | 255 | 2 | 0 |
| Engel uzerinde bos isaretli hucre | 177 | 159 | 143 | 539 | 59 | 3701 | 154 | 195 |
| Bina disinda bilinen hucre | 0 | 0 | 0 | 0 | 0 | 4896 | 0 | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 177 | 129 | 129 | 538 | 59 | 317 | 154 | 195 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 119 | 79 | 52 | 240 | 24 | 179 | 104 | 140 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 | 232 | 578 | 104 | 104 | 104 | 104 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5865 | 0.5517 | 0.7301 | 0.4808 | 0.7981 | 0.5865 | 0.5962 | 0.5192 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 | 0 | 0 | 2562 | 2562 | 2562 | 2562 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.9173 | nan | nan | 0.7412 | 0.9797 | 0.8415 | 0.9329 | 0.9012 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 | 1190 | 104 | 152 | 152 | 152 | 152 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7303 | 0.9126 | 0.7596 | 0.5987 | 0.9342 | 0.6908 | 0.7105 | 0.7895 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

Bag: `/home/oflu/rt_q2_bags/k7`

Ayarlar:
- **R005**: cozunurluk 0.05 m (varsayilan); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 19.9 s
- **R010**: cozunurluk 0.10 m; parametreler: resolution=0.1, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 8.5 s
- **R020**: cozunurluk 0.20 m; parametreler: resolution=0.2, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 5.2 s
- **BOS_GUCLU**: 0.05 m, l_free = -1.0 (tek bos gozlem baskin); parametreler: resolution=0.05, l_occ=0.85, l_free=-1.0, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 14.2 s
- **BOS_ZAYIF**: 0.05 m, l_free = -0.1 (bos icin cok gozlem gerekir); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.1, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 14.2 s
- **FILTRE_YOK**: 0.05 m, siyirma filtresi ve ek isin maskesi kapali; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=0.0, ignore_beam_angles=[]; islenen tarama 4486/4488, sure 13.8 s
- **MENZIL4**: 0.05 m, max_range = 4 m; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=4.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 9.8 s
- **ISIN4**: 0.05 m, beam_step = 4 (360 isin); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=4, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 4486/4488, sure 8.9 s
