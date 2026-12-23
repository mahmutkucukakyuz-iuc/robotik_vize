# Soru 1 kosusu esik_denetim (yerlesim: esik_denetim)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **6/6** (100.0 %); kup siniflama 6/6
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 153.0 s, duvar saati 185.3 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a_m1 | -1.0 | cok_soguk | 20.02 | 14.98 | -0.17 | -0.96 | 1.26 | 0.5 | cok_soguk | evet | uyar_soguk | 25.4 | birakildi, soguk uyari pozu (sol) |
| b_m05 | -0.5 | cok_soguk | 19.80 | 15.05 | 0.27 | -0.50 | 1.21 | 0.5 | cok_soguk | evet | uyar_soguk | 26.4 | birakildi, soguk uyari pozu (sol) |
| c_145 | 14.5 | soguk | 19.80 | 18.66 | 14.73 | 14.53 | 1.00 | 2.0 | soguk | evet | tasi:soguk (1.0x) | 28.4 | soguk bolgesine birakildi (0.188, -0.068) |
| d_305 | 30.5 | sicak | 19.57 | 22.42 | 30.11 | 30.50 | 1.10 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.7 | sicak bolgesine birakildi (0.188, 0.068) |
| e_51 | 51.0 | cok_sicak | 21.18 | 27.83 | 49.81 | 50.97 | 1.21 | 0.5 | cok_sicak | evet | uyar_sicak | 21.0 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| f_515 | 51.5 | cok_sicak | 20.70 | 27.76 | 50.34 | 51.52 | 1.21 | 0.5 | cok_sicak | evet | uyar_sicak | 22.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
