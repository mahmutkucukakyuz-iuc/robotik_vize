#!/usr/bin/env python3
"""rk6_thermal node'lari icin ortak yardimci: launch kapanisinda temiz cikis."""
import signal
import time

import rclpy
from rclpy.executors import ExternalShutdownException

# SIGINT'ten sonra baglamin (context) kapanmasi icin taninan sure [s]. rclpy sinyali ayri bir
# thread'de isler; spin'den istisna ciktigi anda rclpy.ok() henuz True olabilir.
KAPANIS_BEKLEME_S = 1.0


def kapanis_mi(bekleme_s=None):
    """spin'den beklenmeyen bir istisna cikti: bu bir kapanis mi, gercek bir hata mi?

    True  -> baglam kapanmis (rclpy.ok() False) ya da bekleme_s icinde kapandi, ya da beklerken
             KeyboardInterrupt geldi (SIGINT): istisna kapanisin yan urunudur.
    False -> baglam bekleme_s boyunca gecerli kaldi: gercek hata, yeniden firlatilmali.
    """
    if bekleme_s is None:
        bekleme_s = KAPANIS_BEKLEME_S
    t_son = time.monotonic() + bekleme_s
    try:
        while rclpy.ok():
            if time.monotonic() >= t_son:
                return False
            time.sleep(0.01)
    except KeyboardInterrupt:
        return True
    return True


def _sigint_yoksay(kalici=False):
    """Kapanis basladiktan sonra gelen SIGINT'i etkisiz yap. Terminalde Ctrl+C hem node'a hem
    launch'a gider, launch da node'a bir SIGINT daha yollar; ikincisi temizlik sirasinda gelirse
    KeyboardInterrupt Traceback'i basar, yorumlayici kapanirken gelirse sureci -2 koduyla oldurur.

    kalici=False: bos bir Python isleyicisi (temizlik surerken). kalici=True: SIG_IGN; Python
    kapanirken yalniz kendi isleyicilerini varsayilana dondurur, SIG_IGN surec bitene kadar kalir.
    """
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN if kalici else (lambda *_: None))
    except ValueError:      # ana thread degil: sinyal isleyicisi degistirilemez
        pass


def spin_until_shutdown(node):
    """rclpy.spin; Ctrl+C / launch kapanisinda (SIGINT) Traceback'siz ve 0 koduyla cikar.

    Kapanista spin'den uc tur istisna cikabilir:
      - KeyboardInterrupt / ExternalShutdownException: kapanis, yutulur.
      - RCLError 'the given context is not valid' vb.: baglam kapanmistir (rclpy.ok() False), yutulur.
      - SIGINT tam bir mesaj Python nesnesine cevrilirken gelirse rclpy 'RuntimeError: Unable to
        convert call argument' firlatir ve o anda baglam henuz kapanmamis olabilir. Baglam
        KAPANIS_BEKLEME_S icinde kapanirsa bu da kapanistir, yutulur.
    Baglam gecerli kalirken gelen istisna gercek bir hatadir ve yeniden firlatilir.
    """
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:  # noqa: BLE001  (yalniz baglam kapandiysa yutulur, yoksa yeniden firlatilir)
        if not kapanis_mi():
            raise
    finally:
        _sigint_yoksay()
        try:
            node.destroy_node()
        except Exception:  # noqa: BLE001  (kapanista baglam gecersiz olabilir)
            pass
        if rclpy.ok():
            rclpy.try_shutdown()
        _sigint_yoksay(kalici=True)
