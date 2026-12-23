"""esik_analizi ve scripts/esik_ince_tarama: --out icin ust klasor yoksa olusturulur
(onceden FileNotFoundError veriyordu)."""
import importlib.util
import os
import sys

from rk6_thermal import esik_analizi

BETIK = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'esik_ince_tarama.py')


def test_esik_analizi_creates_parent_dir(tmp_path, monkeypatch):
    out = tmp_path / 'yok' / 'alt' / 'soru1_esik_analizi'
    monkeypatch.setattr(sys, 'argv', ['soru1_esik_analizi', '--out', str(out), '--seeds', '1'])
    esik_analizi.main()
    assert (tmp_path / 'yok' / 'alt' / 'soru1_esik_analizi.csv').stat().st_size > 0
    assert (tmp_path / 'yok' / 'alt' / 'soru1_esik_analizi.md').read_text(encoding='utf-8').startswith('# Soru 1')


def test_esik_analizi_bare_file_name_still_works(tmp_path, monkeypatch):
    """Klasorsuz ad (varsayilan --out): calisma klasorune yazar."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['soru1_esik_analizi', '--out', 'duz_ad', '--seeds', '1'])
    esik_analizi.main()
    assert (tmp_path / 'duz_ad.csv').exists() and (tmp_path / 'duz_ad.md').exists()


def test_ince_tarama_creates_parent_dir(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location('esik_ince_tarama_deneme', BETIK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = tmp_path / 'yok' / 'ince'
    monkeypatch.setattr(sys, 'argv', ['esik_ince_tarama.py', '--out', str(out), '--seeds', '1'])
    mod.main()
    assert (tmp_path / 'yok' / 'ince.csv').stat().st_size > 0
    assert (tmp_path / 'yok' / 'ince.md').read_text(encoding='utf-8').startswith('# Soru 1')
