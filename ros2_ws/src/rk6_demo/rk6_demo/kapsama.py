"""Canli haritanin kapsamasi: haritalanabilir hucrelerin (bos zemin + gorulebilir duvar / engel yuzeyi) yuzde kaci
haritada biliniyor. Tanim rapordaki "Kapsama" ile aynidir (rk6_mapping/metrics.py); bina disi ile duvar ve engel
icleri paydaya girmez, cunku lazer oralari goremez.

Gercek plan yalniz bu gosterge icin okunur; haritalama ve kesif dugumleri onu kullanmaz. ROS gerektirmez."""
import numpy as np

from rk6_mapping import layout as L
from rk6_mapping.metrics import classify


class Kapsama:
    def __init__(self, ortam_yaml):
        self.ortam = L.load_layout(ortam_yaml)
        self._anahtar = self._hedef = None

    def oran(self, veri, genislik, yukseklik, cozunurluk, origin):
        """OccupancyGrid verisi (satir sirali) -> 0..1; haritalanabilir hucre yoksa None."""
        anahtar = (genislik, yukseklik, round(cozunurluk, 4), tuple(round(o, 4) for o in origin))
        if anahtar != self._anahtar:
            etiket, gorunur = L.ground_truth(self.ortam, cozunurluk, origin=origin, shape=(yukseklik, genislik))
            self._hedef, self._anahtar = (etiket == L.GT_FREE) | gorunur, anahtar
        if not self._hedef.any():
            return None
        dolu, bos = classify(np.asarray(veri).reshape(yukseklik, genislik))
        return float(((dolu | bos) & self._hedef).sum() / self._hedef.sum())
