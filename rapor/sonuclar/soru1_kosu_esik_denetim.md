# Soru 1 kosusu esik_denetim (yerlesim: esik_denetim)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **6/6** (100.0 %); kup siniflama 6/6
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.02 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 159.6 s, duvar saati 189.3 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a_m1 | -1.0 | cok_soguk | 20.03 | 14.93 | -0.15 | -0.93 | 1.18 | 0.5 | cok_soguk | evet | uyar_soguk | 28.7 | birakildi, soguk uyari pozu (sol) |
| b_m05 | -0.5 | cok_soguk | 19.91 | 15.07 | 0.26 | -0.51 | 1.41 | 0.5 | cok_soguk | evet | uyar_soguk | 27.6 | birakildi, soguk uyari pozu (sol) |
| c_145 | 14.5 | soguk | 19.90 | 18.65 | 14.71 | 14.50 | 1.11 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 27.0 | soguk bolgesine birakildi (0.188, -0.068) |
| d_305 | 30.5 | sicak | 19.59 | 22.44 | 30.13 | 30.52 | 1.15 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.7 | sicak bolgesine birakildi (0.188, 0.068) |
| e_51 | 51.0 | cok_sicak | 21.15 | 27.77 | 49.81 | 50.97 | 1.15 | 0.5 | cok_sicak | evet | uyar_sicak | 22.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| f_515 | 51.5 | cok_sicak | 20.46 | 27.67 | 50.29 | 51.47 | 1.20 | 0.5 | cok_sicak | evet | uyar_sicak | 24.0 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
