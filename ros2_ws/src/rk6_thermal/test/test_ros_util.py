"""ros_util.spin_until_shutdown: kapanista temiz cikis, gercek hatada yeniden firlatma.

rclpy olmadan da kosar: sahte bir rclpy modulu ile hata enjekte edilir. Denetimde gorulen durum:
launch kapanirken (SIGINT) rclpy.spin 'RuntimeError: Unable to convert call argument' firlatti ve
o anda rclpy.ok() hala True idi; node 1 koduyla cikti."""
import importlib.util
import os
import signal
import sys
import time
import types

import pytest

YOL = os.path.join(os.path.dirname(__file__), '..', 'rk6_thermal', 'ros_util.py')


class _Kapanis(Exception):
    """Sahte ExternalShutdownException."""


class _SahteNode:
    def __init__(self, destroy_hata=None):
        self.yok_edildi = 0
        self.destroy_hata = destroy_hata

    def destroy_node(self):
        self.yok_edildi += 1
        if self.destroy_hata:
            raise self.destroy_hata


def _yukle(monkeypatch, spin_hata, ok_dizisi):
    """ros_util'i sahte rclpy ile yukler. ok_dizisi: rclpy.ok() cagrilarinin sirayla dondurdugu
    degerler (bitince son deger surer)."""
    durum = {'ok': list(ok_dizisi), 'ok_cagri': 0, 'shutdown': 0}
    rclpy = types.ModuleType('rclpy')
    executors = types.ModuleType('rclpy.executors')
    executors.ExternalShutdownException = _Kapanis

    def spin(node):
        if spin_hata is not None:
            raise spin_hata

    def ok():
        durum['ok_cagri'] += 1
        return durum['ok'].pop(0) if len(durum['ok']) > 1 else durum['ok'][0]

    def try_shutdown():
        durum['shutdown'] += 1

    rclpy.spin, rclpy.ok, rclpy.try_shutdown, rclpy.executors = spin, ok, try_shutdown, executors
    monkeypatch.setitem(sys.modules, 'rclpy', rclpy)
    monkeypatch.setitem(sys.modules, 'rclpy.executors', executors)
    spec = importlib.util.spec_from_file_location('ros_util_deneme', YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.sigint_yoksay_asil = mod._sigint_yoksay
    monkeypatch.setattr(mod, '_sigint_yoksay', lambda kalici=False: None)   # pytest'in isleyicisi kalsin
    monkeypatch.setattr(mod, 'KAPANIS_BEKLEME_S', 0.2)
    return mod, durum


def test_error_swallowed_when_context_closes_shortly_after(monkeypatch):
    """Denetimdeki durum: istisna aninda ok() True, kisa sure sonra False -> kapanis, yutulur."""
    hata = RuntimeError("Unable to convert call argument '0' to Python object")
    mod, durum = _yukle(monkeypatch, hata, [True, True, True, False])
    node = _SahteNode()
    mod.spin_until_shutdown(node)            # istisna cikmamali
    assert node.yok_edildi == 1
    assert durum['shutdown'] == 0            # baglam zaten kapali: yeniden kapatilmaz


def test_error_swallowed_when_context_already_closed(monkeypatch):
    mod, _ = _yukle(monkeypatch, RuntimeError('the given context is not valid'), [False])
    node = _SahteNode()
    mod.spin_until_shutdown(node)
    assert node.yok_edildi == 1


def test_real_error_is_reraised_when_context_stays_valid(monkeypatch):
    """Baglam gecerli kaldiysa hata gercektir: yutulmaz (genel bir 'except: pass' yok)."""
    mod, durum = _yukle(monkeypatch, ValueError('callback hatasi'), [True])
    node = _SahteNode()
    with pytest.raises(ValueError, match='callback hatasi'):
        mod.spin_until_shutdown(node)
    assert node.yok_edildi == 1 and durum['shutdown'] == 1      # temizlik yine yapilir
    assert durum['ok_cagri'] > 3                                 # bekleme suresince yoklandi


@pytest.mark.parametrize('hata', [KeyboardInterrupt(), _Kapanis()])
def test_shutdown_exceptions_are_silent(monkeypatch, hata):
    mod, durum = _yukle(monkeypatch, hata, [True])
    node = _SahteNode()
    mod.spin_until_shutdown(node)
    assert node.yok_edildi == 1 and durum['shutdown'] == 1


def test_normal_return_cleans_up(monkeypatch):
    mod, durum = _yukle(monkeypatch, None, [False])
    node = _SahteNode()
    mod.spin_until_shutdown(node)
    assert node.yok_edildi == 1 and durum['shutdown'] == 0


def test_keyboard_interrupt_while_waiting_counts_as_shutdown(monkeypatch):
    """Baglamin kapanmasi beklenirken gelen SIGINT (KeyboardInterrupt) de kapanistir."""
    mod, _ = _yukle(monkeypatch, RuntimeError('x'), [True])

    def uyku(_):
        raise KeyboardInterrupt()

    monkeypatch.setattr(mod.time, 'sleep', uyku)
    mod.spin_until_shutdown(_SahteNode())


def test_destroy_error_during_shutdown_is_ignored(monkeypatch):
    mod, _ = _yukle(monkeypatch, _Kapanis(), [False])
    node = _SahteNode(destroy_hata=RuntimeError('baglam gecersiz'))
    mod.spin_until_shutdown(node)
    assert node.yok_edildi == 1


def test_kapanis_mi_waits_only_as_long_as_needed(monkeypatch):
    mod, durum = _yukle(monkeypatch, None, [True, True, False])
    assert mod.kapanis_mi(5.0) is True and durum['ok_cagri'] == 3
    mod2, _ = _yukle(monkeypatch, None, [True])
    assert mod2.kapanis_mi(0.05) is False


@pytest.mark.skipif(not hasattr(signal, 'SIGINT') or os.name == 'nt', reason='POSIX sinyali gerekir')
@pytest.mark.parametrize('kalici', [False, True])
def test_sigint_after_shutdown_started_does_not_raise(monkeypatch, kalici):
    """Kapanis basladiktan sonra gelen ikinci SIGINT KeyboardInterrupt uretmemeli."""
    mod, _ = _yukle(monkeypatch, None, [False])
    eski = signal.getsignal(signal.SIGINT)
    try:
        mod.sigint_yoksay_asil(kalici)
        os.kill(os.getpid(), signal.SIGINT)
        time.sleep(0.05)                     # isleyici calissin; KeyboardInterrupt gelirse test duser
    except KeyboardInterrupt:
        pytest.fail('SIGINT yok sayilmadi')
    finally:
        signal.signal(signal.SIGINT, eski)
