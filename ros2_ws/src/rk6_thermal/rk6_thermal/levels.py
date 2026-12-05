#!/usr/bin/env python3
"""Sicaklik kademeleri: 4 sinir degeriyle 5 kademeye siniflama (ROS'tan bagimsiz).

Kademe i:  edges[i-1] <= T < edges[i]   (ilk kademe T < edges[0], son kademe T >= edges[-1])
Sinirlar ve kademe adlari config/sicaklik_kademeleri.yaml'dan gelir (gecici varsayim).
"""
from bisect import bisect_right


def check_edges(edges, n_levels):
    edges = [float(e) for e in edges]
    if len(edges) != n_levels - 1:
        raise ValueError(f'{n_levels} kademe icin {n_levels - 1} sinir gerekir, {len(edges)} verildi')
    if any(b <= a for a, b in zip(edges, edges[1:])):
        raise ValueError(f'sinirlar artan sirada olmali: {edges}')
    return edges


def classify(temp_c, edges):
    """Kademe indeksi (0 = en soguk)."""
    return bisect_right(edges, temp_c)


def classify_hysteresis(temp_c, edges, prev, hyst):
    """Onceki kademe korunur, ta ki sicaklik o kademenin sinirini hyst kadar asana dek.
    Sinir civarindaki gurultunun kademeyi surekli degistirmesini onler."""
    new = classify(temp_c, edges)
    if prev is None or new == prev:
        return new
    lo = edges[prev - 1] if prev > 0 else float('-inf')
    hi = edges[prev] if prev < len(edges) else float('inf')
    if lo - hyst <= temp_c < hi + hyst:
        return prev
    return new
