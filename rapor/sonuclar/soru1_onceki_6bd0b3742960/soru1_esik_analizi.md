# Soru 1: esik yakininda karar dogrulugu (cevrimdisi benzetim, OLCUM DEGIL)

Her hucre: 20 gurultu tohumunda dogru siniflama sayisi. Model ve kod Gazebo kosularindakiyle ayni (rk6_thermal.esik_analizi). eski = duzeltmeden onceki karar (histerezis isil gecis sirasinda baslar, temas kaybi duzeltmesi yok); yeni = oturmus + duzeltilmis ortalama, sinirdaysa 2 s ortalama.

| Esik [C] | Yontem | -2 | -1 | -0.5 | -0.3 | -0.2 | -0.1 | +0.1 | +0.2 | +0.3 | +0.5 | +1 | +2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | eski | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| 0 | yeni | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| 15 | eski | 20/20 | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| 15 | yeni | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| 30 | eski | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 | 20/20 | 20/20 |
| 30 | yeni | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| 50 | eski | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 20/20 |
| 50 | yeni | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |

Sutunlar: nesne sicakligi - esik [C].

## Yeni yontemde tahmin hatasi (tahmin - gercek)

- ortalama +0.023 C, tohumlar arasi standart sapma 0.011 C (esik basina: 0 C: +0.030, 15 C: +0.029, 30 C: +0.015, 50 C: +0.019)
- ortalama olcum suresi (temastan karara): 2.36 s (sinira 0.5 C'den yakin nesnelerde 2 s'ye uzar)
- yeni yontemde taranan tum sapmalarda hatasiz
