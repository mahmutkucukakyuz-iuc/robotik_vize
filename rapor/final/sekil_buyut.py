#!/usr/bin/env python3
"""Final raporunun iki seklini A4'te okunur boyda uretir (WSL'de calisir; graphviz ve Pillow ister).

  python3 sekil_buyut.py

1. sekiller/soru1_durum_diyagrami.svg: ../sonuclar/soru1_durum_diyagrami.dot dosyasindaki durum ve gecislerin aynisi;
   yalniz kutu aciklamalari kisaltilir, yazi buyutulur, hareket_hatasi oklari yazi yerine kirmizi renkle gosterilir.
2. sekiller/soru2_param_<ayar>.png: ../sonuclar/soru2_param_<ayar>_ust_uste.png cizimlerinin yalniz harita alani
   (baslik, eksen ve lejant rapora HTML olarak yazilir).
"""
import os
import re
import subprocess

from PIL import Image

BU = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BU, '..', 'sonuclar')
CIKTI = os.path.join(BU, 'sekiller')
ACIKLAMA = {
    'BASLA': 'kontrolcüleri bekle', 'SEC': 'sıradaki küp', 'YAKLAS': 'küpün iki\\nyanına in',
    'DOKUN_OLC': 'dokun, 0,5 s ortalama,\\noturmayı bekle', 'GECERSIZ': 'alanda\\nnesne yok',
    'SINIFLANDIR': 'eşikler:\\n0 / 15 / 30 / 50 °C', 'TEPKI_TASI': 'bölgesine\\ntaşı',
    'TEPKI_SOGUK_UYARI': 'bırak, sola\\nuyarı pozu', 'TEPKI_SICAK_UYARI': 'bırak, sağa\\nuyarı pozu',
    'HATA': 'küpü güvenle bırak', 'EVE_DON': 'başlangıç\\npozu', 'BITTI': 'sonuçlar\\nyazıldı'}


def kenarlar(dot):
    return sorted((a, b, (re.search(r'label="([^"]*)"', c or '') or [None, ''])[1] or
                   ('hareket_hatasi' if '#c62828' in (c or '') else ''))
                  for a, b, c in re.findall(r'^\s*(\w+) -> (\w+)(?: \[(.*)\])?;', dot, flags=re.M))


def durum():
    with open(os.path.join(S, 'soru1_durum_diyagrami.dot'), encoding='utf-8') as f:
        asil = f.read()
    adlar = set(re.findall(r'^\s*([A-Z_]+) \[label=', asil, flags=re.M))
    if adlar != set(ACIKLAMA):
        raise SystemExit(f'durum adlari farkli: {adlar ^ set(ACIKLAMA)}')
    d = asil.replace('nodesep=0.45; ranksep=0.5;', 'nodesep=0.22; ranksep=0.42;')
    d = d.replace('fontname="Helvetica", fontsize=11', 'fontname="DejaVu Sans", fontsize=15, margin="0.12,0.07"')
    d = d.replace('fontname="Helvetica", fontsize=9', 'fontname="DejaVu Sans", fontsize=13.5')
    d = re.sub(r'^(\s*)([A-Z_]+) \[label="[^"]*"', lambda m: f'{m[1]}{m[2]} [label="{m[2]}\\n{ACIKLAMA[m[2]]}"', d, flags=re.M)
    d = d.replace('[label="hareket_hatasi", style=dashed]', '[style=dashed, color="#c62828"]')
    d = d.replace('label="soguk | ilik | sicak"', 'label="soguk |\\nilik | sicak"')
    if [(a, b, e.replace('\\n', ' ')) for a, b, e in kenarlar(d)] != kenarlar(asil):
        raise SystemExit('gecisler asil diyagramla ayni degil')
    yol = os.path.join(CIKTI, 'soru1_durum_diyagrami.svg')
    subprocess.run(['dot', '-Tsvg', '-o', yol], input=d.encode(), check=True)
    with open(yol, encoding='utf-8') as f:
        svg = f.read()
    # PDF Windows'ta uretilir: DejaVu Sans yoksa tirnakli yaziya donmesin (Segoe UI daha dar, kutulara sigar)
    with open(yol, 'w', encoding='utf-8', newline='\n') as f:
        f.write(svg.replace('font-family="DejaVu Sans"', 'font-family="Segoe UI,DejaVu Sans,sans-serif"'))
    en = float(re.search(r'<svg width="(\d+)pt"', svg)[1])
    print(f'{yol}: {len(adlar)} durum, {len(kenarlar(d))} ok, 176 mm genislikte yazi {15 * 499 / en:.1f} pt')


def param():
    for ayar in ('R005', 'R010', 'R020', 'BOS_GUCLU', 'BOS_ZAYIF', 'FILTRE_YOK', 'MENZIL4', 'ISIN4'):
        im = Image.open(os.path.join(S, f'soru2_param_{ayar}_ust_uste.png')).convert('RGB')
        g, y = im.size
        # cizim cercevesi: satir / sutun boyunca uzanan siyah cizgiler
        siyah = im.convert('L').point(lambda v: 255 if v < 60 else 0)
        px = siyah.load()
        sut = [x for x in range(g) if sum(px[x, j] > 0 for j in range(y)) > 0.8 * y]
        sat = [j for j in range(y) if sum(px[x, j] > 0 for x in range(g)) > 0.6 * g]
        kutu = (min(sut) + 2, min(sat) + 2, max(sut) - 1, max(sat) - 1)
        im.crop(kutu).save(os.path.join(CIKTI, f'soru2_param_{ayar}.png'), optimize=True)
        print(ayar, im.size, kutu)


if __name__ == '__main__':
    os.makedirs(CIKTI, exist_ok=True)
    durum()
    param()
