#!/usr/bin/env python3
"""소대 대 소대 교전 시험 v1 (게임 설계 검토용, 게임 코드 아님) — 2026-12-11.

시나리오: 소련 공격(T-72B(1989) 4 + BMP-2 3)이 숲 가장자리(3,000/2,000/1,500m)에서 나와 개활지를 건너 서방 방어선(M1A1 HA 4 + M2A2 2, 차체 은폐)을 친다. 주간·맑음.
재사용: 전차 구역·관통(sim_frontal_bands), 내부 피해(sim_internal_damage), HEAT 배율·CE·K5(sim_ammo_ev), 사통(sim_duel).

주요 규칙(정본 연결):
- 관측: GROUND_OBSERVATION §4-A·4-C·4-E·4-G (채널 식별 거리 × 크기 × √노출, 단계 시간 식, 이동·사격 보정). 같은 편이 분류한 표적은 다른 차량도 즉시 '탐지'(무전 보고).
- 사격: 분류 이상이면 사격. 전차 σ = GUN_LAYING_FCS. 공격 측 전차는 짧은 정지 사격, BMP-2는 콩쿠르스 유도 중 정지.
- 표적·탄종: 관통 확률이 가장 높은 표적(90% 안이면 가까운 쪽). 전차 → 전차 APFSDS, 전차 → IFV HEAT. ATGM은 전차 가중 1.0 · IFV 0.8. 기관포는 IFV만.
- 야간·조명탄·포병 연막: ARTILLERY §1-F~1-H (`smokeillum` 모드).
- 연막: SMOKE_OBSCURANTS — 소련 사전 연막(출현과 동시에 250m 앞, 10초 형성, 75초), 서방 이탈 시 자기 연막(적외선, 2초).
  일반 연막 너머는 열상이 있으면 보이되 레이저 거리측정 불가(목측 오차). SACLOS 유도는 §2-B 표.
- 교전 이탈: 승무원 중상 2명 이상 또는 주포 기능상실 → 후진·연막 → 15초 뒤 전장 이탈(A안).
- IFV 내부: INTERNAL_DAMAGE_LAYOUT §4-H 정면 칸을 단순화(차체 정면 → 엔진(기동 불능)·조종수, 포탑 정면 → 포탑 승무원·즉용탄).
단순화(v1): 정면 교전만(측면 각도 무시), 스트레스·공황 생략(전문 등급 고정), 지형 기복 없음, 보병 없음, 포병 없음.
승패: 공격 측 2대 이상이 방어선 300m 안 도달 → 공격 성공. 공격 측 전투 가능 30% 미만 → 방어 성공. 420초 제한(v2 지형 시험은 600초).
v2(지형): 능선(그 너머 20m 밖은 사각, 20m 안은 차체 은폐), 얕은 숲(시선 깊이 50m당 ×0.7, 150m 초과 차단, 숲 가장자리 표적 ×0.6, 숲 안 이동 ×0.5).
  공격 측 전차는 능선 꼭대기에서 25초 엄호 사격 후 BMP와 함께 전진. 연막 모드: 없음 / 무조건 / 판단 규칙(SMOKE_OBSCURANTS §4-B).
실행: python3 scripts/sim_platoon.py [N]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_ammo_ev as A  # noqa: E402
import sim_duel as D  # noqa: E402
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402

DT = .25
GRADE = "전문"
V = D.GRADE_V[GRADE]
OBS_SPD = D.curve(V, D.OBS_SPEED)
RANGE_ERR = D.RANGE_ERR[GRADE]
KEY = next(iter(S.SKILL))

TYPES = {
    "M1A1 HA": dict(kind="tank", side="W", hp=1400, fcs=5, ident=3000, size=1.0, thermal=True, fam="에이브럼스", night_ident=2000, night_cap=4000,
                    ke="M829A1", heat=("M830", 480, 435, 1140), reload=6.0, ke_v=1575,
                    smoke=("적외선", 2.0, 30, 58, 60, 2)),
    "M2A2": dict(kind="ifv", side="W", hp=650, fcs=4, ident=3000, night_ident=2000, night_cap=4000, size=.95, thermal=True, armor=(80, 85, 80, 85), liner=True,
                 atgm=dict(name="TOW 2", ce=880, base=588, v=195, sig=.35, ammo=7, ready=2, reload=40.0, beacon="열"),
                 ac=dict(name="M791", ke10=80, ke2k=55, base=87, v=1345, burst=3, cyc=2.5, sig=.45),
                 smoke=("적외선", 2.0, 30, 40, 60, 1)),
    "T-72B (1989)": dict(kind="tank", side="E", hp=1200, fcs=3, ident=3000, size=1.0, thermal=False, fam="소련 자동장전", night_ident=800, night_cap=1500,
                         ke="3BM42", heat=("3BK29", 650, 435, 915), reload=7.1, ke_v=1700,
                         smoke=("일반", 10.0, 250, 108, 75, 2)),
    "BMP-2": dict(kind="ifv", side="E", hp=500, fcs=2, ident=2500, night_ident=600, night_cap=1000, size=.95, thermal=False, armor=(45, 45, 30, 30), liner=False,
                  atgm=dict(name="콩쿠르스", ce=600, base=598, v=210, sig=.45, ammo=4, ready=1, reload=25.0, beacon="근적외"),
                  ac=dict(name="3UBR6", ke10=65, ke2k=30, base=85, v=970, burst=3, cyc=2.5, sig=.55),
                  smoke=("일반", 10.0, 250, 162, 75, 1)),
}


class U:
    def __init__(self, name, x, y, cover):
        self.name, self.t = name, TYPES[name]
        self.side, self.kind = self.t["side"], self.t["kind"]
        self.x, self.y, self.cover = x, y, cover
        self.hp = self.t["hp"]
        self.inj, self.mods = {}, {}
        self.dead = self.out = False
        self.retreat_t = None
        self.immobile = False
        self.moving = self.side == "E"
        self.halt_until = -1
        self.ready_t = 0.0
        self.aim_t = None
        self.target = None
        self.last_target = None
        self.fired_t = -99
        self.stage = {}      # 대상 id → (단계, 진행)
        self.smokes_left = self.t["smoke"][5]
        if "atgm" in self.t:
            self.m_ammo, self.m_ready = self.t["atgm"]["ammo"], self.t["atgm"]["ready"]
            self.m_reload_until = 0.0
            self.guiding = None
        self.ac_t = 0.0
        self.stress, self.st_last = 0.0, -99.0
        self.last_arty = -99.0
        self.shake_peak, self.shake_t, self.hold_since = 1.0, -99.0, None

    @property
    def alive(self):
        return not self.dead and not self.out

    def serious(self):
        return sum(I.inj_state(v) == "중상" for v in self.inj.values())


def smoke_on_line(smokes, a, b, t):
    """a-b 선분을 가로지르는 형성된 연막 중 가장 강한 종류. 포병 연막은 두께 d(앞뒤 폭)가 있다."""
    best = None
    for sm in smokes:
        if not (sm["t0"] <= t <= sm["t1"]):
            continue
        y, hd = sm["y"], sm.get("d", 0.0) / 2
        lo, hi = min(a.y, b.y), max(a.y, b.y)
        if hi < y - hd or lo > y + hd:
            continue
        yc = min(max(y, lo), hi)
        if a.y == b.y:
            x = a.x
        else:
            f = (yc - a.y) / (b.y - a.y)
            x = a.x + f * (b.x - a.x)
        if abs(x - sm["x"]) <= sm["w"] / 2:
            if sm["kind"] == "적외선":
                return "적외선"
            best = "일반"
    return best


def smoke_thermal(smokes, a, b, t):
    """a-b 선을 가로지르는 포병 인 계열 연막의 열상 배율(가장 짙은 것). 차량 연막탄은 1.0.
    ARTILLERY §1-F: 0.4 + 0.5 × (지난 시간 ÷ 지속)^1.5 — 처음엔 꽤 막다가 후반에 빠르게 뚫린다. HC는 0.8 → 0.9."""
    m = 1.0
    for sm in smokes:
        th = sm.get("th")
        if not th or not (sm["t0"] <= t <= sm["t1"]):
            continue
        if smoke_on_line([sm], a, b, t):
            f = (t - sm["t0"]) / max(1e-6, sm["t1"] - sm["t0"])
            m = min(m, th[0] + (th[1] - th[0]) * f ** 1.5)
    return m


GATE_DIV = 1.0  # 열상 사수가 포병 연막 너머로 쏠 수 있는 거리 = 식별 ÷ GATE_DIV (0.6 = 분류 거리, 1.0 = 식별 거리)


def smoke_blocks(sh, tg, sm, smokes, t):
    """연막이 사격을 막는가. 열상 사수도 포병 인 계열 연막 너머로는 분류 거리(열상 식별 × 배율 ÷ 0.6)까지만 쏜다."""
    if sm == "적외선" or (sm == "일반" and not sh.t["thermal"]):
        return True
    if sm == "일반":
        thm = smoke_thermal(smokes, sh, tg, t)
        if thm < 1.0:
            Ir, _ = ident_range(sh, tg, sm, thm)
            return dist(sh, tg) > Ir / GATE_DIV
    return False


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


# ---- 스트레스 (MODULE_CREW_AMMO_INCIDENTS §8.5·8.5-B·8.6·8.7, 차량 하나에 승무원 평균 하나로 단순화) ----
STRESS_ON = False
# 2026-12-15 시험 인자(기본값이면 이전과 같음): 차량 피해 배율, 직사 스트레스 배율, 목격 배율, 확장 사건(+2 피격·유폭 목격·공황 발작)
VDMG = 1.0
STRESS_K = 1.0
WIT_K = 1.0
EXT = False


def stage(u):
    x = u.stress
    return 0 if x < 20 else 1 if x < 40 else 2 if x < 60 else 3 if x < 80 else 4


def spd(u):
    return D.STAGE_SPEED[stage(u)] if STRESS_ON else 1.0


def prec(u):
    return D.STAGE_PREC[stage(u)] if STRESS_ON else 1.0


def add_stress(u, amt, t, cap=100.0):
    if not STRESS_ON or not u.alive:
        return
    if EXT and u.stress >= 80 and amt >= 8:
        u.panic_until = t + 10          # 공황 발작(§8.5): 큰 사건마다 10초
        u.panics = getattr(u, "panics", 0) + 1
    if u.stress < cap:
        u.stress = min(cap, u.stress + amt)
    u.max_st = max(getattr(u, "max_st", 0.0), u.stress)
    u.st_last = t


def dstress(u, amt, t):
    add_stress(u, amt * STRESS_K, t)


def recover(u):
    if STRESS_ON and u.alive and u.stress >= 40 and u.st_last > -98:
        rate = 22.5 if u.stress >= 80 else 9.0
        u.stress = max(40.0, u.stress - rate / 60 * DT)


# ---- 포격 흔들림 (§8-A.4.1 구조, 포격용 — 2026-12-11) ----
SHAKE_ON = False
COORD_SIG, OBS_SIG0 = 50.0, 40.0   # 좌표 사격·관측 첫 일제 조준점 오차(2026-12-11 사용자: 오차 줄임)
SHAKE_CAL = {"120mm 박격포": .8, "122mm 곡사포": .8, "152mm": 1.0, "155mm": 1.0, "203mm": 1.2, "122mm 로켓(BM-21)": .8}


def shake(u, t):
    dt = t - u.shake_t
    if dt > 4:
        return 1.0
    return u.shake_peak if dt <= 1 else 1 + (u.shake_peak - 1) * (1 - (dt - 1) / 3)


def add_shake(u, t, k):
    if not SHAKE_ON or k <= 0:
        return
    cur = shake(u, t)
    new = 1 + k
    if cur > 1.0:
        new = max(cur, new) + .2
    u.shake_peak, u.shake_t = min(2.2, new), t


def held(u, t):
    """흔들림 σ 배율이 1.2 아래로 내려올 때까지 최대 4초 사격 보류(§8-A.4.1)."""
    if EXT and t < getattr(u, "panic_until", -1):
        return True
    if shake(u, t) > 1.2:
        if u.hold_since is None:
            u.hold_since = t
        if t - u.hold_since < 4:
            return True
    u.hold_since = None
    return False


# ---- 포병 (ARTILLERY.md §1-B·1-C·1-E, sim_artillery 값) ----
import sim_artillery as AR  # noqa: E402
SIDE_CE = {"M1A1 HA": 270, "M2A2": 65, "T-72B (1989)": 180, "BMP-2": 20}
TOP_CE = {"M1A1 HA": 40, "M2A2": 20, "T-72B (1989)": 40, "BMP-2": 5}
FOOT = {"tank": (3.6, 7.0), "ifv": (3.2, 6.6)}


def arty_salvo(rng, units, aims, shell, per_aim, aim_sig, t, log, dpicm=None, surprise=False):
    """aims: 조준점 목록, per_aim: 조준점마다 발수. HE: 파편·직격·모듈·스트레스. dpicm: sim_artillery.DPICM 키."""
    R50, mx, n, near_d, top_th, direct, disp = AR.SHELL[shell]
    for (ax0, ay0) in aims:
        ax, ay = ax0 + rng.gauss(0, aim_sig), ay0 + rng.gauss(0, aim_sig)
        for _g in range(per_aim):
            bx, by = ax + rng.gauss(0, disp * 10000), ay + rng.gauss(0, disp * 10000)
            for u in units:
                if not u.alive:
                    continue
                r = math.hypot(bx - u.x, by - u.y)
                sur = 2 if (surprise or t - u.last_arty > 30) else 1
                nearf = 1.0 if r <= R50 else max(0.0, 1 - (r - R50) / (2 * R50))
                near2 = 1.0 if r <= R50 else max(0.0, (3 * R50 - r) / (2 * R50)) ** 2   # 흔들림: 3 × R50까지, 멀수록 제곱으로 약해짐(2026-12-11)
                if near2 > 0:
                    add_shake(u, t, SHAKE_CAL[shell] * near2)
                if nearf > 0:
                    add_stress(u, AR.ST_BASE[shell] * nearf * sur, t, cap=79)
                    u.last_arty = t
                if dpicm:
                    nsub, a, b, ce, dmg, fatal, dud, _ = AR.DPICM[dpicm]
                    if ((u.x - bx) / a) ** 2 + ((u.y - by) / b) ** 2 <= 1:
                        fw, fl = FOOT[u.kind]
                        lam = nsub * (1 - dud) * fw * fl / (math.pi * a * b)
                        k, L, pp = 0, math.exp(-lam), 1.0
                        while True:
                            pp *= rng.random()
                            if pp < L:
                                break
                            k += 1
                        for _h in range(k):
                            c = TOP_CE[u.name] + (460 if u.name == "T-72B (1989)" and rng.random() < .35 else 0)
                            if ce > c:
                                u.hp -= dmg
                                log["pen"]["DPICM"] = log["pen"].get("DPICM", 0) + 1
                                add_stress(u, 10, t)
                                for m in ("포수", "전차장", "조종수"):
                                    if rng.random() < .38 * .5 * .6:   # 약한 HEAT ×0.6
                                        u.inj[m] = u.inj.get(m, 0) + rng.uniform(10, 75)
                                if rng.random() < fatal:
                                    kill(u, log, "DPICM")
                            else:
                                add_stress(u, 2, t)
                        if u.hp <= 0:
                            kill(u, log, "DPICM")
                    continue
                if abs(bx - u.x) <= 1.6 and abs(by - u.y) <= 3.4 and TOP_CE[u.name] <= top_th:
                    u.hp -= direct
                    add_stress(u, 10, t)
                    if u.hp <= 0:
                        kill(u, log, shell)
                    continue
                p = AR.p_hit(shell, r)
                if p <= 0:
                    continue
                if AR.frag_ce(shell, r) > SIDE_CE[u.name]:
                    u.hp -= near_d * p
                    if u.hp <= 0:
                        kill(u, log, shell)
                for m in ("관측장비", "사격통제", "기관총", "주행장치"):
                    if rng.random() < .3 * p:
                        u.mods[m] = u.mods.get(m, 0) + rng.uniform(15, 45)
                        if m == "주행장치" and rng.random() < .3:
                            u.immobile = True


# 지형 (v2): 능선(가로선 y) + 얕은 숲(직사각형). GROUND_OBSERVATION §4-H 초안.
TERRAIN = dict(ridges=[], forests=[])
CREST = 20.0          # 능선 너머 이 거리 안이면 차체 은폐로 보임, 그 밖은 사각
FOREST_K, FOREST_STEP, FOREST_BLOCK, EDGE_K = .7, 50.0, 150.0, .6


def in_forest(u, pad=0.0):
    return any(x0 - pad <= u.x <= x1 + pad and y0 - pad <= u.y <= y1 + pad for x0, x1, y0, y1 in TERRAIN["forests"])


def forest_depth(a, b):
    """a-b 선분이 숲 안을 지나는 길이(m) — 20분할 근사."""
    if not TERRAIN["forests"]:
        return 0.0
    lo_x, hi_x, lo_y, hi_y = min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y)
    if not any(x0 <= hi_x and x1 >= lo_x and y0 <= hi_y and y1 >= lo_y for x0, x1, y0, y1 in TERRAIN["forests"]):
        return 0.0
    n, inside = 20, 0
    for i in range(n):
        f = (i + .5) / n
        x, y = a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in TERRAIN["forests"]):
            inside += 1
    return dist(a, b) * inside / n


def terrain_los(a, b):
    """(가려짐, 거리 배율). 능선 반대편 CREST 밖이면 가려짐. 숲은 깊이 50m당 ×0.7, 150m 초과 차단, 표적이 숲 가장자리면 ×0.6."""
    for yr in TERRAIN["ridges"]:
        if (a.y - yr) * (b.y - yr) < 0 and abs(a.y - yr) > CREST and abs(b.y - yr) > CREST:
            return True, 0.0
    dep = forest_depth(a, b)
    if dep > FOREST_BLOCK:
        return True, 0.0
    m = FOREST_K ** (dep / FOREST_STEP)
    if in_forest(b, 20):
        m *= EDGE_K
    return False, m


def on_crest(u):
    return any(0 <= (u.y - yr) <= CREST for yr in TERRAIN["ridges"]) if u.side == "E" else False


NIGHT = False
ILLUM = []   # 조명탄: dict(x, y, r, t0, t1) — 밝은 구역 r(주간 광학 ×0.5), 흐린 구역 2r(×0.2)


def lit(tg, t):
    L = 0.0
    for f in ILLUM:
        if f["t0"] <= t <= f["t1"]:
            d = math.hypot(tg.x - f["x"], tg.y - f["y"])
            L = max(L, .5 if d <= f["r"] else (.2 if d <= 2 * f["r"] else 0.0))
    return L


def ident_range(o, tg, sm, thm=1.0):
    """관측자 o가 표적 tg를 볼 때의 식별 거리(None = 못 봄), 레이저 거리측정 가능 여부. thm = 포병 연막 열상 배율."""
    if sm == "적외선" or (sm == "일반" and not o.t["thermal"]):
        return None, False
    if NIGHT:
        base = o.t["night_ident"]
        if not o.t["thermal"]:
            base = max(base, o.t["ident"] * lit(tg, _T[0]))
        elif sm == "일반":
            base = 2000 * thm
    else:
        base = 2000 * thm if sm == "일반" else o.t["ident"]
    expo = math.sqrt(.5) if tg.cover == "half" else 1.0
    return base * tg.t["size"] * expo, sm is None


def det_cap(o, tg, t):
    """탐지 상한. 밤에 조명 없는 표적은 야간 장비 상한, 포구 화염(사격 후 5초)이면 상한 무시."""
    if not NIGHT or t - tg.fired_t < 5:
        return 10000
    if not o.t["thermal"] and lit(tg, t) > 0:
        return 5000
    return o.t["night_cap"]


def observe(o, tg, t, smokes, shared):
    sm = smoke_on_line(smokes, o, tg, t)
    Ir, _ = ident_range(o, tg, sm, smoke_thermal(smokes, o, tg, t) if sm == "일반" else 1.0)
    blk, tm = terrain_los(o, tg)
    if blk:
        Ir = None
    elif Ir is not None:
        Ir *= tm
    st, prog = o.stage.get(id(tg), (0, 0.0))
    if shared and st < 1:
        st, prog = 1, 0.0
    if Ir is None or st >= 3:
        o.stage[id(tg)] = (st, prog)
        return
    d = dist(o, tg)
    det_mult = 1.3 if tg.moving else 1.0
    if t - tg.fired_t < 5:
        det_mult *= 2
    cap = det_cap(o, tg, t)
    D_ = [min(Ir / .3 * det_mult, cap), min(Ir / .6, cap), min(Ir, cap)][st]
    if d > D_:
        o.stage[id(tg)] = (st, prog)
        return
    qual = (.5 if o.moving else 1.0) * (2.0 if (st == 0 and tg.moving) else 1.0) * (.5 if shake(o, t) > 1.2 else 1.0)
    obsm = {"정상": 1.0, "경미": .9, "중간": .75, "심각": .5, "기능상실": .3}.get(I.mod_state(o.mods.get("관측장비", 0)), 1.0)
    need = [4, 3, 4][st] * (.5 + 1.5 * (d / D_) ** 2) / (OBS_SPD * qual * spd(o) * obsm)
    prog += DT
    if prog >= need:
        st, prog = st + 1, 0.0
    o.stage[id(tg)] = (st, prog)


_T = [0.0]


def log_t():
    return _T[0]


def sigma_gun(sh, tg, sm_lrf_lost, v):
    fbase, lead, _, _ = D.FCS_GEN[sh.t["fcs"]]
    d = dist(sh, tg)
    s = d / 1000 * fbase
    if tg.moving:
        s *= lead
    s *= D.MOD_SIGMA[I.mod_state(sh.mods.get("주포/약실", 0))] * D.FCS_S[I.mod_state(sh.mods.get("사격통제", 0))]
    gun_inj = D.INJ_EFF_A[I.inj_state(sh.inj.get("포수", 0))]
    s /= gun_inj * prec(sh)
    s *= shake(sh, log_t())
    if sm_lrf_lost:
        sv = RANGE_ERR * d * 9.81 * d / v ** 2
        s = math.sqrt(s * s + .5 * sv * sv)
    return s


def hit_tank(rng, sh, tg, rnd_kind, P, base, cal, sig, cls, log, wpn, glacis_k=1.0):
    if EXT:
        dstress(tg, 2, log.get("t", 0))      # 근처 착탄·비관통 피격 +2
    Z = S.zones(tg.name, sig, "half" if tg.cover == "half" else 0, KEY, P if rnd_kind == "KE" else 400)
    u, acc, z = rng.random(), 0.0, None
    for zz in Z:
        acc += zz[1]
        if u < acc:
            z = zz
            break
    if z is None:
        return
    name, _, R, era, cov, ric = z
    zname = "포탑" if name == "포탑" else f"차체 전면:{name}"
    if rnd_kind == "KE":
        if ric and rng.random() < ric:
            return
        if era and rng.random() * 100 < cov:
            R += 120 if era == "K5" else 5
        if P <= R:
            return
        r = (P - R) / P
        pk = D.CURVE_PEAK[cal]
        rc = pk + (r - pk) * D.CURVE_STRETCH if r > pk else r
        tg.hp -= VDMG * base * max(.65, S.interp(rc, *S.CURVES[cal]))
    else:
        ce, key = A.ce_of(tg.name, zname)
        if key == "경사판" and rng.random() < A.GLACIS_HEAT.get(tg.name, 0) * glacis_k:
            return
        if rng.random() < A.K5.get(tg.name, {}).get(key, 0):
            ce += 460
        if P <= ce:
            return
        r = (P - ce) / P
        tg.hp -= VDMG * base * A.heat_mult(r)
    log["pen"][wpn] = log["pen"].get(wpn, 0) + 1
    dstress(tg, 10, log.get("t", 0))
    face = "포탑 전면" if name == "포탑" else "차체 전면"
    ov = I.band_ammo(tg.t["fam"], name) if face == "차체 전면" else None
    _, _, _, am = I.internal_roll(rng, tg.t["fam"], face, cls, r, ov, tg.inj, None, tg.mods)
    if am == "치명" or tg.hp <= 0:
        kill(tg, log, wpn, boom=am == "치명")


IFV_CLS = {"KE": (.8, .5), "HEAT": (.5, .8), "ATGM": (.6, .9), "AC": (.2, .15)}


def hit_ifv(rng, sh, tg, rnd_kind, P, base, sig, log, wpn):
    if EXT:
        dstress(tg, 2, log.get("t", 0))
    H = 2.5 * (.5 if tg.cover == "half" else 1.0)
    x, y = rng.gauss(0, sig), rng.gauss(0, sig)
    if abs(x) > 1.6 or abs(y) > H / 2:
        return
    turret = (y > H / 2 - .9) if tg.cover != "half" else rng.random() < .7
    hke, hce, tke, tce = tg.t["armor"]
    R = (tke if turret else hke) if rnd_kind in ("KE", "AC") else (tce if turret else hce)
    if P <= R:
        return
    log["pen"][wpn] = log["pen"].get(wpn, 0) + 1
    dstress(tg, 10, log.get("t", 0))
    mult = {"KE": .98, "HEAT": 1.3, "ATGM": 1.3, "AC": 1.0}[rnd_kind]
    tg.hp -= VDMG * base * mult
    frag, ign = IFV_CLS[rnd_kind]
    ln = .5 if tg.t.get("liner") else 1.0
    if turret:
        for m in ("전차장", "포수"):
            if rng.random() < .38 * frag * ln:
                tg.inj[m] = tg.inj.get(m, 0) + rng.uniform(10, 75) * (.7 + .4 * frag)
        if rng.random() < .20 * ign and rng.random() < .35:
            return kill(tg, log, wpn, boom=True)
        if rng.random() < .20 * frag:
            tg.mods["주포/약실"] = tg.mods.get("주포/약실", 0) + rng.uniform(15, 60)
    else:
        if rng.random() < .40 * frag:
            tg.immobile = tg.immobile or rng.random() < .5
        if rng.random() < .21 * frag * ln:
            tg.inj["조종수"] = tg.inj.get("조종수", 0) + rng.uniform(10, 75) * (.7 + .4 * frag)
    if tg.hp <= 0:
        kill(tg, log, wpn)


def kill(tg, log, wpn, boom=False):
    if not tg.dead:
        own = SIDES.get(tg.side, ([], []))[0]
        for f in own:
            if f is not tg and f.alive:
                near = dist(f, tg) <= 300
                amt = (9 if (EXT and boom) else 6) if near else 3      # §8.5 목격: 300m 안 +6(유폭 +9), 먼 거리 +3
                if WIT_K != 1.0 or STRESS_K != 1.0:
                    dstress(f, amt * WIT_K, log.get("t", 0))
                else:
                    add_stress(f, amt, log.get("t", 0))
        tg.dead = True
        log["kill"][wpn] = log["kill"].get(wpn, 0) + 1


SIDES = {}


def check_retreat(u, t, smokes):
    if u.alive and u.retreat_t is None and (u.serious() >= 2 or I.mod_state(u.mods.get("주포/약실", 0)) == "기능상실"):
        u.retreat_t = t
        u.target = None
        own, foes = SIDES.get(u.side, ([], []))
        if SMOKE_MODE == "naive" or (SMOKE_MODE == "rule" and smoke_useful(u, own, foes, retreat=True)):
            lay_smoke(u, t, smokes)


SMOKE_MODE = "rule"   # none / naive / rule
TMAX = 420


def smoke_useful(u, own, foes, retreat=False):
    """연막이 상대 눈을 자기 편보다 더 가리면 친다(SMOKE_OBSCURANTS §4-B)."""
    kind = u.t["smoke"][0]
    blind = lambda x: kind == "적외선" or not x.t["thermal"]  # noqa: E731
    fo = [x for x in foes if x.alive]
    ow = [x for x in own if x.alive]
    be = sum(blind(x) for x in fo) / max(1, len(fo))
    if retreat:
        return be > 0 or any(getattr(x, "guiding", None) and x.t["atgm"]["beacon"] != "열" for x in fo if "atgm" in x.t)
    bo = sum(blind(x) for x in ow) / max(1, len(ow))
    return be > bo


def lay_smoke(u, t, smokes):
    if u.smokes_left <= 0:
        return
    kind, form, ahead, w, dur, _ = u.t["smoke"]
    u.smokes_left -= 1
    dy = -ahead if u.side == "E" else ahead
    smokes.append(dict(x=u.x, y=u.y + dy, w=w, kind=kind, t0=t + form, t1=t + form + dur))


def battle(rng, pre_smoke=True, west_smoke=True, start=3000, n_t=4, n_b=3, terrain=None, smoke_mode=None, arty=None):
    global SMOKE_MODE
    TERRAIN.update(terrain or dict(ridges=[], forests=[]))
    if smoke_mode:
        SMOKE_MODE = smoke_mode
    elif not pre_smoke:
        SMOKE_MODE = "rule"
    W = [U("M1A1 HA", x, 0, "half") for x in (-300, -100, 100, 300)] + [U("M2A2", x, -50, "half") for x in (-200, 200)]
    E = [U("T-72B (1989)", -100 * (n_t - 1) + 200 * i, start, "open") for i in range(n_t)] + \
        [U("BMP-2", -100 * (n_b - 1) + 200 * i, start + 100, "open") for i in range(n_b)]
    allu = W + E
    SIDES["W"], SIDES["E"] = (W, E), (E, W)
    crest_hold = {}
    smokes, missiles = [], []
    ILLUM.clear()
    log = dict(pen={}, kill={}, presmoke=False, t=0.0)
    pre_done = False
    arty = arty or {}
    w_call = None
    t = 0.0
    while t < TMAX:
        log["t"] = t
        _T[0] = t
        # 소련 준비 사격: 좌표 사격(방어선 추정 위치), 3개 포대가 -200/0/+200을 나눠 맡음
        prep = arty.get("east_prep")
        if prep:
            rolling = prep.get("rolling")
            lifted = rolling and any(u.alive and u.retreat_t is None and u.y <= prep.get("lift", 400) for u in E)
            if rolling:
                due = t >= prep["times"][0] and not lifted and prep.setdefault("_n", 0) < prep.get("max", 30) and \
                    t >= prep["times"][0] + prep["_n"] * prep["gap"]
            else:
                due = any(abs(t - ts) < DT / 2 for ts in prep["times"])
            if due:
                if prep.get("cont"):
                    # 연속 사격: 이번 15초 동안 떨어질 발을 시간에 고르게 흩고, 조준점도 방어선(−350~+350m)에 고르게
                    for _k in range(3 * prep["per"]):
                        prep.setdefault("_q", []).append((t + rng.uniform(0, prep["gap"]), rng.uniform(-350, 350)))
                else:
                    arty_salvo(rng, W, [(-200, 0), (0, 0), (200, 0)], prep["shell"], prep["per"], COORD_SIG, t, log)
                if rolling:
                    prep["_n"] += 1
            q = prep.get("_q")
            if q:
                now = [x for x in q if x[0] <= t]
                if now:
                    prep["_q"] = [x for x in q if x[0] > t]
                    for _tt, xx in now:
                        arty_salvo(rng, W, [(xx, 0)], prep["shell"], 1, COORD_SIG, t, log)
        # 서방 대응 사격: 소련 차량을 분류하면 호출, 지연 후 관측 사격 3일제
        wf = arty.get("west")
        if wf and w_call is None and any(u.alive and any(o.stage.get(id(u), (0,))[0] >= 2 for o in W if o.alive) for u in E):
            w_call = t + wf["delay"]
            w_n = 0
        if wf and w_call is not None and w_n < wf["salvos"] and t >= w_call + w_n * wf["gap"]:
            tgts = [u for u in E if u.alive and u.retreat_t is None and any(o.stage.get(id(u), (0,))[0] >= 2 for o in W if o.alive)]
            if tgts:
                cx = sum(u.x for u in tgts) / len(tgts); cy = sum(u.y for u in tgts) / len(tgts)
                arty_salvo(rng, E, [(cx, cy)], wf["shell"], wf["guns"], OBS_SIG0 * .6 ** w_n, t, log, dpicm=wf.get("dpicm"))
            w_n += 1
        for u in W + E:
            recover(u)
        # 사전 연막
        adv = not TERRAIN["ridges"] or all(not u.alive or u.y < TERRAIN["ridges"][0] - CREST or u.retreat_t is not None
                                            for u in E) or (crest_hold.get("go") is not None and t >= crest_hold["go"]) \
            or not any(u.alive and u.kind == "tank" and u.retreat_t is None for u in E)
        if pre_smoke and not pre_done and (not TERRAIN["ridges"] or adv):  # 출현 직후, 능선이 있으면 능선을 넘는 순간
            pre_done = True
            for u in E:
                if u.alive and (SMOKE_MODE == "naive" or (SMOKE_MODE == "rule" and smoke_useful(u, E, W))):
                    lay_smoke(u, t, smokes)
                    log["presmoke"] = True
        if not west_smoke:
            for sm in smokes:
                if sm["kind"] == "적외선":
                    sm["t0"] = 1e9
        # 포병 연막 (ARTILLERY §1-F): 소련 = 방어선 앞에 파열형 연막을 일제로 깔고 꺼지기 전에 다시 쏜다
        es = arty.get("east_smoke")
        if es and adv and es.setdefault("_next", t) <= t and not any(
                u.alive and u.retreat_t is None and u.y <= es.get("lift", 400) for u in E):
            n = es["per"]
            for i in range(n):
                ax = -350 + 700 * (i + .5) / n
                sig = math.hypot(COORD_SIG, es.get("gun_sig", 20))
                smokes.append(dict(x=ax + rng.gauss(0, sig), y=es["y"] + rng.gauss(0, sig), w=es["w"], d=es["d"],
                                   kind="일반", th=es.get("th"), t0=t + es["form"], t1=t + es["form"] + es["dur"]))
            es["_next"] = t + es["gap"]
            log["esmoke"] = log.get("esmoke", 0) + n
        # 서방 연막 벽: 소련 차량을 분류하면 호출, 지연 후 방어선 앞(관측 사격 첫 일제 정확도)에 M825
        ws = arty.get("west_smoke")
        if ws and "_t" not in ws and any(u.alive and any(o.stage.get(id(u), (0,))[0] >= 2 for o in W if o.alive) for u in E):
            ws["_t"] = t + ws["delay"]
        if ws and "_t" in ws and t >= ws["_t"] and ws.get("_n", 0) < ws.get("salvos", 1):
            n = ws["per"]
            for i in range(n):
                ax = -350 + 700 * (i + .5) / n
                sig = math.hypot(OBS_SIG0, 20)
                smokes.append(dict(x=ax + rng.gauss(0, sig), y=ws["y"] + rng.gauss(0, sig), w=ws["w"], d=ws["d"],
                                   kind="일반", th=ws.get("th"), t0=t + ws["form"], t1=t + ws["form"] + ws["dur"]))
            ws["_n"] = ws.get("_n", 0) + 1
            ws["_t"] = t + ws.get("regap", ws["dur"] - 20)
        # 조명탄 (ARTILLERY §1-G): 방어선 위에 계속 유지, 꺼지기 몇 초 전에 다음 발
        il = arty.get("illum")
        if il and NIGHT and t >= il.get("_next", il.get("start", 0.0)):
            sig = math.hypot(COORD_SIG, 20)
            for cx in il["xs"]:
                ILLUM.append(dict(x=cx + rng.gauss(0, sig), y=il["y"] + rng.gauss(0, sig), r=il["r"],
                                  t0=t + 3, t1=t + 3 + il["burn"]))
            il["_next"] = t + il["burn"] - 5
            log["illum"] = log.get("illum", 0) + len(il["xs"])
        # 관측
        for side, foes in ((W, E), (E, W)):
            for o in side:
                if not o.alive:
                    continue
                for tg in foes:
                    if not tg.alive:
                        continue
                    shared = any(f.alive and f.stage.get(id(tg), (0,))[0] >= 2 for f in side if f is not o)
                    observe(o, tg, t, smokes, shared)
        # 이동
        for u in E:
            if not u.alive:
                continue
            if u.retreat_t is not None:
                u.moving = True
                u.y += 4 * DT
            elif u.immobile or t < u.halt_until or (u.kind == "ifv" and u.guiding):
                u.moving = False
            elif TERRAIN["ridges"] and not adv and u.y <= TERRAIN["ridges"][0] + (CREST * .5 if u.kind == "tank" else 60):
                u.moving = False  # 전차는 능선 꼭대기(차체 은폐)에서 엄호, BMP는 능선 뒤 대기
                if crest_hold.get("go") is None and u.kind == "tank":
                    crest_hold["go"] = t + 25
            else:
                u.moving = True
                u.y -= 5 * DT * (.5 if in_forest(u) else 1.0)
            u.cover = "half" if on_crest(u) else "open"
        for u in W:
            if u.alive and u.retreat_t is not None:
                u.moving = True
                u.y -= 3 * DT
        for u in allu:
            if u.alive and u.retreat_t is not None and t - u.retreat_t >= 15:
                u.out = True
        # 미사일 도착
        for m in list(missiles):
            if t < m["t_hit"]:
                continue
            missiles.remove(m)
            sh, tg = m["sh"], m["tg"]
            sh.guiding = None
            if not tg.alive:
                continue
            lost = None
            if not sh.alive or sh.retreat_t is not None:
                lost = m["t_hit"] - 1.0
            for sm in smokes:
                k = smoke_on_line([sm], sh, tg, max(sm["t0"], m["t0"]))
                if k and sm["t0"] < m["t_hit"] and not (k == "일반" and sh.t["thermal"] and sh.t["atgm"]["beacon"] == "열"):
                    lost = sm["t0"] if lost is None else min(lost, sm["t0"])
            if terrain_los(sh, tg)[0]:
                lost = m["t_hit"] - 1.0 if lost is None else lost
            a = sh.t["atgm"]
            sig = (a["sig"] + .03 * m["d"] / 1000) / prec(sh) * m.get("shk", 1.0)
            if tg.moving:
                sig *= 1.2
            if lost is not None:
                sig = math.sqrt(sig ** 2 + (1.5 * max(0, m["t_hit"] - max(lost, m["t0"]))) ** 2)
            wpn = a["name"]
            if tg.kind == "tank":
                hit_tank(rng, sh, tg, "HEAT", a["ce"], a["base"], None, sig, "ATGM", log, wpn, glacis_k=.25)
            else:
                hit_ifv(rng, sh, tg, "ATGM", a["ce"], a["base"], sig, log, wpn)
            check_retreat(tg, t, smokes)
        # 사격
        for side, foes in ((W, E), (E, W)):
            for sh in side:
                if not sh.alive or sh.retreat_t is not None:
                    continue
                vis = [tg for tg in foes if tg.alive and sh.stage.get(id(tg), (0,))[0] >= 2]
                if not vis:
                    sh.target = None
                    continue
                if sh.kind == "tank":
                    fire_tank(rng, sh, vis, t, smokes, log)
                else:
                    fire_ifv(rng, sh, vis, t, smokes, missiles, log)
        for u in allu:
            check_retreat(u, t, smokes)
        # 종료
        e_ok = [u for u in E if u.alive and u.retreat_t is None]
        if sum(1 for u in e_ok if u.y <= 300) >= 2:
            return "공격 성공", t, W, E, log
        if len(e_ok) < .3 * len(E):
            return "방어 성공", t, W, E, log
        if not any(u.alive and u.retreat_t is None for u in W):
            return "공격 성공", t, W, E, log
        t += DT
    return "시간 초과", t, W, E, log


_PEN = {}


def est_pen(kind, P, tg):
    """표적 1대에 대한 명중 시 관통 확률 추정(σ 0.5, 캐시). 표적 고르기용(AMMO_SELECTION과 같은 발상)."""
    key = (kind, P, tg.name, tg.cover)
    if key in _PEN:
        return _PEN[key]
    if tg.kind == "tank":
        Z = S.zones(tg.name, .5, "half" if tg.cover == "half" else 0, KEY, P if kind == "KE" else 400)
        tot = sum(z[1] for z in Z)
        pen = 0.0
        for name, p, R, era, cov, ric in Z:
            if kind == "KE":
                pen += p * (1 - ric) * (P > R)
            else:
                ce, k = A.ce_of(tg.name, "포탑" if name == "포탑" else f"차체 전면:{name}")
                k5 = A.K5.get(tg.name, {}).get(k, 0)
                pen += p * ((1 - k5) * (P > ce) + k5 * (P > ce + 460))
        v = pen / tot
    else:
        hke, hce, tke, tce = tg.t["armor"]
        h, tt = (hke, tke) if kind in ("KE", "AC") else (hce, tce)
        w = .7 if tg.cover == "half" else .4
        v = w * (P > tt) + (1 - w) * (P > h)
    _PEN[key] = v
    return v


def pick(sh, vis, scorer):
    """관통 확률이 가장 높은 표적(90% 안이면 가까운 쪽)."""
    sc = {id(tg): scorer(tg) for tg in vis}
    top = max(sc.values())
    if top <= 0:
        return None
    c = [tg for tg in vis if sc[id(tg)] >= .9 * top]
    return min(c, key=lambda tg: dist(sh, tg))


def fire_tank(rng, sh, vis, t, smokes, log):
    if t < sh.ready_t or I.mod_state(sh.mods.get("주포/약실", 0)) == "기능상실":
        return
    P_ke = S.ROUNDS[sh.t["ke"]][0]
    tg = pick(sh, vis, lambda x: est_pen("KE", P_ke, x) * 1.1 if x.kind == "tank" else est_pen("HEAT", sh.t["heat"][1], x))
    if tg is None:
        return
    if sh.aim_t is None or sh.target is not tg:
        sh.target = tg
        settle = D.FCS_GEN[sh.t["fcs"]][2] * (.6 if sh.last_target is tg else 1.0)
        if sh.moving:  # 짧은 정지
            settle = D.FCS_GEN[sh.t["fcs"]][3]
            sh.halt_until = t + settle + .5
        sh.aim_t = t + settle / spd(sh) + (1.5 if STRESS_ON and stage(sh) >= 3 else 0)
        return
    if t < sh.aim_t or sh.moving or held(sh, t):
        return
    sm = smoke_on_line(smokes, sh, tg, t)
    if smoke_blocks(sh, tg, sm, smokes, t) or terrain_los(sh, tg)[0]:
        sh.aim_t = None
        return
    sh.aim_t, sh.last_target = None, tg
    sh.fired_t = t
    sh.ready_t = t + sh.t["reload"]
    if tg.kind == "tank":
        P, base, cal = S.ROUNDS[sh.t["ke"]]
        sig = sigma_gun(sh, tg, sm is not None, sh.t["ke_v"])
        hit_tank(rng, sh, tg, "KE", P, base, cal, sig, I.ROUND_CLASS[sh.t["ke"]], log, sh.t["ke"])
    else:
        n, ce, base, v = sh.t["heat"]
        sig = sigma_gun(sh, tg, sm is not None, v)
        hit_ifv(rng, sh, tg, "HEAT", ce, base, sig, log, n)
    check_retreat(tg, t, smokes)


def fire_ifv(rng, sh, vis, t, smokes, missiles, log):
    a, c = sh.t["atgm"], sh.t["ac"]
    if sh.guiding or held(sh, t):
        return
    if t >= sh.m_reload_until and sh.m_ready == 0 and sh.m_ammo > 0:
        sh.m_ready = 1
    inr = [tg for tg in vis if 500 <= dist(sh, tg) <= (3750 if a["name"] == "TOW 2" else 4000)]
    tg = pick(sh, inr, lambda x: est_pen("ATGM", a["ce"], x) * (1.0 if x.kind == "tank" else .8)) if inr else None
    if sh.m_ready > 0 and sh.m_ammo > 0 and tg is not None and t >= sh.ready_t:
        sm = smoke_on_line(smokes, sh, tg, t)
        if not (smoke_blocks(sh, tg, sm, smokes, t) or terrain_los(sh, tg)[0]):
            d = dist(sh, tg)
            sh.m_ready -= 1
            sh.m_ammo -= 1
            if sh.m_ready == 0:
                sh.m_reload_until = t + a["reload"]
            sh.fired_t = t
            sh.ready_t = t + 1.0
            m = dict(sh=sh, tg=tg, t0=t, t_hit=t + d / a["v"], d=d, shk=shake(sh, t))
            sh.guiding = m
            missiles.append(m)
            return
    ifvs = [tg for tg in vis if tg.kind == "ifv" and dist(sh, tg) <= 2000]
    if ifvs and t >= sh.ac_t:
        P0 = sh.t["ac"]["ke2k"]
        tg = pick(sh, ifvs, lambda x: est_pen("AC", P0, x))
        if tg is None:
            return
        sm = smoke_on_line(smokes, sh, tg, t)
        if smoke_blocks(sh, tg, sm, smokes, t) or terrain_los(sh, tg)[0]:
            return
        d = dist(sh, tg)
        P = c["ke10"] + (c["ke2k"] - c["ke10"]) * min(1, d / 2000)
        sig = d / 1000 * c["sig"] * (1.3 if tg.moving else 1.0) * (2.3 if sh.moving else 1.0) / prec(sh) * shake(sh, t)
        if sm:
            sv = RANGE_ERR * d * 9.81 * d / c["v"] ** 2
            sig = math.sqrt(sig * sig + .5 * sv * sv)
        sh.fired_t = t
        sh.ac_t = t + c["cyc"]
        for _ in range(c["burst"]):
            if tg.alive:
                hit_ifv(rng, sh, tg, "AC", P, c["base"], sig, log, c["name"])
        check_retreat(tg, t, smokes)


def summary(label, runs, **kw):
    rng = random.Random(1989)
    res, lossW, lossE, outW, outE, tt = {}, 0, 0, 0, 0, 0
    pen, kil = {}, {}
    af = kw.pop("arty_f", None)
    for _ in range(runs):
        if af:
            kw["arty"] = af()
        r, t, W, E, log = battle(rng, **kw)
        res[r] = res.get(r, 0) + 1
        lossW += sum(u.dead for u in W)
        lossE += sum(u.dead for u in E)
        outW += sum(u.out or (u.retreat_t is not None and not u.dead) for u in W)
        outE += sum(u.out or (u.retreat_t is not None and not u.dead) for u in E)
        tt += t
        stW = sum(u.stress for u in W if u.alive) / max(1, sum(u.alive for u in W))
        res["_stW"] = res.get("_stW", 0) + stW
        for k, v in log["kill"].items():
            kil[k] = kil.get(k, 0) + v
    n = runs
    stw = res.pop("_stW", 0) / n
    rs = " · ".join(f"{k} {v/n*100:.0f}%" for k, v in sorted(res.items())) + (f" (끝날 때 서방 평균 스트레스 {stw:.0f})" if STRESS_ON else "")
    ks = ", ".join(f"{k} {v/n:.2f}" for k, v in sorted(kil.items(), key=lambda x: -x[1]))
    print(f"| {label} | {rs} | {lossW/n:.2f} / {outW/n:.2f} | {lossE/n:.2f} / {outE/n:.2f} | {tt/n:.0f}초 | {ks} |", flush=True)


RIDGE = dict(ridges=[1000.0], forests=[])
RIDGE_FOREST = dict(ridges=[1000.0], forests=[(-450, -150, 300, 650), (150, 450, 200, 500)])

def arty_main(N):
    global STRESS_ON, SHAKE_ON
    globals()["TMAX"] = 600
    def prep(rolling):
        d = dict(shell="152mm", per=6, times=[40.0, 55.0, 70.0])
        if rolling:
            d = dict(shell="152mm", per=6, times=[40.0], rolling=True, gap=15.0, lift=400, max=30)
        return d
    W_HE = dict(shell="155mm", guns=6, salvos=3, gap=15.0, delay=45.0)
    W_DP = dict(W_HE, dpicm="155mm M483A1 (자탄 88)")
    cases = [("포병 없음", lambda: {}, False),
             ("소련 준비 사격 3일제 (v3)", lambda: dict(east_prep=prep(False)), False),
             ("소련 준비 사격 3일제 + 흔들림", lambda: dict(east_prep=prep(False)), True),
             ("소련 사격 연신(400m에서 멈춤) + 흔들림", lambda: dict(east_prep=prep(True)), True),
             ("소련 연신 · 연속 사격(시간·폭 고르게) + 흔들림", lambda: dict(east_prep=dict(prep(True), cont=True)), True),
             ("소련 연대급(54문) 연신 · 연속 + 흔들림", lambda: dict(east_prep=dict(prep(True), cont=True, per=18)), True),
             ("서방 155mm DPICM 대응 + 흔들림", lambda: dict(west=W_DP), True),
             ("양쪽 (소련 연신 + 서방 DPICM) + 흔들림", lambda: dict(east_prep=prep(True), west=W_DP), True)]
    for lab, nt, nb, n in (("소대 1:1 (T-72B 4 + BMP-2 3)", 4, 3, N), ("중대 3:1 (T-72B 10 + BMP-2 9)", 10, 9, N // 2)):
        print(f"\n**{lab}** — 능선 1,000m, 1,400m 출현, 연막 판단 규칙, 스트레스 켬")
        print("| 조건 | 결과 | 서방 격파 / 이탈 | 소련 격파 / 이탈 | 평균 시간 | 무기별 격파(회당) |")
        print("|---|---|---|---|---|---|")
        for lab2, ar, sh in cases:
            STRESS_ON, SHAKE_ON = True, sh
            rng0 = random.Random(5)
            summary(lab2, n, pre_smoke=True, smoke_mode="rule", start=1400, n_t=nt, n_b=nb, terrain=RIDGE, arty_f=ar)
    STRESS_ON = SHAKE_ON = False


def smoke_illum_main(N):
    """포병 연막탄·조명탄 시험 (ARTILLERY §1-F, §1-G)."""
    global STRESS_ON, SHAKE_ON, NIGHT
    globals()["TMAX"] = 600
    roll = dict(shell="152mm", per=6, times=[40.0], rolling=True, gap=15.0, lift=400, max=30, cont=True)
    TH = (.4, .9) if "noth" not in sys.argv else None   # 인 계열 열상 배율 곡선(§1-F). noth = 이전 규칙(열상 거의 투과)
    E_SM = dict(per=18, y=40.0, w=40.0, d=20.0, form=3.0, dur=75.0, gap=40.0 if TH else 60.0, lift=400, th=TH)  # 152mm 파열형, 대대 18문
    W_825 = dict(per=5, y=600.0, w=150.0, d=50.0, form=15.0, dur=240.0, salvos=2, delay=45.0, th=TH,
                 regap=150.0 if TH else 220.0)                                                    # 155mm M825, 1개 포대분
    W_DP = dict(shell="155mm", guns=6, salvos=3, gap=15.0, delay=45.0, dpicm="155mm M483A1 (자탄 88)")
    ILL = dict(xs=[0.0], y=0.0, r=420.0, burn=50.0, start=40.0)                               # 152mm 조명탄 1발 유지
    cases = [("주간 · 포병 없음", False, lambda: {}),
             ("주간 · 소련 152mm 연막(대대, 방어선 앞)", False, lambda: dict(east_smoke=dict(E_SM))),
             ("주간 · 소련 연막 9문 + 고폭 연신·연속 9문", False,
              lambda: dict(east_smoke=dict(E_SM, per=9), east_prep=dict(roll, per=3))),
             ("주간 · 소련 고폭 연신·연속(대대, 비교)", False, lambda: dict(east_prep=dict(roll))),
             ("주간 · 서방 M825 연막 벽(600m)", False, lambda: dict(west_smoke=dict(W_825))),
             ("주간 · 서방 M825 벽 + DPICM", False, lambda: dict(west_smoke=dict(W_825), west=dict(W_DP))),
             ("야간 · 포병 없음", True, lambda: {}),
             ("야간 · 소련 조명(방어선 위 유지)", True, lambda: dict(illum=dict(ILL))),
             ("야간 · 소련 조명 + 고폭 연신·연속(대대)", True, lambda: dict(illum=dict(ILL), east_prep=dict(roll))),
             ("야간 · 소련 고폭만(조명 없음)", True, lambda: dict(east_prep=dict(roll))),
             ("야간 · 소련 조명 + 서방 M825 벽 대응", True, lambda: dict(illum=dict(ILL), west_smoke=dict(W_825)))]
    if "extra" in sys.argv:
        cases = cases[-1:]
    for lab, nt, nb, n in (("소대 1:1 (T-72B 4 + BMP-2 3)", 4, 3, N), ("중대 3:1 (T-72B 10 + BMP-2 9)", 10, 9, N // 2)):
        print(f"\n**{lab}** — 능선 1,000m, 1,400m 출현, 연막 판단 규칙, 스트레스·흔들림 켬")
        print("| 조건 | 결과 | 서방 격파 / 이탈 | 소련 격파 / 이탈 | 평균 시간 | 무기별 격파(회당) |")
        print("|---|---|---|---|---|---|")
        for lab2, night, ar in cases:
            STRESS_ON = SHAKE_ON = True
            NIGHT = night
            summary(lab2, n, pre_smoke=True, smoke_mode="rule", start=1400, n_t=nt, n_b=nb, terrain=RIDGE, arty_f=ar)
    STRESS_ON = SHAKE_ON = NIGHT = False


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    v1 = "v1" in sys.argv
    if "arty" in sys.argv:
        arty_main(N)
        sys.exit()
    if "smokeillum" in sys.argv:
        smoke_illum_main(N)
        sys.exit()
    if v1:
        print("| 조건 | 결과 | 서방 격파 / 이탈 (6대 중) | 소련 격파 / 이탈 (7대 중) | 평균 시간 | 무기별 격파(회당) |")
        print("|---|---|---|---|---|---|")
        for st in (3000, 2000, 1500):
            summary(f"{st}m에서 출현 · 사전 연막 없음", N, pre_smoke=False, start=st)
            summary(f"{st}m에서 출현 · 소련 사전 연막", N, pre_smoke=True, start=st, smoke_mode="naive")
        sys.exit()
    globals()["TMAX"] = 600
    for lab, nt, nb, n in (("소대 1:1 (T-72B 4 + BMP-2 3)", 4, 3, N), ("중대 3:1 (T-72B 10 + BMP-2 9)", 10, 9, N // 2)):
        print(f"\n**{lab}** — 1,400m 출현(능선 400m 뒤), 능선 1,000m, 제한 600초")
        print("| 지형 · 연막 | 결과 | 서방 격파 / 이탈 | 소련 격파 / 이탈 | 평균 시간 | 무기별 격파(회당) |")
        print("|---|---|---|---|---|---|")
        for tn, ter in (("평지", dict(ridges=[], forests=[])), ("능선", RIDGE), ("능선 + 얕은 숲", RIDGE_FOREST)):
            for mode in ("none", "naive", "rule"):
                if tn == "평지" and mode == "rule":
                    continue
                summary(f"{tn} · 연막 {dict(none='없음', naive='무조건', rule='판단 규칙')[mode]}", n,
                        pre_smoke=mode != "none", smoke_mode=mode, start=1400, n_t=nt, n_b=nb, terrain=ter)
