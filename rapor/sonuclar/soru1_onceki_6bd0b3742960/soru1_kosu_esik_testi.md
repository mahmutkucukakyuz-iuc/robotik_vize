# Soru 1 kosusu esik_testi (yerlesim: esik_testi)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 209.6 s, duvar saati 261.3 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e0_alt | -0.5 | cok_soguk | 20.03 | 15.03 | 0.26 | -0.51 | 1.20 | 0.5 | cok_soguk | evet | uyar_soguk | 26.7 | birakildi, soguk uyari pozu (sol) |
| e0_ust | 0.5 | soguk | 19.80 | 15.29 | 1.29 | 0.56 | 1.21 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.7 | soguk bolgesine birakildi (0.188, -0.068) |
| e15_alt | 14.5 | soguk | 18.44 | 18.34 | 14.71 | 14.50 | 1.32 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.3 | soguk bolgesine birakildi (0.153, -0.129) |
| e15_ust | 15.5 | ilik | 19.50 | 18.79 | 15.70 | 15.53 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.2 | normal bolgesine birakildi (0.200, 0.000) |
| e30_alt | 29.5 | ilik | 19.64 | 22.24 | 29.13 | 29.48 | 1.02 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| e30_ust | 30.5 | sicak | 20.78 | 22.77 | 30.11 | 30.50 | 1.05 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.9 | sicak bolgesine birakildi (0.188, 0.068) |
| e50_alt | 49.5 | sicak | 21.05 | 27.37 | 48.42 | 49.52 | 1.50 | 2.0 | sicak | evet | tasi:sicak (1.6x) | 25.1 | sicak bolgesine birakildi (0.153, 0.129) |
| e50_ust | 50.5 | cok_sicak | 22.82 | 28.08 | 49.38 | 50.52 | 1.20 | 0.5 | cok_sicak | evet | uyar_sicak | 22.1 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
