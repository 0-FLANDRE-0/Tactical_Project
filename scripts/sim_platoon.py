#!/usr/bin/env python3
"""소대 대 소대 교전 시험 v1 (게임 설계 검토용, 게임 코드 아님) — 2026-12-11.

시나리오: 소련 공격(T-72B(1989) 4 + BMP-2 3)이 숲 가장자리(3,000/2,000/1,500m)에서 나와 개활지를 건너 서방 방어선(M1A1 HA 4 + M2A2 2, 차체 은폐)을 친다. 주간·맑음.
재사용: 전차 구역·관통(sim_frontal_bands), 내부 피해(sim_internal_damage), HEAT 배율·CE·K5(sim_ammo_ev), 사통(sim_duel).

주요 규칙(정본 연결):
- 관측: GROUND_OBSERVATION §4-A·4-C·4-E·4-G (채널 식별 거리 × 크기 × √노출, 단계 시간 식, 이동·사격 보정). 같은 편이 분류한 표적은 다른 차량도 즉시 '탐지'(무전 보고).
- 사격: 분류 이상이면 사격. 전차 σ = GUN_LAYING_FCS. 공격 측 전차는 짧은 정지 사격, BMP-2는 콩쿠르스 유도 중 정지.
- 표적·탄종: 관통 확률이 가장 높은 표적(90% 안이면 가까운 쪽). 전차 → 전차 APFSDS, 전차 → IFV HEAT. ATGM은 전차 가중 1.0 · IFV 0.8. 기관포는 IFV만.
- 연막: SMOKE_OBSCURANTS — 소련 사전 연막(출현과 동시에 250m 앞, 10초 형성, 75초), 서방 이탈 시 자기 연막(적외선, 2초).
  일반 연막 너머는 열상이 있으면 보이되 레이저 거리측정 불가(목측 오차). SACLOS 유도는 §2-B 표.
- 교전 이탈: 승무원 중상 2명 이상 또는 주포 기능상실 → 후진·연막 → 15초 뒤 전장 이탈(A안).
- IFV 내부: INTERNAL_DAMAGE_LAYOUT §4-H 정면 칸을 단순화(차체 정면 → 엔진(기동 불능)·조종수, 포탑 정면 → 포탑 승무원·즉용탄).
단순화(v1): 정면 교전만(측면 각도 무시), 스트레스·공황 생략(전문 등급 고정), 지형 기복 없음, 보병 없음, 포병 없음.
승패: 공격 측 2대 이상이 방어선 300m 안 도달 → 공격 성공. 공격 측 전투 가능 30% 미만 → 방어 성공. 420초 제한.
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
    "M1A1 HA": dict(kind="tank", side="W", hp=1400, fcs=5, ident=3000, size=1.0, thermal=True, fam="에이브럼스",
                    ke="M829A1", heat=("M830", 480, 435, 1140), reload=6.0, ke_v=1575,
                    smoke=("적외선", 2.0, 30, 58, 60, 2)),
    "M2A2": dict(kind="ifv", side="W", hp=650, fcs=4, ident=3000, size=.95, thermal=True, armor=(80, 85, 80, 85), liner=True,
                 atgm=dict(name="TOW 2", ce=880, base=588, v=195, sig=.35, ammo=7, ready=2, reload=40.0, beacon="열"),
                 ac=dict(name="M791", ke10=80, ke2k=55, base=87, v=1345, burst=3, cyc=2.5, sig=.45),
                 smoke=("적외선", 2.0, 30, 40, 60, 1)),
    "T-72B (1989)": dict(kind="tank", side="E", hp=1200, fcs=3, ident=3000, size=1.0, thermal=False, fam="소련 자동장전",
                         ke="3BM42", heat=("3BK29", 650, 435, 915), reload=7.1, ke_v=1700,
                         smoke=("일반", 10.0, 250, 108, 75, 2)),
    "BMP-2": dict(kind="ifv", side="E", hp=500, fcs=2, ident=2500, size=.95, thermal=False, armor=(45, 45, 30, 30), liner=False,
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

    @property
    def alive(self):
        return not self.dead and not self.out

    def serious(self):
        return sum(I.inj_state(v) == "중상" for v in self.inj.values())


def smoke_on_line(smokes, a, b, t):
    """a-b 선분을 가로지르는 형성된 연막 중 가장 강한 종류."""
    best = None
    for sm in smokes:
        if not (sm["t0"] <= t <= sm["t1"]):
            continue
        y = sm["y"]
        if (a.y - y) * (b.y - y) > 0:
            continue
        if a.y == b.y:
            continue
        f = (y - a.y) / (b.y - a.y)
        x = a.x + f * (b.x - a.x)
        if abs(x - sm["x"]) <= sm["w"] / 2:
            if sm["kind"] == "적외선":
                return "적외선"
            best = "일반"
    return best


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def ident_range(o, tg, sm):
    """관측자 o가 표적 tg를 볼 때의 식별 거리(None = 못 봄), 레이저 거리측정 가능 여부."""
    if sm == "적외선" or (sm == "일반" and not o.t["thermal"]):
        return None, False
    base = 2000 if sm == "일반" else o.t["ident"]
    expo = math.sqrt(.5) if tg.cover == "half" else 1.0
    return base * tg.t["size"] * expo, sm is None


def observe(o, tg, t, smokes, shared):
    sm = smoke_on_line(smokes, o, tg, t)
    Ir, _ = ident_range(o, tg, sm)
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
    D_ = [min(Ir / .3 * det_mult, 10000), min(Ir / .6, 10000), Ir][st]
    if d > D_:
        o.stage[id(tg)] = (st, prog)
        return
    qual = (.5 if o.moving else 1.0) * (2.0 if (st == 0 and tg.moving) else 1.0)
    need = [4, 3, 4][st] * (.5 + 1.5 * (d / D_) ** 2) / (OBS_SPD * qual)
    prog += DT
    if prog >= need:
        st, prog = st + 1, 0.0
    o.stage[id(tg)] = (st, prog)


def sigma_gun(sh, tg, sm_lrf_lost, v):
    fbase, lead, _, _ = D.FCS_GEN[sh.t["fcs"]]
    d = dist(sh, tg)
    s = d / 1000 * fbase
    if tg.moving:
        s *= lead
    s *= D.MOD_SIGMA[I.mod_state(sh.mods.get("주포/약실", 0))] * D.FCS_S[I.mod_state(sh.mods.get("사격통제", 0))]
    gun_inj = D.INJ_EFF_A[I.inj_state(sh.inj.get("포수", 0))]
    s /= gun_inj
    if sm_lrf_lost:
        sv = RANGE_ERR * d * 9.81 * d / v ** 2
        s = math.sqrt(s * s + .5 * sv * sv)
    return s


def hit_tank(rng, sh, tg, rnd_kind, P, base, cal, sig, cls, log, wpn, glacis_k=1.0):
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
        tg.hp -= base * max(.65, S.interp(rc, *S.CURVES[cal]))
    else:
        ce, key = A.ce_of(tg.name, zname)
        if key == "경사판" and rng.random() < A.GLACIS_HEAT.get(tg.name, 0) * glacis_k:
            return
        if rng.random() < A.K5.get(tg.name, {}).get(key, 0):
            ce += 460
        if P <= ce:
            return
        r = (P - ce) / P
        tg.hp -= base * A.heat_mult(r)
    log["pen"][wpn] = log["pen"].get(wpn, 0) + 1
    face = "포탑 전면" if name == "포탑" else "차체 전면"
    ov = I.band_ammo(tg.t["fam"], name) if face == "차체 전면" else None
    _, _, _, am = I.internal_roll(rng, tg.t["fam"], face, cls, r, ov, tg.inj, None, tg.mods)
    if am == "치명" or tg.hp <= 0:
        kill(tg, log, wpn)


IFV_CLS = {"KE": (.8, .5), "HEAT": (.5, .8), "ATGM": (.6, .9), "AC": (.2, .15)}


def hit_ifv(rng, sh, tg, rnd_kind, P, base, sig, log, wpn):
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
    mult = {"KE": .98, "HEAT": 1.3, "ATGM": 1.3, "AC": 1.0}[rnd_kind]
    tg.hp -= base * mult
    frag, ign = IFV_CLS[rnd_kind]
    ln = .5 if tg.t.get("liner") else 1.0
    if turret:
        for m in ("전차장", "포수"):
            if rng.random() < .38 * frag * ln:
                tg.inj[m] = tg.inj.get(m, 0) + rng.uniform(10, 75) * (.7 + .4 * frag)
        if rng.random() < .20 * ign and rng.random() < .35:
            return kill(tg, log, wpn)
        if rng.random() < .20 * frag:
            tg.mods["주포/약실"] = tg.mods.get("주포/약실", 0) + rng.uniform(15, 60)
    else:
        if rng.random() < .40 * frag:
            tg.immobile = tg.immobile or rng.random() < .5
        if rng.random() < .21 * frag * ln:
            tg.inj["조종수"] = tg.inj.get("조종수", 0) + rng.uniform(10, 75) * (.7 + .4 * frag)
    if tg.hp <= 0:
        kill(tg, log, wpn)


def kill(tg, log, wpn):
    if not tg.dead:
        tg.dead = True
        log["kill"][wpn] = log["kill"].get(wpn, 0) + 1


def check_retreat(u, t, smokes):
    if u.alive and u.retreat_t is None and (u.serious() >= 2 or I.mod_state(u.mods.get("주포/약실", 0)) == "기능상실"):
        u.retreat_t = t
        u.target = None
        lay_smoke(u, t, smokes)


def lay_smoke(u, t, smokes):
    if u.smokes_left <= 0:
        return
    kind, form, ahead, w, dur, _ = u.t["smoke"]
    u.smokes_left -= 1
    dy = -ahead if u.side == "E" else ahead
    smokes.append(dict(x=u.x, y=u.y + dy, w=w, kind=kind, t0=t + form, t1=t + form + dur))


def battle(rng, pre_smoke=True, west_smoke=True, start=3000, n_t=4, n_b=3):
    W = [U("M1A1 HA", x, 0, "half") for x in (-300, -100, 100, 300)] + [U("M2A2", x, -50, "half") for x in (-200, 200)]
    E = [U("T-72B (1989)", -100 * (n_t - 1) + 200 * i, start, "open") for i in range(n_t)] + \
        [U("BMP-2", -100 * (n_b - 1) + 200 * i, start + 100, "open") for i in range(n_b)]
    allu = W + E
    smokes, missiles = [], []
    log = dict(pen={}, kill={}, presmoke=False)
    pre_done = False
    t = 0.0
    while t < 420:
        # 사전 연막
        if pre_smoke and not pre_done:  # 숲 가장자리에서 나오며 곧바로 차장
            pre_done = log["presmoke"] = True
            for u in E:
                if u.alive:
                    lay_smoke(u, t, smokes)
        if not west_smoke:
            for sm in smokes:
                if sm["kind"] == "적외선":
                    sm["t0"] = 1e9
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
            else:
                u.moving = True
                u.y -= 5 * DT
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
            a = sh.t["atgm"]
            sig = a["sig"] + .03 * m["d"] / 1000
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
        sh.aim_t = t + settle
        return
    if t < sh.aim_t or sh.moving:
        return
    sm = smoke_on_line(smokes, sh, tg, t)
    if sm == "적외선" or (sm == "일반" and not sh.t["thermal"]):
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
    if sh.guiding:
        return
    if t >= sh.m_reload_until and sh.m_ready == 0 and sh.m_ammo > 0:
        sh.m_ready = 1
    inr = [tg for tg in vis if 500 <= dist(sh, tg) <= (3750 if a["name"] == "TOW 2" else 4000)]
    tg = pick(sh, inr, lambda x: est_pen("ATGM", a["ce"], x) * (1.0 if x.kind == "tank" else .8)) if inr else None
    if sh.m_ready > 0 and sh.m_ammo > 0 and tg is not None and t >= sh.ready_t:
        sm = smoke_on_line(smokes, sh, tg, t)
        if not (sm == "적외선" or (sm == "일반" and not sh.t["thermal"])):
            d = dist(sh, tg)
            sh.m_ready -= 1
            sh.m_ammo -= 1
            if sh.m_ready == 0:
                sh.m_reload_until = t + a["reload"]
            sh.fired_t = t
            sh.ready_t = t + 1.0
            m = dict(sh=sh, tg=tg, t0=t, t_hit=t + d / a["v"], d=d)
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
        if sm == "적외선" or (sm == "일반" and not sh.t["thermal"]):
            return
        d = dist(sh, tg)
        P = c["ke10"] + (c["ke2k"] - c["ke10"]) * min(1, d / 2000)
        sig = d / 1000 * c["sig"] * (1.3 if tg.moving else 1.0) * (2.3 if sh.moving else 1.0)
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
    for _ in range(runs):
        r, t, W, E, log = battle(rng, **kw)
        res[r] = res.get(r, 0) + 1
        lossW += sum(u.dead for u in W)
        lossE += sum(u.dead for u in E)
        outW += sum(u.out or (u.retreat_t is not None and not u.dead) for u in W)
        outE += sum(u.out or (u.retreat_t is not None and not u.dead) for u in E)
        tt += t
        for k, v in log["kill"].items():
            kil[k] = kil.get(k, 0) + v
    n = runs
    rs = " · ".join(f"{k} {v/n*100:.0f}%" for k, v in sorted(res.items()))
    ks = ", ".join(f"{k} {v/n:.2f}" for k, v in sorted(kil.items(), key=lambda x: -x[1]))
    print(f"| {label} | {rs} | {lossW/n:.2f} / {outW/n:.2f} | {lossE/n:.2f} / {outE/n:.2f} | {tt/n:.0f}초 | {ks} |", flush=True)


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    print("| 조건 | 결과 | 서방 격파 / 이탈 (6대 중) | 소련 격파 / 이탈 (7대 중) | 평균 시간 | 무기별 격파(회당) |")
    print("|---|---|---|---|---|---|")
    for st in (3000, 2000, 1500):
        summary(f"{st}m에서 출현 · 사전 연막 없음", N, pre_smoke=False, start=st)
        summary(f"{st}m에서 출현 · 소련 사전 연막", N, pre_smoke=True, start=st)
    summary("1500m · 사전 연막 · 서방 자기 연막 없음", N, pre_smoke=True, west_smoke=False, start=1500)
    print()
    print("| 3:1 중대 공격 (T-72B 10 + BMP-2 9) | 결과 | 서방 격파 / 이탈 (6대 중) | 소련 격파 / 이탈 (19대 중) | 평균 시간 | 무기별 격파(회당) |")
    print("|---|---|---|---|---|---|")
    for st in (2000, 1500):
        summary(f"{st}m에서 출현 · 사전 연막 없음", N // 2, pre_smoke=False, start=st, n_t=10, n_b=9)
        summary(f"{st}m에서 출현 · 소련 사전 연막", N // 2, pre_smoke=True, start=st, n_t=10, n_b=9)
