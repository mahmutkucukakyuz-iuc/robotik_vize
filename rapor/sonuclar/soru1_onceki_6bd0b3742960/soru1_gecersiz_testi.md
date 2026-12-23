# Soru 1 kosusu gecersiz_testi (yerlesim: gecersiz_testi)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **3/3** (100.0 %); kup siniflama 2/2, gecersiz olcum tespiti (bos hedef) 1/1
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.02 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 96.0 s, duvar saati 117.1 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 2, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| icecek | 8.0 | soguk | 20.03 | 17.13 | 8.45 | 8.00 | 1.40 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.9 | soguk bolgesine birakildi (0.188, -0.068) |
| bos_yer | nan | gecersiz | 19.05 | 19.67 | - | - | nan | - | gecersiz | evet | atla | 40.5 | olcum gecersiz, nesne atlandi |
| corba | 60.0 | cok_sicak | 20.02 | 29.63 | 58.48 | 59.98 | 1.25 | 0.5 | cok_sicak | evet | uyar_sicak | 21.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
