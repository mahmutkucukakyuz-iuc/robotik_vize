"""Sinir (frontier) tabanli otomatik kesif dugumu (bonus) ve senaryolu rota izleyici.

mod 'kesif' : /map'ten sinir kumelerini bulur, Dijkstra ile en uygun sinirin bakis noktasina yol
              planlar, yolu saf takip (pure pursuit) ile izler. Robot bakis noktasina vardigi
              halde sinir temizlenmediyse kume atilmaz; baska bir bakis noktasindan yeniden
              denenir (kume basina 'bakis_deneme_sayisi'). Sinir kalmayinca durur ve (istenirse)
              haritayi kaydeder.
mod 'rota'  : 'rota' parametresindeki noktalara [x1, y1, x2, y2, ...] sirayla gider; yol yine
              guncel harita uzerinde planlanir (bilinmeyen hucreler iyimser olarak gecilebilir).
Iki modda da lazerle carpisma onleme vardir: hareket yonundeki dar sektorde engel 'dur_mesafesi'
icindeyse ileri hiz sifirlanir, robot bir sure geri cekilir ve hedef yeniden planlanir.

Konular: /map, /odom, /scan  ->  /cmd_vel, /kesif/yol (nav_msgs/Path), /kesif/tamamlandi (Bool)
"""
import math
import time

from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import OccupancyGrid, Odometry, Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool

from . import planning as P
from .map_io import save_map
from .pose_buffer import wrap_angle, yaw_from_quat


class Explorer(Node):
    def __init__(self):
        super().__init__('kesif')
        dp = self.declare_parameter
        dp('mod', 'kesif')
        dp('rota', [0.0])
        dp('plan_cozunurluk', 0.10)
        dp('robot_yaricap', 0.22)
        dp('temizlik_mesafesi', 0.5)
        dp('temizlik_agirligi', 2.0)
        dp('min_sinir_boyu', 4)
        dp('kazanc_agirligi', 0.05)
        dp('degistirme_payi', 1.5)
        dp('v_max', 0.30)
        dp('w_max', 1.2)
        dp('ileri_bakis', 0.45)
        dp('hedef_toleransi', 0.25)
        dp('dur_mesafesi', 0.30)
        dp('yeniden_plan_suresi', 2.0)
        dp('ilerleme_zaman_asimi', 12.0)
        dp('bakis_deneme_sayisi', 3)
        dp('bakis_ayrimi', 0.8)
        dp('gorus_menzili', 3.5)
        dp('min_gorunen', 3)
        dp('maks_sure', 1500.0)
        dp('harita_dosyasi', '')
        g = lambda k: self.get_parameter(k).value  # noqa: E731
        self.mode = g('mod')
        r = list(g('rota'))
        self.route = [(r[i], r[i + 1]) for i in range(0, len(r) - 1, 2)] if self.mode == 'rota' else []
        self.prm = {k: g(k) for k in ['plan_cozunurluk', 'robot_yaricap', 'temizlik_mesafesi',
                                      'temizlik_agirligi', 'min_sinir_boyu', 'kazanc_agirligi', 'degistirme_payi',
                                      'v_max', 'w_max', 'ileri_bakis', 'hedef_toleransi',
                                      'dur_mesafesi', 'yeniden_plan_suresi', 'ilerleme_zaman_asimi',
                                      'bakis_deneme_sayisi', 'bakis_ayrimi', 'gorus_menzili', 'min_gorunen',
                                      'maks_sure', 'harita_dosyasi']}
        self.map_msg = None
        self.pose = None
        self.scan = None
        self.path = []          # dunya koordinatlari [(x, y), ...]
        self.goal = None
        self.blacklist = []
        self.attempts = []      # [((vx, vy), hedeflenen kume hucreleri_xy), ...] ulasilan / vazgecilen
        self.target = None      # mevcut hedefin kumesi (planning.choose_frontier info['hedef'])
        self.await_map = None   # hedefe varis zamani: kume hala duruyorsa yeni /map beklenir
        self.given_up = []      # gozlenemez sayilan kume merkezleri (gunluk tekrari olmasin)
        self.n_retry = 0
        self.last_plan = -1e9
        self.progress = (None, 0.0)  # (en iyi mesafe, zaman)
        self.backup_until = 0.0
        self.done = False
        self.t0 = None
        self.goals_reached = 0
        self.travel = 0.0
        self.last_xy = None

        latched = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, '/map', self.on_map, latched)
        self.create_subscription(Odometry, '/odom', self.on_odom, 20)
        self.create_subscription(LaserScan, '/scan', self.on_scan, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.path_pub = self.create_publisher(Path, '/kesif/yol', 1)
        self.done_pub = self.create_publisher(Bool, '/kesif/tamamlandi', latched)
        self.create_timer(0.1, self.control)
        self.get_logger().info(f'mod: {self.mode}' + (f', rota: {self.route}' if self.route else ''))

    # ------------------------------------------------------------------ girdiler
    def on_map(self, msg):
        self.map_msg = msg

    def on_odom(self, msg):
        q = msg.pose.pose.orientation
        x, y = msg.pose.pose.position.x, msg.pose.pose.position.y
        self.pose = (x, y, yaw_from_quat(q.x, q.y, q.z, q.w))
        if self.last_xy is not None:
            self.travel += math.hypot(x - self.last_xy[0], y - self.last_xy[1])
        self.last_xy = (x, y)

    def on_scan(self, msg):
        self.scan = msg

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    # ------------------------------------------------------------------ planlama
    def plan(self):
        m = self.map_msg
        res0 = m.info.resolution
        f = max(int(round(self.prm['plan_cozunurluk'] / res0)), 1)
        res = res0 * f
        ox, oy = m.info.origin.position.x, m.info.origin.position.y
        data = np.array(m.data, dtype=np.int8).reshape(m.info.height, m.info.width)
        state = P.coarse_grid(data, f)
        clear = P.clearance(state, res)
        unknown_ok = self.mode == 'rota'
        trav = P.traversable_mask(state, clear, self.prm['robot_yaricap'], unknown_ok=unknown_ok)
        x, y, _ = self.pose
        cell = (int((y - oy) // res), int((x - ox) // res))
        start = P.nearest_traversable(trav, cell, max(int(0.5 / res), 1))
        if start is None:
            self.get_logger().warning('robot gecilebilir hucrede degil; geri cekiliyor')
            return 'sikisti'
        dist, parent = P.dijkstra(trav, start, res, clear, self.prm['temizlik_mesafesi'],
                                  self.prm['temizlik_agirligi'])
        if self.mode == 'kesif':
            info = {}
            best, n_valid = P.choose_frontier(state, dist, trav, res, self.prm['min_sinir_boyu'],
                                              self.prm['kazanc_agirligi'], blacklist=self.blacklist,
                                              origin=(ox, oy), attempts=self.attempts,
                                              max_attempts=self.prm['bakis_deneme_sayisi'],
                                              sep_m=self.prm['bakis_ayrimi'],
                                              view_range_m=self.prm['gorus_menzili'],
                                              min_visible=self.prm['min_gorunen'], info=info)
            for cxy, n_att, why in info['vazgecilen']:
                if all(math.hypot(cxy[0] - gx, cxy[1] - gy) > 0.5 for gx, gy in self.given_up):
                    self.given_up.append((float(cxy[0]), float(cxy[1])))
                    self.get_logger().info(f'sinir gozlenemez sayildi ({why}, {n_att} deneme): kume merkezi '
                                           f'({cxy[0]:.2f}, {cxy[1]:.2f})')
            if best is None:
                return 'bitti'
            goal_cell, size, _score = best
            new_target = info['hedef']
            # histerezis: mevcut hedef hala ulasilabilir ve hedefledigi kume (ya da hedefin yakininda
            # bir sinir) duruyorsa, yeni aday ancak yolu belirgin bicimde (degistirme_payi) kisaysa
            # degistirilir (hedefler arasi gidip gelmeyi onler; bakis noktasi kumeden uzak olabilir)
            if self.goal is not None:
                gc = (int((self.goal[1] - oy) // res), int((self.goal[0] - ox) // res))
                h, w = state.shape
                if 0 <= gc[0] < h and 0 <= gc[1] < w and np.isfinite(dist[gc]):
                    k = max(int(round(0.6 / res)), 1)
                    frm = P.frontier_mask(state)
                    fr = frm[max(gc[0] - k, 0):gc[0] + k + 1, max(gc[1] - k, 0):gc[1] + k + 1]
                    alive = fr.sum() >= 2
                    if not alive and self.target is not None:
                        fp = P.footprint(state.shape, self.target['hucreler_xy'], res, (ox, oy), 0.3)
                        alive = (frm & fp).sum() >= 2
                    if alive and dist[goal_cell] > dist[gc] - self.prm['degistirme_payi']:
                        goal_cell, size, new_target = gc, 0, self.target
        else:
            if not self.route:
                return 'bitti'
            gx, gy = self.route[0]
            gc = (int((gy - oy) // res), int((gx - ox) // res))
            goal_cell = P.nearest_traversable(trav & np.isfinite(dist), gc, max(int(0.6 / res), 1))
            if goal_cell is None:
                self.get_logger().warning(f'rota noktasi ({gx:.2f}, {gy:.2f}) ulasilamaz, atlaniyor')
                self.route.pop(0)
                return 'yok'
            size = 0
            new_target = None
        cells = P.extract_path(parent, goal_cell)
        pts = [(ox + (c + 0.5) * res, oy + (r + 0.5) * res) for r, c in cells]
        new_goal = pts[-1]
        if self.goal is None or math.hypot(new_goal[0] - self.goal[0], new_goal[1] - self.goal[1]) > 0.3:
            self.progress = (None, self.now())
            nt = new_target
            if nt is not None and nt['tur'] == 'tekrar':
                self.n_retry += 1
                c = nt['hucreler_xy'].mean(axis=0)
                self.get_logger().info(
                    f'sinir temizlenmedi -> baska bakis noktasindan tekrar (deneme {nt["deneme"]}/'
                    f'{self.prm["bakis_deneme_sayisi"]}): kume merkezi ({c[0]:.2f}, {c[1]:.2f}), bakis '
                    f'({new_goal[0]:.2f}, {new_goal[1]:.2f}), gorulen hedef {nt["gorulen"]}/{nt["hedef_sayisi"]}')
            self.get_logger().info(f'yeni hedef ({new_goal[0]:.2f}, {new_goal[1]:.2f}), yol '
                                   f'{dist[goal_cell]:.2f} m' + (f', sinir boyu {size}' if size else '')
                                   + (f', bakis {nt["tur"]}' if nt is not None else ''))
        self.goal = new_goal
        self.target = new_target
        self.path = pts
        self.publish_path(m.header.frame_id or 'map')
        return 'ok'

    def publish_path(self, frame):
        p = Path()
        p.header.frame_id = frame
        p.header.stamp = self.get_clock().now().to_msg()
        for x, y in self.path:
            ps = PoseStamped()
            ps.header = p.header
            ps.pose.position.x = x
            ps.pose.position.y = y
            ps.pose.orientation.w = 1.0
            p.poses.append(ps)
        self.path_pub.publish(p)

    def record_attempt(self):
        """Ulasilan / vazgecilen bakis noktasini hedefledigi kumeyle kaydeder. Donus: kume guncel
        haritada hala duruyor mu (o zaman karar icin yeni /map beklenir)."""
        if self.mode != 'kesif' or self.target is None or self.goal is None:
            return False
        cxy = self.target['hucreler_xy']
        self.attempts.append((tuple(self.goal), cxy))
        m = self.map_msg
        res0 = m.info.resolution
        f = max(int(round(self.prm['plan_cozunurluk'] / res0)), 1)
        data = np.array(m.data, dtype=np.int8).reshape(m.info.height, m.info.width)
        state = P.coarse_grid(data, f)
        fp = P.footprint(state.shape, cxy, res0 * f, (m.info.origin.position.x, m.info.origin.position.y), 0.3)
        return bool((P.frontier_mask(state) & fp).sum() >= 2)

    # ------------------------------------------------------------------ guvenlik
    def front_clear(self, direction=0.0, half_angle=0.6):
        """Hareket yonundeki (0: ileri, pi: geri) sektorde en yakin engel mesafesi."""
        s = self.scan
        if s is None:
            return math.inf
        r = np.asarray(s.ranges, dtype=np.float64)
        a = s.angle_min + s.angle_increment * np.arange(r.size)
        d = np.abs((a - direction + np.pi) % (2.0 * np.pi) - np.pi)
        sel = (d <= half_angle) & np.isfinite(r) & (r >= s.range_min)
        return float(r[sel].min()) if sel.any() else math.inf

    # ------------------------------------------------------------------ kontrol dongusu
    def stop(self):
        self.cmd_pub.publish(Twist())

    def finish(self, why):
        self.stop()
        self.done = True
        el = self.now() - (self.t0 or self.now())
        self.get_logger().info(f'KESIF TAMAMLANDI ({why}): sure {el:.0f} s (sim), yol {self.travel:.1f} m, '
                               f'ulasilan hedef {self.goals_reached}')
        if self.mode == 'kesif':
            self.get_logger().info(f'bakis noktasi: yeniden deneme {self.n_retry}, gozlenemez sayilan kume '
                                   f'{len(self.given_up)}')
        fn = self.prm['harita_dosyasi']
        if fn and self.map_msg is not None:
            m = self.map_msg
            data = np.array(m.data, dtype=np.int8).reshape(m.info.height, m.info.width)
            pgm, yml = save_map(fn, data, m.info.resolution,
                                (m.info.origin.position.x, m.info.origin.position.y, 0.0))
            self.get_logger().info(f'harita kaydedildi: {pgm}, {yml}')
        self.done_pub.publish(Bool(data=True))

    def control(self):
        if self.done:
            return
        if self.map_msg is None or self.pose is None or self.scan is None:
            return
        t = self.now()
        if self.t0 is None:
            self.t0 = t
        if t - self.t0 > self.prm['maks_sure']:
            self.finish('sure doldu')
            return
        if t < self.backup_until:
            cmd = Twist()
            cmd.linear.x = -0.12 if self.front_clear(math.pi, 0.5) > 0.25 else 0.0
            cmd.angular.z = 0.6
            self.cmd_pub.publish(cmd)
            return

        if self.await_map is not None:
            # hedefe varildi ve hedeflenen kume eski haritada hala duruyordu: karar (yeniden deneme mi,
            # temizlendi mi) varistan sonra yayinlanan /map ile verilsin (en fazla 1.5 s beklenir)
            st = self.map_msg.header.stamp
            if st.sec + st.nanosec * 1e-9 < self.await_map and t < self.await_map + 1.5:
                self.stop()
                return
            self.await_map = None

        if self.goal is None or t - self.last_plan > self.prm['yeniden_plan_suresi']:
            self.last_plan = t
            st = self.plan()
            if st == 'bitti':
                self.finish('ulasilabilir sinir kalmadi' if self.mode == 'kesif' else 'rota bitti')
                return
            if st == 'sikisti':
                self.backup_until = t + 1.5
                return
            if st != 'ok':
                self.goal = None
                return

        x, y, yaw = self.pose
        gx, gy = self.goal
        dgoal = math.hypot(gx - x, gy - y)
        if dgoal < self.prm['hedef_toleransi']:
            self.goals_reached += 1
            self.blacklist.append(self.goal)        # ayni noktaya donup dongu kurmasin
            if self.record_attempt():
                self.await_map = t
            if self.mode == 'rota' and self.route:
                self.get_logger().info(f'rota noktasi {self.route[0]} tamam')
                self.route.pop(0)
            self.goal = None
            self.stop()
            return
        best, since = self.progress
        if best is None or dgoal < best - 0.1:
            self.progress = (dgoal, t)
        elif t - since > self.prm['ilerleme_zaman_asimi']:
            self.get_logger().warning(f'hedefe ilerleme yok, kara listeye: ({gx:.2f}, {gy:.2f})')
            self.blacklist.append(self.goal)
            self.record_attempt()
            if self.mode == 'rota' and self.route:
                self.route.pop(0)
            self.goal = None
            self.backup_until = t + 1.5
            return

        # saf takip: yol uzerinde ileri_bakis kadar ilerideki nokta
        L = self.prm['ileri_bakis']
        pts = self.path
        i_near = min(range(len(pts)), key=lambda i: (pts[i][0] - x) ** 2 + (pts[i][1] - y) ** 2)
        target = pts[-1]
        for px, py in pts[i_near:]:
            if math.hypot(px - x, py - y) >= L:
                target = (px, py)
                break
        alpha = wrap_angle(math.atan2(target[1] - y, target[0] - x) - yaw)
        cmd = Twist()
        wmax = self.prm['w_max']
        if abs(alpha) > 0.8:
            cmd.angular.z = math.copysign(min(wmax, 1.5 * abs(alpha)), alpha)
        else:
            v = self.prm['v_max'] * (1.0 - 0.6 * abs(alpha) / 0.8)
            v = min(v, 0.5 * dgoal + 0.08)
            front = self.front_clear(0.0, 0.6)
            if front < self.prm['dur_mesafesi']:
                self.get_logger().warning(f'onde engel {front:.2f} m: duruluyor, yeniden plan')
                self.stop()
                self.backup_until = t + 1.2
                self.last_plan = -1e9
                return
            if front < self.prm['dur_mesafesi'] + 0.3:
                v = min(v, 0.1)
            cmd.linear.x = v
            cmd.angular.z = max(-wmax, min(wmax, 2.0 * v * math.sin(alpha) / L + 0.8 * alpha))
        self.cmd_pub.publish(cmd)


def main():
    rclpy.init()
    node = Explorer()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    except Exception:  # noqa: BLE001  (Ctrl+C sirasinda baglam kapanirsa sessiz cik)
        if rclpy.ok():
            raise
    finally:
        try:
            node.stop()
        except Exception:  # noqa: BLE001
            pass
        node.destroy_node()
        rclpy.try_shutdown()
    time.sleep(0.1)
