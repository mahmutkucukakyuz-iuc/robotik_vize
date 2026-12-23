"""Harita kaydetme/okuma (nav2 bicimi) testleri."""
import numpy as np
import yaml

from rk6_mapping.map_io import load_map, occupancy_to_pgm, read_pgm, save_map


def test_trinary_thresholds():
    d = np.array([[-1, 0, 25, 26, 64, 65, 100]], dtype=np.int8)
    pix = occupancy_to_pgm(d)
    assert pix.tolist() == [[205, 254, 254, 205, 205, 0, 0]]


def test_roundtrip_and_flip(tmp_path):
    d = np.full((4, 5), -1, dtype=np.int8)
    d[0, 0] = 100          # sol ALT kose dolu
    d[3, 4] = 0            # sag UST kose bos
    d[1, 2] = 40           # belirsiz -> bilinmeyen
    pgm, yml = save_map(str(tmp_path / 'harita'), d, 0.05, (-1.0, -2.0, 0.0))
    pix = read_pgm(pgm)
    assert pix.shape == (4, 5)
    assert pix[3, 0] == 0          # PGM'nin son satiri haritanin en alti
    assert pix[0, 4] == 254
    meta = yaml.safe_load(open(yml))
    assert meta == {'image': 'harita.pgm', 'mode': 'trinary', 'resolution': 0.05,
                    'origin': [-1.0, -2.0, 0], 'negate': 0, 'occupied_thresh': 0.65,
                    'free_thresh': 0.25}
    back, m = load_map(yml)
    exp = np.full((4, 5), -1, dtype=np.int8)
    exp[0, 0] = 100
    exp[3, 4] = 0
    assert (back == exp).all()
    assert m['_origin'] == [-1.0, -2.0, 0.0]
    with open(pgm, 'rb') as f:
        assert f.read(3) == b'P5\n'
