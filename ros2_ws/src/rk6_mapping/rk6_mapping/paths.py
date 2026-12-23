"""Paket dosya yollari: kaynak agacinda (symlink-install / dogrudan) ya da kurulu share dizininde."""
import os


def package_root():
    """config/ortam.yaml iceren paket kok dizini (oncelik kaynak agaci)."""
    here = os.path.dirname(os.path.realpath(__file__))
    src_root = os.path.dirname(here)
    if os.path.isfile(os.path.join(src_root, 'config', 'ortam.yaml')):
        return src_root
    try:
        from ament_index_python.packages import get_package_share_directory
        return get_package_share_directory('rk6_mapping')
    except Exception:  # noqa: BLE001
        return src_root


def default_layout():
    return os.path.join(package_root(), 'config', 'ortam.yaml')


def results_dir():
    """final_projesi/rapor/sonuclar (kaynak agacinda calisiyorsa), yoksa None."""
    root = package_root()
    cand = os.path.normpath(os.path.join(root, '..', '..', '..', 'rapor', 'sonuclar'))
    return cand if os.path.isdir(cand) else None
