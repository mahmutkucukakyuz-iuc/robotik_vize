"""durum_diyagrami: uretilen Markdown tablosu gecerli olmali (her satir iki sutun, '|' kacisli,
satir sonu artigi yok) ve rapordaki elle duzeltilmis tabloyla ayni olmali."""
import os
import re
import sys

import pytest

from rk6_thermal import durum_diyagrami as dd
from rk6_thermal.state_machine import DURUM_ACIKLAMA, GECISLER, Durum

RAPOR = os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'rapor', 'sonuclar',
                     'soru1_durum_diyagrami.md')


def _sutunlar(satir):
    """Markdown tablo satirini kacissiz '|' karakterlerinden boler."""
    return [s.strip() for s in re.split(r'(?<!\\)\|', satir.strip())[1:-1]]


def _uret(tmp_path, monkeypatch):
    out = tmp_path / 'alt' / 'klasor' / 'diyagram'           # ust klasor yok: olusturulmali
    monkeypatch.setattr(sys, 'argv', ['durum_diyagrami', '--out', str(out)])
    monkeypatch.setattr(dd.shutil, 'which', lambda _: None)   # graphviz'e bagli olmasin
    dd.main()
    return (tmp_path / 'alt' / 'klasor' / 'diyagram.md').read_text(encoding='utf-8')


def test_state_table_rows_are_valid_markdown(tmp_path, monkeypatch):
    md = _uret(tmp_path, monkeypatch)
    satirlar = md.split('\n')
    bas = satirlar.index('| Durum | Ne yapar |')
    tablo = satirlar[bas + 2:bas + 2 + len(Durum)]
    assert [_sutunlar(s)[0] for s in tablo] == [d.value for d in Durum]
    for s in tablo:
        assert len(_sutunlar(s)) == 2, s                      # kacissiz '|' satiri bolmemeli
        assert '; |' not in s and ',;' not in s and ';;' not in s, s
        assert not _sutunlar(s)[1].endswith(';'), s
    dokun = next(s for s in tablo if s.startswith('| DOKUN_OLC '))
    assert 'oturma \\|dT/dt\\| < 0.15 C/s' in dokun
    assert 'iki parmak temasta' in dokun and 'ortalama, oturma' in dokun
    assert '| YAKLAS | ustune git, parmaklar acik; nesnenin iki yanina in |' in tablo
    assert ('| TEPKI_TASI | soguk -> soguk bolge (1.0x); ilik -> normal bolge (1.0x); '
            'sicak -> sicak bolge (1.6x hizli) |') in tablo


def test_table_text_comes_from_state_machine():
    """Tablo hucresi DURUM_ACIKLAMA'dan turetilir: kelimeler ayni, yalniz satir sonlari degisir."""
    for d in Durum:
        hucre = dd.tablo_hucresi(d).replace('\\|', '|').replace(';', '')
        assert hucre.split() == DURUM_ACIKLAMA[d].replace(';', '').split(), d


def test_transition_table_matches_code(tmp_path, monkeypatch):
    md = _uret(tmp_path, monkeypatch)
    for (src, ev), dst in GECISLER.items():
        assert f'| {src.value} | {ev.value} | {dst.value} |' in md


@pytest.mark.skipif(not os.path.exists(RAPOR), reason='rapor/sonuclar yok (paket tek basina kopyalanmis)')
def test_same_tables_as_report_file(tmp_path, monkeypatch):
    """Rapordaki dosyanin tablolari ve Mermaid blogu aracin urettigiyle ayni (baslik notu haric)."""
    md = _uret(tmp_path, monkeypatch)
    with open(RAPOR, encoding='utf-8') as f:
        rapor = f.read()

    def govde(metin):          # ilk Mermaid satirindan itibaren
        return metin[metin.index('```mermaid'):].strip().split('\n')

    assert govde(md) == govde(rapor)
