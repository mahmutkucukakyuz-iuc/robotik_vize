"""Bakis noktasi secimi ve yeniden deneme testleri (ROS gerektirmez)."""
import numpy as np

from rk6_mapping import grid as G
from rk6_mapping import planning as P

RES = 0.1


def _xy(rc):
    r, c = rc
    return ((c + 0.5) * RES, (r + 0.5) * RES)


def test_line_of_sight_blocked_by_wall_and_unknown():
    s = np.full((10, 10), P.FREE, dtype=np.uint8)
    s[2:8, 5] = P.OCC
    assert not P.line_of_sight(s, (4, 1), (4, 8))[0]          # duvar arada
    assert P.line_of_sight(s, (0, 1), (0, 8))[0]              # duvarin ustunden acik
    s[0, 4] = P.UNKNOWN
    assert not P.line_of_sight(s, (0, 1), (0, 8))[0]          # bilinmeyen hucre de keser
    s2 = np.full((10, 10), P.FREE, dtype=np.uint8)
    s2[4, 8] = P.UNKNOWN
    s2[4, 1] = P.OCC
    assert P.line_of_sight(s2, (4, 1), (4, 8))[0]             # uc hucreler denetlenmez


def test_line_of_sight_matches_grid_bresenham():
    rng = np.random.default_rng(3)
    s = rng.choice([P.FREE, P.OCC, P.UNKNOWN], size=(25, 25), p=[0.85, 0.1, 0.05]).astype(np.uint8)
    a = rng.integers(0, 25, size=(300, 2))
    b = rng.integers(0, 25, size=(300, 2))
    got = P.line_of_sight(s, a, b)
    for (r0, c0), (r1, c1), g in zip(a, b, got):
        cells = G.bresenham(c0, r0, c1, r1)[1:-1]              # (x=sutun, y=satir), uclar haric
        want = all(s[y, x] == P.FREE for x, y in cells)
        assert g == want


def _shadow_world():
    """Acik oda; ortada bir engel, engelin saginda (bati -> dogu bakista) gorulmemis bir golge cebi.

    Golgenin sinir hucreleri (golgeye komsu bos hucreler) engelin ust ve alt kenarinda ve sagda.
    Robot daha once engelin solundan (golgeyi goremeyen yerden) bakti.
    """
    s = np.full((30, 40), P.FREE, dtype=np.uint8)
    s[0, :] = s[-1, :] = P.OCC
    s[:, 0] = s[:, -1] = P.OCC
    s[12:18, 14:18] = P.OCC                 # engel
    s[13:17, 18:23] = P.UNKNOWN             # engelin arkasi (dogu tarafi)
    clear = P.clearance(s, RES)
    trav = P.traversable_mask(s, clear, 0.15)
    return s, trav


def test_viewpoint_behind_obstacle_is_chosen_on_retry():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    cells = P.clusters(P.frontier_mask(s), 2)
    assert len(cells) == 1
    targets = P.frontier_targets(s, cells[0])
    front = (15, 10)                        # engelin bati yuzune bakan, golgeyi goremeyen nokta
    assert P.visible_counts(s, [front], targets, 35)[0] == 0
    attempts = [(_xy(front), P.cells_to_world(cells[0], RES, (0.0, 0.0)))]
    info = {}
    best, n = P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=attempts, max_attempts=3,
                                sep_m=0.8, view_range_m=3.0, min_visible=3, info=info)
    assert best is not None and n == 1
    (r, c), _size, _ = best
    assert info['hedef']['tur'] == 'tekrar' and info['hedef']['deneme'] == 2
    assert np.hypot(*(np.subtract(_xy((r, c)), _xy(front)))) >= 0.8
    nv = P.visible_counts(s, [(r, c)], targets, 30)[0]
    assert nv >= 3 and nv == info['hedef']['gorulen']
    assert c >= 14                          # engelin yanindan / arkasindan bakiyor


def test_first_attempt_prefers_line_of_sight_cell():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    info = {}
    best, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, max_attempts=3, info=info)
    (r, c), _size, _ = best
    targets = P.frontier_targets(s, P.clusters(P.frontier_mask(s), 2)[0])
    assert info['hedef']['tur'] in ('yakin', 'bakis')
    assert P.visible_counts(s, [(r, c)], targets, 35)[0] >= 3


def test_attempt_limit_then_unobservable():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    cells = P.clusters(P.frontier_mask(s), 2)[0]
    cxy = P.cells_to_world(cells, RES, (0.0, 0.0))
    vps = [_xy((15, 10)), _xy((8, 20)), _xy((22, 20))]
    info = {}
    best, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=[(v, cxy) for v in vps[:2]],
                                max_attempts=3, info=info)
    assert best is not None and info['hedef']['deneme'] == 3
    info = {}
    best, n = P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=[(v, cxy) for v in vps],
                                max_attempts=3, info=info)
    assert best is None and n == 0
    assert info['vazgecilen'] and info['vazgecilen'][0][1] == 3
    assert info['vazgecilen'][0][2] == 'deneme hakki bitti'


def test_no_viewpoint_left_gives_up():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    cells = P.clusters(P.frontier_mask(s), 2)[0]
    cxy = P.cells_to_world(cells, RES, (0.0, 0.0))
    info = {}
    # tek deneme yapildi, ama ayrim mesafesi butun odayi kapsiyor: aday bakis noktasi yok
    best, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=[(_xy((15, 10)), cxy)],
                                max_attempts=3, sep_m=10.0, info=info)
    assert best is None
    assert info['vazgecilen'][0][2] == 'aday bakis noktasi kalmadi'


def test_cluster_visited_for_other_goal_counts_as_attempt():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    near = _xy((15, 24))                    # baska bir hedef icin kumenin hemen yanina gidilmis
    info = {}
    best, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, blacklist=[near], max_attempts=3,
                                info=info)
    assert best is not None and info['hedef']['tur'] == 'tekrar' and info['hedef']['deneme'] == 2
    # eski davranis (max_attempts=1): ayni kume atlanir
    best1, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, blacklist=[near], max_attempts=1)
    assert best1 is None


def test_cleared_attempt_does_not_use_up_tries():
    s, trav = _shadow_world()
    dist, _ = P.dijkstra(trav, (15, 4), RES)
    # onceki deneme baska bir yerdeki, artik temizlenmis bir kumeyi hedeflemisti
    old = P.cells_to_world(np.array([[5, c] for c in range(3, 9)]), RES, (0.0, 0.0))
    info = {}
    best, _ = P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=[(_xy((6, 6)), old)] * 3,
                                max_attempts=3, info=info)
    assert best is not None and info['hedef']['deneme'] == 1
    # ayni kayit, kume hala duruyorsa sayilir
    cells = P.clusters(P.frontier_mask(s), 2)[0]
    cur = P.cells_to_world(cells, RES, (0.0, 0.0))
    info = {}
    P.choose_frontier(s, dist, trav, RES, min_size=2, attempts=[(_xy((15, 10)), cur)], max_attempts=3, info=info)
    assert info['hedef']['deneme'] == 2
