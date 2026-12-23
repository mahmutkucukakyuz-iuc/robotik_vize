"""Kesif planlayicisi testleri (ROS gerektirmez)."""
import math

import numpy as np

from rk6_mapping import planning as P


def test_coarse_grid():
    d = np.full((4, 4), -1, dtype=np.int8)
    d[0, 0] = 0             # blok (0,0): bos
    d[0, 2] = 0
    d[1, 3] = 100           # blok (0,1): dolu (temkinli)
    out = P.coarse_grid(d, 2)
    assert out.tolist() == [[P.FREE, P.OCC], [P.UNKNOWN, P.UNKNOWN]]


def test_frontier_and_clusters():
    s = np.full((6, 6), P.UNKNOWN, dtype=np.uint8)
    s[:, :3] = P.FREE
    fr = P.frontier_mask(s)
    assert fr[:, 2].all() and not fr[:, :2].any()
    cl = P.clusters(fr, min_size=2)
    assert len(cl) == 1 and len(cl[0]) == 6


def test_dijkstra_goes_around_wall():
    s = np.full((5, 7), P.FREE, dtype=np.uint8)
    s[0:4, 3] = P.OCC            # duvar, altta tek bosluk (satir 4)
    trav = s == P.FREE
    dist, parent = P.dijkstra(trav, (0, 0), 1.0)
    assert math.isfinite(dist[0, 6])
    path = P.extract_path(parent, (0, 6))
    assert path[0] == (0, 0) and path[-1] == (0, 6)
    assert all(trav[r, c] for r, c in path)
    assert any(r == 4 for r, c in path)            # bosluktan gecmis
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        assert max(abs(r1 - r2), abs(c1 - c2)) == 1


def test_no_corner_cutting():
    trav = np.array([[1, 0], [0, 1]], dtype=bool)
    dist, _ = P.dijkstra(trav, (0, 0), 1.0)
    assert math.isinf(dist[1, 1])


def test_choose_frontier_picks_reachable_and_respects_blacklist():
    s = np.full((10, 20), P.FREE, dtype=np.uint8)
    s[:, 15:] = P.UNKNOWN           # sagda bilinmeyen -> sinir sutun 14
    trav = s == P.FREE
    dist, _ = P.dijkstra(trav, (5, 0), 0.1)
    best, n = P.choose_frontier(s, dist, trav, 0.1, min_size=3, reach_m=0.2)
    assert n == 1
    (r, c), size, _ = best
    assert size == 10 and 12 <= c <= 14
    wx, wy = (c + 0.5) * 0.1, (r + 0.5) * 0.1
    best2, _ = P.choose_frontier(s, dist, trav, 0.1, min_size=3, reach_m=0.2,
                                 blacklist=[(wx, wy)], black_radius_m=5.0)
    assert best2 is None


def test_nearest_traversable():
    trav = np.zeros((5, 5), dtype=bool)
    trav[4, 4] = True
    assert P.nearest_traversable(trav, (2, 2), 1) is None
    assert P.nearest_traversable(trav, (2, 2), 2) == (4, 4)


def test_visited_small_cluster_is_skipped():
    s = np.full((10, 20), P.FREE, dtype=np.uint8)
    s[4:6, 15] = P.UNKNOWN          # kucuk, kapali bilinmeyen cep -> kucuk sinir kumesi
    s[4:6, 16:] = P.OCC
    s[3, 15:] = P.OCC
    s[6, 15:] = P.OCC
    trav = s == P.FREE
    dist, _ = P.dijkstra(trav, (5, 0), 0.1)
    best, _ = P.choose_frontier(s, dist, trav, 0.1, min_size=2, reach_m=0.3)
    assert best is not None
    # robot daha once (1.45, 0.5) civarina ulasti: kume yarisindan fazlasi 1 m icinde -> atlanir
    best2, _ = P.choose_frontier(s, dist, trav, 0.1, min_size=2, reach_m=0.3,
                                 blacklist=[(1.35, 0.5)], black_radius_m=0.1)
    assert best2 is None
