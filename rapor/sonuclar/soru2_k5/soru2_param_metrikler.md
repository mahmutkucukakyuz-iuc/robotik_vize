# Soru 2: haritalama parametrelerinin harita kalitesine etkisi (ayni rosbag surusu)

| Metrik | R005 | R010 | R020 | BOS_GUCLU | BOS_ZAYIF | FILTRE_YOK | MENZIL4 | ISIN4 |
|---|---|---|---|---|---|---|---|---|
| Cozunurluk [m] | 0.0500 | 0.1000 | 0.2000 | 0.0500 | 0.0500 | 0.0500 | 0.0500 | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9954 | 0.9875 | 0.9572 | 0.9894 | 0.9984 | 0.8795 | 0.9959 | 0.9957 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9264 | 0.9178 | 0.8611 | 0.8491 | 0.9722 | 0.9008 | 0.9384 | 0.9215 |
| Dolu precision | 0.9996 | 0.9992 | 0.9960 | 0.9995 | 0.9940 | 0.9120 | 0.9992 | 0.9996 |
| Dolu recall (gorulebilir yuzeyler) | 0.8552 | 0.8368 | 0.7229 | 0.7005 | 0.9475 | 0.8038 | 0.8793 | 0.8456 |
| Dolu IoU | 0.8549 | 0.8363 | 0.7208 | 0.7002 | 0.9421 | 0.7227 | 0.8787 | 0.8453 |
| Dolu precision (1 hucre tolerans) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9175 | 1.0000 | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9170 | 0.9290 | 0.8842 | 0.7495 | 0.9716 | 0.8833 | 0.9304 | 0.9333 |
| Bos precision | 0.9952 | 0.9864 | 0.9506 | 0.9890 | 0.9987 | 0.8781 | 0.9957 | 0.9955 |
| Bos recall | 0.9976 | 0.9988 | 0.9993 | 0.9978 | 0.9970 | 0.9978 | 0.9974 | 0.9975 |
| Bos IoU | 0.9928 | 0.9852 | 0.9500 | 0.9868 | 0.9957 | 0.8763 | 0.9932 | 0.9929 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9945 | 0.9928 | 0.9841 | 0.9923 | 0.9959 | 0.9943 | 0.9951 | 0.9936 |
| Haritada bos alan [m2] | 124.1400 | 124.2400 | 116.6400 | 124.9425 | 123.6325 | 140.7225 | 124.0475 | 124.0875 |
| Gercek bos alan [m2] | 123.8400 | 122.7000 | 110.9600 | 123.8400 | 123.8400 | 123.8400 | 123.8400 | 123.8400 |
| Bilinen hucre | 52067 | 13615 | 3411 | 51952 | 52139 | 58870 | 52099 | 52019 |
| Haritada dolu hucre | 2411 | 1191 | 495 | 1975 | 2686 | 2581 | 2480 | 2384 |
| Yanlis dolu hucre | 1 | 1 | 2 | 1 | 16 | 227 | 2 | 1 |
| Engel uzerinde bos isaretli hucre | 238 | 169 | 144 | 551 | 65 | 3420 | 211 | 225 |
| Bina disinda bilinen hucre | 0 | 0 | 0 | 0 | 0 | 3664 | 0 | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 237 | 148 | 134 | 549 | 65 | 361 | 211 | 225 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 171 | 84 | 55 | 295 | 83 | 192 | 129 | 210 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 | 232 | 578 | 104 | 104 | 104 | 104 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5769 | 0.5216 | 0.7215 | 0.5192 | 0.7596 | 0.5962 | 0.5577 | 0.4904 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 | 0 | 0 | 2562 | 2562 | 2562 | 2562 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.8743 | nan | nan | 0.7155 | 0.9602 | 0.8189 | 0.9024 | 0.8657 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 | 1190 | 104 | 152 | 152 | 152 | 152 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7237 | 0.8983 | 0.7308 | 0.5724 | 0.8618 | 0.6908 | 0.7105 | 0.7500 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

Bag: `/home/oflu/rt_q2_bags/k5`

Ayarlar:
- **R005**: cozunurluk 0.05 m (varsayilan); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 21.8 s
- **R010**: cozunurluk 0.10 m; parametreler: resolution=0.1, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 9.4 s
- **R020**: cozunurluk 0.20 m; parametreler: resolution=0.2, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 5.6 s
- **BOS_GUCLU**: 0.05 m, l_free = -1.0 (tek bos gozlem baskin); parametreler: resolution=0.05, l_occ=0.85, l_free=-1.0, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 18.1 s
- **BOS_ZAYIF**: 0.05 m, l_free = -0.1 (bos icin cok gozlem gerekir); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.1, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 18.0 s
- **FILTRE_YOK**: 0.05 m, siyirma filtresi ve ek isin maskesi kapali; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=1, min_incidence_deg=0.0, ignore_beam_angles=[]; islenen tarama 3490/3490, sure 18.1 s
- **MENZIL4**: 0.05 m, max_range = 4 m; parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=4.0, beam_step=1, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 11.5 s
- **ISIN4**: 0.05 m, beam_step = 4 (360 isin); parametreler: resolution=0.05, l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5, max_range=10.0, beam_step=4, min_incidence_deg=10.0, ignore_beam_angles=[-135.0, -45.0, 45.0, 135.0]; islenen tarama 3490/3490, sure 11.0 s
