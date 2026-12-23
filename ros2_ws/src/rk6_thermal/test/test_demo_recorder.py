"""demo_recorder.main: kapanista temiz cikis ve log.jsonl'in kapanmasi.

Video kaydinda gorulen durum (2026-12-14, ~/rk6_results/soru1_v3/video_kayit/launch.log): SIGINT'ten
sonra rclpy.spin 'RCLError: failed to initialize wait set: the given context is not valid' firlatti,
node Traceback basip 1 koduyla cikti. rclpy ve kamera kutuphaneleri olmadan kosar (sahte moduller)."""
import importlib.util
import os
import sys
import types

import pytest

PAKET = os.path.join(os.path.dirname(__file__), '..', 'rk6_thermal')


class _RCLError(RuntimeError):
    """Sahte rclpy RCLError."""


class _Kapanis(Exception):
    """Sahte ExternalShutdownException."""


class _SahteLog:
    def __init__(self):
        self.kapali = False

    def close(self):
        self.kapali = True


class _SahteKayitci:
    son = None

    def __init__(self):
        self.log = _SahteLog()
        self.yok_edildi = 0
        self.log_yok_edilirken_kapali = None
        _SahteKayitci.son = self

    def destroy_node(self):
        self.yok_edildi += 1
        self.log_yok_edilirken_kapali = self.log.kapali


def _yukle(monkeypatch, spin_hata, ok_dizisi):
    """demo_recorder'i sahte rclpy / cv2 / mesaj modulleriyle, GERCEK ros_util ile yukler."""
    durum = {'ok': list(ok_dizisi), 'init': 0, 'shutdown': 0}

    def modul(ad, **ozellik):
        m = types.ModuleType(ad)
        for k, v in ozellik.items():
            setattr(m, k, v)
        monkeypatch.setitem(sys.modules, ad, m)
        return m

    def spin(node):
        if spin_hata is not None:
            raise spin_hata

    def ok():
        return durum['ok'].pop(0) if len(durum['ok']) > 1 else durum['ok'][0]

    def say(anahtar):
        def f(*a, **k):
            durum[anahtar] += 1
        return f

    bos = type('Bos', (), {})
    rclpy = modul('rclpy', spin=spin, ok=ok, init=say('init'), try_shutdown=say('shutdown'))
    rclpy.executors = modul('rclpy.executors', ExternalShutdownException=_Kapanis)
    rclpy.node = modul('rclpy.node', Node=bos)
    rclpy.qos = modul('rclpy.qos', DurabilityPolicy=bos, QoSProfile=bos, ReliabilityPolicy=bos,
                      qos_profile_sensor_data=None)
    modul('cv2')
    modul('cv_bridge', CvBridge=bos)
    modul('sensor_msgs')
    modul('sensor_msgs.msg', Image=bos, Temperature=bos)
    modul('std_msgs')
    modul('std_msgs.msg', Bool=bos, Float64=bos, String=bos)
    monkeypatch.delitem(sys.modules, 'rk6_thermal.ros_util', raising=False)   # sahte rclpy ile yeniden
    spec = importlib.util.spec_from_file_location('demo_recorder_deneme',
                                                  os.path.join(PAKET, 'demo_recorder.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ros_util = sys.modules['rk6_thermal.ros_util']
    monkeypatch.setattr(ros_util, '_sigint_yoksay', lambda kalici=False: None)   # pytest'in isleyicisi kalsin
    monkeypatch.setattr(ros_util, 'KAPANIS_BEKLEME_S', 0.2)
    monkeypatch.setattr(mod, 'DemoRecorder', _SahteKayitci)
    return mod, durum


def _temiz(mod, durum):
    mod.main()
    node = _SahteKayitci.son
    assert durum['init'] == 1 and node.yok_edildi == 1
    assert node.log.kapali is True
    assert node.log_yok_edilirken_kapali is False      # log, node yok edildikten SONRA kapanir
    return node


def test_wait_set_error_after_context_closed_is_a_clean_shutdown(monkeypatch):
    """Kayittaki hata: baglam kapanmis (ok() False), spin RCLError firlatiyor -> Traceback yok."""
    hata = _RCLError('failed to initialize wait set: the given context is not valid, either rcl_init() '
                     'was not called or rcl_shutdown() was called.')
    mod, durum = _yukle(monkeypatch, hata, [False])
    _temiz(mod, durum)
    assert durum['shutdown'] == 0                      # baglam zaten kapali


@pytest.mark.parametrize('hata', [KeyboardInterrupt(), _Kapanis(), None])
def test_normal_shutdown_closes_log(monkeypatch, hata):
    mod, durum = _yukle(monkeypatch, hata, [True])
    _temiz(mod, durum)
    assert durum['shutdown'] == 1


def test_real_callback_error_still_raises_but_log_is_closed(monkeypatch):
    """Baglam gecerliyken gelen hata gercektir (genel bir 'except: pass' yok); log yine kapanir."""
    mod, _ = _yukle(monkeypatch, ValueError('bozuk olay'), [True])
    with pytest.raises(ValueError, match='bozuk olay'):
        mod.main()
    node = _SahteKayitci.son
    assert node.log.kapali is True and node.yok_edildi == 1
