#!/usr/bin/env python3
"""Soru 1 durum diyagramini KODDAKI gecis tablosundan (state_machine.GECISLER) uretir:
  <cikis>.md   Mermaid stateDiagram-v2 (rapora/GitHub'a dogrudan)
  <cikis>.dot  Graphviz kaynagi; 'dot' kuruluysa <cikis>.png ve <cikis>.svg de uretilir

  ros2 run rk6_thermal durum_diyagrami --out final_projesi/rapor/sonuclar/soru1_durum_diyagrami
"""
import argparse
import os
import shutil
import subprocess
from collections import defaultdict

from rk6_thermal.state_machine import DURUM_ACIKLAMA, GECISLER, Durum

RENK = {Durum.TEPKI_TASI: '#dff0d8', Durum.TEPKI_SOGUK_UYARI: '#d9e8fb', Durum.TEPKI_SICAK_UYARI: '#f9d6d5',
        Durum.GECERSIZ: '#fff3cd', Durum.HATA: '#eeeeee', Durum.SINIFLANDIR: '#ede7f6',
        Durum.DOKUN_OLC: '#ede7f6'}

# DURUM_ACIKLAMA'daki satir sonlari diyagram kutusu icin satir kaydirmadir; tabloda bosluga doner.
# Yalniz bu durumlarda her satir ayri bir maddedir ve tabloda '; ' ile ayrilir.
MADDELI = (Durum.YAKLAS, Durum.TEPKI_TASI)


def edges():
    """(kaynak, hedef) -> olay adlari (ayni yone giden olaylar birlestirilir)."""
    e = defaultdict(list)
    for (src, ev), dst in GECISLER.items():
        e[(src, dst)].append(ev.value)
    return e


def tablo_hucresi(durum):
    """Durum aciklamasi, Markdown tablo hucresi olarak: tek satir, '|' kacisli (kacissiz '|' satiri
    boler: 'oturma |dT/dt| < 0.15 C/s')."""
    ayrac = '; ' if durum in MADDELI else ' '
    satirlar = [s.strip() for s in DURUM_ACIKLAMA.get(durum, '').split('\n')]
    return ayrac.join(s for s in satirlar if s).replace('|', '\\|')


def mermaid():
    lines = ['```mermaid', 'stateDiagram-v2', '    direction TB', '    [*] --> BASLA']
    # Mermaid'de yalniz durum adlari ve olaylar (aciklamalar asagidaki tabloda; ozel karakter yok)
    for (src, dst), evs in edges().items():
        lines.append(f'    {src.value} --> {dst.value} : {" / ".join(evs)}')
    lines += ['    BITTI --> [*]', '```']
    return '\n'.join(lines)


def dot():
    out = ['digraph durum_makinesi {', '  rankdir=TB; nodesep=0.45; ranksep=0.5;',
           '  node [shape=box, style="rounded,filled", fillcolor="#ffffff", fontname="Helvetica", fontsize=11];',
           '  edge [fontname="Helvetica", fontsize=9, color="#555555"];',
           '  baslangic [shape=circle, label="", width=0.2, style=filled, fillcolor=black];',
           '  bitis [shape=doublecircle, label="", width=0.15, style=filled, fillcolor=black];']
    for d in Durum:
        desc = DURUM_ACIKLAMA.get(d, '').replace('\n', '\\n')
        out.append(f'  {d.value} [label="{d.value}\\n{desc}", fillcolor="{RENK.get(d, "#ffffff")}"];')
    out.append('  baslangic -> BASLA;')
    for (src, dst), evs in edges().items():
        style = ', style=dashed' if dst in (Durum.HATA, Durum.GECERSIZ) or src == Durum.GECERSIZ else ''
        out.append(f'  {src.value} -> {dst.value} [label="{" | ".join(evs)}"{style}];')
    out.append('  BITTI -> bitis;')
    out.append('  { rank=same; TEPKI_SOGUK_UYARI; TEPKI_TASI; TEPKI_SICAK_UYARI; }')
    out.append('}')
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description='Durum diyagramini gecis tablosundan uret')
    ap.add_argument('--out', default='soru1_durum_diyagrami', help='cikis dosya adi (uzantisiz)')
    a = ap.parse_args()
    base = os.path.expanduser(a.out)
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    with open(base + '.md', 'w', encoding='utf-8') as f:
        f.write('# Soru 1 karar mekanizmasi: durum diyagrami\n\n'
                'Otomatik uretildi: `ros2 run rk6_thermal durum_diyagrami` '
                '(kaynak: `rk6_thermal/state_machine.py` GECISLER tablosu).\n\n')
        f.write(mermaid() + '\n\n')
        f.write('| Durum | Ne yapar |\n|---|---|\n')
        for d in Durum:
            f.write(f'| {d.value} | {tablo_hucresi(d)} |\n')
        f.write('\n| Kaynak durum | Olay | Hedef durum |\n|---|---|---|\n')
        for (src, ev), dst in GECISLER.items():
            f.write(f'| {src.value} | {ev.value} | {dst.value} |\n')
    with open(base + '.dot', 'w', encoding='utf-8') as f:
        f.write(dot() + '\n')
    made = [base + '.md', base + '.dot']
    if shutil.which('dot'):
        for fmt in ('png', 'svg'):
            args = ['dot', f'-T{fmt}', base + '.dot', '-o', f'{base}.{fmt}']
            if fmt == 'png':
                args.insert(1, '-Gdpi=150')
            subprocess.run(args, check=True)
            made.append(f'{base}.{fmt}')
    else:
        print('graphviz (dot) yok: yalniz .md ve .dot uretildi')
    print('\n'.join(made))


if __name__ == '__main__':
    main()
