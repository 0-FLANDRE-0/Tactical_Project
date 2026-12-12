#!/usr/bin/env python3
"""보병 분대 대 분대 교전 시험 — 2026-12-12 (게임 설계 검토용, 시험값).

규칙 출처: archive/library/units/infantry/DESIGN.md §10(부상) §11(명중·발견·은엄폐·응급처치) §12(제압),
          ARMOR_AMMO.md §5(탄약) §7(방어구).
단순화: 2D 평면, 분대 9명(서방) / 8명(소련), 사격조 둘이 번갈아 전진(엄호·약진), 대전차화기·유탄 없음.

실행: python3 scripts/sim_squad_fight.py [회수]
"""
import math
import random
import sys

DT = 0.25
TMAX = 480.0

# ---------- 탄약 (ARMOR_AMMO §5-B): 상대 피해, 거리별 관통 ----------
AMMO = {
    "M855": (1.0, [(10, 13.8), (100, 11.8), (300, 8.3), (500, 5.6), (800, 3.2), (1000, 2.3)]),
    "7N6": (0.94, [(10, 9.2), (100, 7.8), (300, 5.7), (500, 3.9), (800, 2.2), (1000, 1.6)]),
    "7.62": (1.5, [(10, 13), (100, 12), (300, 9), (500, 7), (800, 4), (1000, 3)]),
}


def pen_at(ammo, r):
    tab = AMMO[ammo][1]
    if r <= tab[0][0]:
        return tab[0][1]
    for (r0, p0), (r1, p1) in zip(tab, tab[1:]):
        if r <= r1:
            return p0 + (p1 - p0) * (r - r0) / (r1 - r0)
    return tab[-1][1]


# 무기: (탄, 분당 발수(실사격), 점사, 무기 σ mrad, 교전 시작 거리)
WEAPON = {
    "M16A2": ("M855", 20, 1, 1.2, 500),
    "M249": ("M855", 90, 5, 2.0, 700),
    "AK-74": ("7N6", 20, 1, 1.2, 500),
    "RPK-74": ("7N6", 60, 4, 2.0, 600),
    "PKM": ("7.62", 100, 6, 1.5, 800),
}

# 방어구 (§7): 몸통 덮는 비율, 앞 방탄값, 헬멧 덮는 비율, 헬멧 방탄값, 헬멧 도탄
ARMOR = {
    "PASGT": (.85, 1.5, .70, 1.5, 0.0),
    "6B2": (.45, 2.5, .55, 1.0, .25),
    "6B3TM-01": (.45, 12.0, .55, 1.0, .25),
    "없음": (0.0, 0.0, .55, 1.0, .25),
}

ZONE_MUL = {"머리": 2.5, "몸통": 1.0, "팔": 0.45, "다리": 0.5}
POSTURE_ZONES = {
    "stand": {"머리": .10, "몸통": .40, "팔": .20, "다리": .30},
    "prone": {"머리": .30, "몸통": .30, "팔": .35, "다리": .05},
    "cover": {"머리": .45, "몸통": .20, "팔": .35, "다리": 0.0},
}
SIL_H = {"stand": 1.5, "prone": 0.35}   # 뛰는 자세(숙여 달림) 1.5m, 엎드림 0.35m

# 사격 능력 → 조준 오차 mrad (§11-B)
def aim_err(skill):
    pts = [(0, 4.0), (15, 3.4), (30, 2.7), (45, 2.0), (60, 1.6), (75, 1.3), (90, 1.0), (100, .8)]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if skill <= b:
            return x + (y - x) * (skill - a) / (b - a)
    return .8


def first_aid_time(skill):
    pts = [(15, 50), (45, 30), (75, 20), (100, 12)]
    if skill <= 15:
        return 50
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if skill <= b:
            return x + (y - x) * (skill - a) / (b - a)
    return 12


def spirit_mul(sk):
    pts = [(0, 1.35), (15, 1.25), (30, 1.12), (45, 1.0), (60, .9), (75, .8), (90, .62), (100, .5)]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if sk <= b:
            return x + (y - x) * (sk - a) / (b - a)
    return .5


# 스트레스 감소(차량 §8.7 × 1.5, 분당) — 전투 중은 40 아래로 안 내려가고 5초 무사건 후 절반 속도
def decay_rate(st):
    if st >= 80: return 45 * 1.5
    if st >= 60: return 18 * 1.5
    if st >= 40: return 12 * 1.5
    return 7.5 * 1.5


def range_factor(r):
    if r <= 300: return 1.0
    if r <= 800: return 1.0 - 0.3 * (r - 300) / 500
    return max(.6, .7 - .1 * (r - 800) / 200)


def near_add(d):
    if d <= 1: return 8.0
    if d <= 3: return 6.0
    if d <= 5: return 2.0
    return 0.0


TERRAIN = {
    # 시작 거리, 공격 측 은폐(발견 배율), 방어 측 은폐, 방어 측 엄폐 노출, 공격 측 정지 시 엄폐 노출, 엄폐물 방탄값
    "개활지": dict(start=500, conc_att=1.0, conc_def=1.0, exp_def=1.0, exp_att_halt=1.0, cover_ke=0),
    "숲": dict(start=180, conc_att=.5, conc_def=.5, exp_def=.6, exp_att_halt=.7, cover_ke=40),
    "시가지": dict(start=220, conc_att=.8, conc_def=.5, exp_def=.3, exp_att_halt=.5, cover_ke=40),
}
EYE_IDENT = 2000.0      # 맨눈·쌍안경 기준 '전차 크기' 식별 거리(게임값)


class Soldier:
    def __init__(self, side, weapon, armor, x, y, skill=45, team=0, leader=False):
        self.side, self.weapon, self.armor = side, weapon, armor
        self.x, self.y = x, y
        self.skill = skill
        self.team, self.leader = team, leader
        self.dmg = 0.0
        self.state = "ok"     # ok / light / serious / dead
        self.bleed = False
        self.stress = 0.0
        self.last_ev = -99.0
        self.cool = random.random() * 2
        self.fired_t = -99.0
        self.moving = False
        self.aid_by = None
        self.aiding = None
        self.aid_left = 0.0
        self.quiet_since = -99.0

    @property
    def alive(self):
        return self.state != "dead"

    @property
    def effective(self):
        return self.state in ("ok", "light")

    def stage(self):
        s = self.stress
        return 4 if s >= 80 else 3 if s >= 60 else 2 if s >= 40 else 1 if s >= 20 else 0

    def add_stress(self, v, t):
        self.stress = min(100.0, self.stress + v * spirit_mul(45) * getattr(self, "buff", 1.0))
        self.last_ev = t


def make_squads(rng, att_side, terrain, n_att=1, arm_sov="6B2", skill_w=45, skill_e=45):
    T = TERRAIN[terrain]
    sq = []
    def west(y0, x0, side_tag):
        out = []
        wpns = ["M16A2"] * 3 + ["M249"] + ["M16A2"] * 3 + ["M249"] + ["M16A2"]
        for i, w in enumerate(wpns):
            out.append(Soldier("W", w, "PASGT", x0 + 5 * i, y0, skill_w, team=0 if i < 4 else 1, leader=(i == 8)))
        return out
    def sov(y0, x0):
        out = []
        wpns = ["AK-74", "AK-74", "RPK-74", "AK-74", "PKM", "AK-74", "AK-74", "AK-74"]
        for i, w in enumerate(wpns):
            out.append(Soldier("E", w, arm_sov, x0 + 5.7 * i, y0, skill_e, team=0 if i < 4 else 1, leader=(i == 7)))
        return out
    att, dfn = [], []
    if att_side == "E":
        dfn = west(0.0, 0.0, "W")
        for k in range(n_att):
            att += sov(T["start"], -30.0 + 60 * k)
    else:
        dfn = sov(0.0, 0.0)
        for k in range(n_att):
            att += west(T["start"], -30.0 + 60 * k, "W")
    return att, dfn


def p_rect(w, h, s):
    return math.erf(w / 2 / (s * math.sqrt(2))) * math.erf(h / 2 / (s * math.sqrt(2)))


def run(rng, terrain, att_side="E", n_att=1, arm_sov="6B2", skill_w=45, skill_e=45, force=False, ifv=0, at=False, ifv_pos="back", armor_buff=False, at_prio=False, ifv_smoke=False, pre_smoke=False, smoke_kind="ir"):
    random.seed(rng.random())
    T = TERRAIN[terrain]
    att, dfn = make_squads(rng, att_side, terrain, n_att, arm_sov, skill_w, skill_e)
    every = att + dfn
    att_set = set(map(id, att))
    t = 0.0
    phase_t = 0.0
    moving_team = 0
    log = dict(shots=0, hits=0)
    best_front = min(s.y for s in att)
    progress_t = 0.0
    # IFV: 공격이 소련이면 BMP-2(HP 500), 서방이면 M2A2(HP 650). 정면 실루엣(대략)
    IFV_HP = 500 if att_side == "E" else 650
    IFV_W, IFV_H = (3.15, 2.45) if att_side == "E" else (3.6, 2.97)
    # 연막: 서방 M2A2 = M257 8발(M76 적외선, 2초 형성, 60초 — 자기 열상도 막힘), 소련 BMP-2 = 902V 6발(3D6, 10초 형성, 75초)
    SMOKE = (2.0, 60.0) if att_side == "W" else (10.0, 75.0)
    ifvs = [dict(hp=IFV_HP, x=15.0 + 30 * k, alive=True, fired_t=-99.0, smoke=1 if ifv_smoke else 0, sm0=-1.0, sm1=-1.0)
            for k in range(ifv)]
    log["ifv_lost"] = 0
    # 방어 측 대전차화기 (AT_WEAPONS.md): 소련 방어 = RPG-7(PG-7VL) 1정 + RPG-22 2발, 서방 방어 = 드래곤 II 1기 + AT4 2발
    at_list = []
    if at:
        if att_side == "E":      # 서방 방어
            at_list = [dict(kind="드래곤 II", who=dfn[2], ammo=3, rng=1000, hp=445, guided=True, reload=20.0, vel=100.0, aim=4.0),
                       dict(kind="AT4", who=dfn[1], ammo=1, rng=300, hp=375, guided=False, reload=0.0, vel=285.0, aim=4.0),
                       dict(kind="AT4", who=dfn[5], ammo=1, rng=300, hp=375, guided=False, reload=0.0, vel=285.0, aim=4.0)]
        else:                    # 소련 방어
            at_list = [dict(kind="RPG-7 PG-7VL", who=dfn[1], ammo=5, rng=300, hp=390, guided=False, reload=8.0, vel=200.0, aim=5.0),
                       dict(kind="RPG-22", who=dfn[3], ammo=1, rng=250, hp=355, guided=False, reload=0.0, vel=133.0, aim=4.0),
                       dict(kind="RPG-22", who=dfn[6], ammo=1, rng=250, hp=355, guided=False, reload=0.0, vel=133.0, aim=4.0)]
        for a in at_list:
            a["next"] = 0.0
            a["prog"] = 0.0

    def is_att(s):
        return id(s) in att_set

    def posture(s):
        if is_att(s):
            return "stand" if s.moving else "prone"
        return "prone"

    def exposure(s):
        if is_att(s):
            return 1.0 if s.moving else T["exp_att_halt"]
        return T["exp_def"]

    def conceal(s):
        return T["conc_att"] if is_att(s) else T["conc_def"]

    def ident_range(obs, tg):
        size = math.sqrt(0.45 * SIL_H[posture(tg)] * exposure(tg) / 8.3)
        r = EYE_IDENT * size * conceal(tg)
        if tg.moving:
            r *= 1.5
        if t - tg.fired_t < 5:
            r *= 2.0
        return r

    while t < TMAX:
        t += DT
        # ---- 공격 측 이동: 사격조 교대 약진(10초 이동 / 엄호) ----
        front = min((s.y for s in att if s.alive), default=0)
        if t - phase_t >= 10:
            phase_t = t
            moving_team = 1 - moving_team
        for s in att:
            s.moving = False
            if not s.effective or s.aiding or s.stage() >= (4 if force else 3):
                continue
            if (s.team == moving_team or force) and s.y > 40:
                s.moving = True
                spd = 2.5 * (0.7 if s.stage() == 2 else 1.0)
                s.y = max(40.0, s.y - spd * DT)

        # ---- 장갑 엄호 효과: 아군 IFV 가까이(공격 측) — 스트레스 증가 배율 ----
        for m in att:
            m.buff = 1.0
            if armor_buff:
                dmin = min((math.hypot(V["x"] - m.x, V.get("y", 1e9) - m.y) for V in ifvs if V["alive"]), default=1e9)
                m.buff = 0.6 if dmin <= 50 else 0.75 if dmin <= 100 else 1.0

        # ---- 사격 ----
        for s in every:
            if not s.effective or s.moving or s.aiding or s.stage() >= 4:
                continue
            s.cool -= DT
            if s.cool > 0:
                continue
            ammo, rpm, burst, wsig, rmax = WEAPON[s.weapon]
            foes = dfn if is_att(s) else att
            if not is_att(s) and s.stress < 20:            # 방어 측 사격 통제: 먼저 맞기 전까지 소총 300m·기관총 400m
                rmax = min(rmax, 400 if burst > 1 else 300)
            if any(a["who"] is s and a["ammo"] > 0 and any(V["alive"] and math.hypot(V["x"] - s.x, V.get("y", 1e9) - s.y) <= a["rng"] for V in ifvs) for a in at_list):
                continue                                   # 대전차 사수는 표적이 사거리 안이면 대전차 화기에 집중
            vis, blind = [], []
            for f in foes:
                if not f.alive or f.state == "dead":
                    continue
                d = math.hypot(f.x - s.x, f.y - s.y)
                if d > rmax:
                    continue
                if d <= ident_range(s, f):
                    vis.append((d, f))
                elif t - f.fired_t < 8:          # 총구 화염 쪽으로 응사(식별 없음)
                    blind.append((d, f))
            unseen = False
            if not vis:
                if not blind:
                    continue
                vis, unseen = blind, True
            vis.sort(key=lambda z: z[0] + (40 if not z[1].effective else 0))
            d, tg = vis[0] if rng.random() < .6 else vis[rng.randrange(len(vis))]
            if at_prio and is_att(s) and any(V["alive"] and math.hypot(V["x"] - s.x, V.get("y", 1e9) - s.y) <= 150 for V in ifvs):
                pri = [z for z in vis if any(a["who"] is z[1] and t - a.get("shot_t", -99) < 20 for a in at_list) and z[1].effective]
                if pri:
                    d, tg = pri[0]                       # 드러난 대전차 사수 1순위
            supp = s.stage() == 3
            s.cool = 60.0 / rpm * burst * (2.0 if supp else 1.0) * rng.uniform(.8, 1.2)
            s.fired_t = t
            long_mg = s.weapon in ("PKM", "M249", "RPK-74") and d > 400
            wm = wsig * (1 + (d - 400) / 400) if long_mg else wsig
            ae = aim_err(s.skill) * 0.7 * (2.0 if supp else (1.15 if s.stage() == 2 else 1.0)) * (2.0 if unseen else 1.0)
            h_full = SIL_H[posture(tg)] * exposure(tg) * (0.5 if tg.stage() == 3 else 1.0)
            for b in range(burst):
                sig = d / 1000 * math.hypot(wm + 0.2 * b, ae)
                dx = rng.gauss(0, sig)
                dy = rng.gauss(0, sig)
                log["shots"] += 1
                hit = abs(dx) <= .225 and abs(dy) <= h_full / 2 and tg.state != "dead"
                # 가린 부분에 맞은 탄은 엄폐물이 막는다
                covered_hit = (not hit and abs(dx) <= .225 and abs(dy) <= SIL_H[posture(tg)] / 2
                               and exposure(tg) < 1 and T["cover_ke"] > pen_at(ammo, d))
                rf = range_factor(d)
                for f in foes:
                    if not f.alive or abs(f.y - tg.y) > 10:
                        continue
                    if f is tg and hit:
                        continue
                    lat = abs((f.x) - (tg.x + dx))
                    vert = max(0.0, abs(dy) - SIL_H[posture(f)] / 2)
                    dd = math.hypot(lat, vert)
                    add = near_add(dd) * rf
                    if f is tg and covered_hit:
                        add = max(add, 6 * rf)
                    if add:
                        f.add_stress(add * (2 if t - f.quiet_since < 3 else 1), t)
                    f.add_stress(0.2, t)
                if hit:
                    log["hits"] += 1
                    wound(tg, ammo, d, rng, t, foes, posture(tg))
                    if tg.state == "dead":
                        break

        # ---- IFV 기관포 지원 (공격 측, 30mm/25mm 고폭, 보병 대전차화기 없음 가정) ----
        for k, V in enumerate(ifvs):
            if not V["alive"]:
                continue
            # 보병 뒤 150m에서 따라오며 엄호. 숲·시가지는 시야가 막혀 그 거리까지 다가와야 쏜다(GROUND_OBSERVATION §4-H)
            front_y = min(s.y for s in att if s.alive) if any(s.alive for s in att) else 40.0
            off = {"back": 150.0, "with": 0.0, "front": -50.0}[ifv_pos]
            V["y"] = max(20.0, min(front_y + off, {"개활지": 1e9, "숲": 150.0, "시가지": 200.0}[terrain]))
            # 사전 연막: 대전차 위험 거리(300m) 안으로 들어가는 순간 일제
            if pre_smoke and V["smoke"] and V["y"] <= 300:
                V["smoke"] -= 1
                V["sm0"], V["sm1"] = t, t + SMOKE[0] + SMOKE[1]     # 형성 동안도 진입 중이라 가린 것으로 봄(단순화)
                log.setdefault("smoke_used", 0); log["smoke_used"] += 1
            key = f"ifv{k}"
            log.setdefault(key, rng.uniform(0, 3))
            own_blind = (V["sm0"] <= t <= V["sm1"]) and not (smoke_kind == "normal" and att_side == "W")   # M2A2 열상은 일반 연막 투과
            if t < log[key] or own_blind:
                continue
            vy = V["y"]
            cand = []
            for f in dfn:
                if not f.alive:
                    continue
                d = math.hypot(f.x - 15, f.y - vy)
                size = math.sqrt(0.45 * SIL_H["prone"] * T["exp_def"] / 8.3)
                r_id = 3000 * size * T["conc_def"] * (2.0 if t - f.fired_t < 5 else 1.0)   # 차량 광학·열상
                if d <= r_id or t - f.fired_t < 8:
                    cand.append((d, f, d <= r_id))
            if not cand:
                log[key] = t + 1.0
                continue
            at_men = [c for c in cand if any(a["who"] is c[1] and t - a.get("shot_t", -99) < 15 for a in at_list)]
            d, tg, seen = min(at_men or cand, key=lambda z: z[0])   # 대전차 사수를 먼저 노림
            log[key] = t + 4.0 * rng.uniform(.8, 1.2)      # 3발 점사, 4초마다
            V["fired_t"] = t
            V["tgt"] = tg
            # 기관포 고폭(VEHICLE_WEAPONS_VS_INFANTRY §1): BMP-2 30mm 3UOF8 R50 3~5m·스트레스 기본 1.9·파편 15, M2A2 25mm 2~3m·1.5·12
            R50, ST0, FD = (rng.uniform(3, 5), 1.9, 15) if att_side == "E" else (rng.uniform(2, 3), 1.5, 12)   # R50 사용자 확정(2026-12-12)
            for b in range(3):
                sig = d / 1000 * math.hypot(0.5, 1.0 * (1 if seen else 2))
                bx, by = tg.x + rng.gauss(0, sig), tg.y + rng.gauss(0, sig)
                for f in dfn:
                    if not f.alive:
                        continue
                    r = math.hypot(f.x - bx, f.y - by)
                    if r >= 3 * R50:
                        continue
                    dist_f = 1.0 if r <= R50 else (3 * R50 - r) / (2 * R50)
                    expo = 1.5 if T["exp_def"] >= 1.0 else 1.0          # 엎드림 1.5, 엄폐(숲·시가지) 1.0
                    f.add_stress(ST0 * dist_f * expo * (2 if t - f.quiet_since < 3 else 1), t)
                    p = 2 ** (-(r / R50) ** 2) * T["exp_def"]
                    if rng.random() < p:
                        frag_wound(f, rng, t, dfn, FD)

        # ---- 방어 측 대전차 사격 (AT_WEAPONS §2-A 조준 시간) ----
        for a in at_list:
            w = a["who"]
            if a["ammo"] <= 0 or t < a["next"] or not w.effective or w.aiding or w.stage() >= 4:
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            live = [V for V in ifvs if V["alive"] and not (V["sm0"] <= t <= V["sm1"])]
            if not live:
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            V = min(live, key=lambda V: math.hypot(V["x"] - w.x, V["y"] - w.y))
            d = math.hypot(V["x"] - w.x, V["y"] - w.y)
            if d > a["rng"] or (a["guided"] and d < 65):
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            # 조준 진행: LOS가 있으면 자세와 상관없이 진행. 숙련 배율(45 기준 1.0), 제압(동요)이면 절반 속도
            a["prog"] = min(1.0, a["prog"] + DT / a["aim"] * (0.5 if w.stage() == 3 else 1.0))
            urgent = w.stage() >= 2 or (V.get("tgt") is w and V["fired_t"] > t - 4)   # 급박: 불안 이상이거나 그 IFV가 나를 쏘는 중
            if a["prog"] < 1.0 and not (urgent and a["prog"] >= 0.4):
                continue
            if w.stage() == 3 and rng.random() < 0.5:     # 제압(동요): 쏠 기회 절반
                a["next"] = t + 2.0
                continue
            aim_mul = 1 + 2 * (1 - a["prog"]) ** 2         # 조준 미완: 0% ×3, 50% ×1.5, 완료 ×1
            a["prog"] = 0.0
            a["ammo"] -= 1
            a["next"] = t + max(a["reload"], 1.0)
            a["shot_t"] = t
            w.fired_t = t
            if a["guided"]:
                p = 0.75 * (1 - 0.3 * (w.stage() >= 2)) * (0.5 if w.stage() == 3 else 1.0) / (1 + 0.25 * (aim_mul - 1))   # 드래곤: 유도라 조준 미완 영향 작음
            else:
                frac = d / a["rng"]
                sig = 1.35 * frac * 1.0 * (1 + frac * frac) / 2 * (2.0 if w.stage() == 3 else 1.15 if w.stage() == 2 else 1.0) * aim_mul
                lead = 3.0 * d / a["vel"] * 0.25                     # IFV는 엄호 중 천천히 움직임(초속 3m)
                p = p_rect(IFV_W, IFV_H, math.hypot(sig, lead)) * (math.erf(IFV_H / 2 / (sig * math.sqrt(2))) / max(1e-9, math.erf(IFV_H / 2 / (math.hypot(sig, lead) * math.sqrt(2)))))
                p = min(1.0, p)
            log.setdefault("at_shots", 0); log["at_shots"] += 1
            if V["smoke"] and rng.random() < 0.6:          # 발사 목격(SMOKE_OBSCURANTS §4-A 기본 60%) → 연막 일제
                V["smoke"] -= 1
                V["sm0"], V["sm1"] = t + SMOKE[0], t + SMOKE[0] + SMOKE[1]
                log.setdefault("smoke_used", 0); log["smoke_used"] += 1
            if rng.random() < p:
                log.setdefault("at_hits", 0); log["at_hits"] += 1
                V["hp"] -= a["hp"] * 1.30
                if V["hp"] <= 0:
                    V["alive"] = False
                    log["ifv_lost"] += 1
                    for m in att:
                        if m.alive:
                            m.add_stress(10, t)

        # ---- 출혈·응급처치 ----
        for side in (att, dfn):
            for s in side:
                if s.state == "serious" and s.bleed:
                    s.dmg += 0.3 * DT
                    if s.dmg >= 100:
                        s.state = "dead"
                        for m in side:
                            if m.alive and m is not s:
                                m.add_stress(20, t)
                if s.state == "serious" and s.bleed and s.aid_by is None:
                    helpers = [m for m in side if m.effective and m.aiding is None and m.stage() <= 2]
                    if helpers:
                        h = min(helpers, key=lambda m: math.hypot(m.x - s.x, m.y - s.y))
                        h.aiding, s.aid_by = s, h
                        h.aid_left = first_aid_time(h.skill)
            for h in side:
                if h.aiding is not None:
                    pat = h.aiding
                    if not h.effective or pat.state == "dead":
                        pat.aid_by = None
                        h.aiding = None
                        continue
                    under_fire = t - h.last_ev < 3
                    h.aid_left -= DT / (1.5 if under_fire else 1.0)
                    if h.aid_left <= 0:
                        pat.bleed = False
                        pat.aid_by = None
                        h.aiding = None

        # ---- 스트레스 감소 ----
        for s in every:
            if not s.alive:
                continue
            if t - s.last_ev >= 5 and s.stress > 40:
                s.stress = max(40.0, s.stress - decay_rate(s.stress) / 60 * DT * 0.5)
            if t - s.last_ev > 30:
                s.quiet_since = t

        # ---- 종료 판정 ----
        att_eff = [s for s in att if s.effective and s.stage() < 4]
        dfn_fit = [s for s in dfn if s.effective]
        att_fit = [s for s in att if s.effective]
        if att_fit:
            fr = min(s.y for s in att_fit)
            if fr < best_front - 1:
                best_front, progress_t = fr, t
        if not dfn_fit or (att_eff and min(s.y for s in att_eff) <= 40 and len(att_eff) >= 3):
            return "공격 성공", t, att, dfn, log
        if len(att_fit) <= max(2, len(att) // 3):
            return "공격 실패", t, att, dfn, log
        if t - progress_t > 120:                 # 2분 동안 한 걸음도 못 나감 = 공격 돈좌
            return "공격 돈좌", t, att, dfn, log
    return "시간 초과", t, att, dfn, log


def wound(tg, ammo, d, rng, t, side_of_tg, post):
    rel = AMMO[ammo][0]
    zt = POSTURE_ZONES["cover" if post == "prone" and False else post]
    z = rng.choices(list(zt), weights=list(zt.values()))[0]
    cov, R, hc, hR, ric = ARMOR[tg.armor]
    P = pen_at(ammo, d)
    dmg = 40 * rel * ZONE_MUL[z]
    torso_pen = False
    if z == "몸통":
        if rng.random() < cov and R > 0:
            if P > R:
                dmg *= min(1, .6 + .4 * (P / R - 1) / .5)
                torso_pen = True
            else:
                dmg *= .15
        else:
            torso_pen = True
    if z == "머리" and rng.random() < hc:
        if rng.random() < ric:
            dmg *= .15
        elif P > hR:
            dmg *= min(1, .6 + .4 * (P / hR - 1) / .5)
        else:
            dmg *= .15
    tg.dmg += dmg
    tg.add_stress(15, t)
    prev = tg.state
    if tg.dmg >= 100:
        tg.state = "dead"
    elif tg.dmg >= 60 or torso_pen:
        tg.state = "serious"
        tg.bleed = True
    elif dmg >= 6:
        tg.state = "light" if tg.state == "ok" else tg.state
    if tg.state != prev:
        add = {"light": 8, "serious": 15, "dead": 20}.get(tg.state, 0)
        if tg.state == "serious":
            tg.add_stress(20, t)
        for m in side_of_tg:
            if m is not tg and m.alive:
                m.add_stress(add + (10 if tg.leader and tg.state in ("serious", "dead") else 0), t)


def frag_wound(tg, rng, t, side, base=25):
    zt = POSTURE_ZONES["prone"]
    z = rng.choices(list(zt), weights=list(zt.values()))[0]
    cov, R, hc, hR, ric = ARMOR[tg.armor]
    dmg = base * ZONE_MUL[z]
    blocked = (z == "몸통" and rng.random() < cov and rng.random() < (.95 if R >= 10 else .6)) or \
              (z == "머리" and rng.random() < hc and rng.random() < (.6 if hR >= 1.5 else .35))
    if blocked:
        dmg *= .15
    tg.dmg += dmg
    tg.add_stress(15, t)
    prev = tg.state
    if tg.dmg >= 100:
        tg.state = "dead"
    elif tg.dmg >= 60 or (z == "몸통" and not blocked):
        tg.state = "serious"; tg.bleed = True
    elif dmg >= 6 and tg.state == "ok":
        tg.state = "light"
    if tg.state != prev:
        add = {"light": 8, "serious": 15, "dead": 20}.get(tg.state, 0)
        for m in side:
            if m is not tg and m.alive:
                m.add_stress(add, t)


def summary(label, N, **kw):
    rng = random.Random(11)
    res = {}
    cas_a = cas_d = tt = 0.0
    dead_a = dead_d = 0.0
    hits = shots = 0
    lost = 0
    for _ in range(N):
        r, t, att, dfn, log = run(rng, **kw)
        lost += log.get("ifv_lost", 0)
        res[r] = res.get(r, 0) + 1
        cas_a += sum(not s.effective for s in att)
        cas_d += sum(not s.effective for s in dfn)
        dead_a += sum(s.state == "dead" for s in att)
        dead_d += sum(s.state == "dead" for s in dfn)
        tt += t
        hits += log["hits"]; shots += log["shots"]
    succ = res.get("공격 성공", 0) / N * 100
    ifv_txt = f" | {lost/N:.2f}" if kw.get("ifv") else " | —"
    print(f"| {label} | {succ:.0f}% | {cas_a/N:.1f} ({dead_a/N:.1f}) | {cas_d/N:.1f} ({dead_d/N:.1f}) | {tt/N:.0f}s | {hits/max(1,shots)*100:.1f}%{ifv_txt} |")


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 100
    if "at" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 |")
        print("|---|---:|---:|---:|---:|---:|---:|")
        if "coop" in sys.argv:
            for terr in ("개활지", "숲", "시가지"):
                for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                    base = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True)
                    summary(f"{terr} · {lab} 같이 1:1 — 기본", N, **base)
                    summary(f"{terr} · {lab} 같이 1:1 — 대전차 사수 1순위", N, **base, at_prio=True)
                    summary(f"{terr} · {lab} 같이 1:1 — 1순위 + IFV 연막", N, **base, at_prio=True, ifv_smoke=True)
                    summary(f"{terr} · {lab} 같이 2:1 2대 — 1순위 + IFV 연막", N, **dict(base, n_att=2, ifv=2), at_prio=True, ifv_smoke=True)
            sys.exit()
        if "presmoke" in sys.argv:
            for terr in ("숲", "시가지"):
                for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                    base = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True, at_prio=True, ifv_smoke=True)
                    summary(f"{terr} · {lab} 1:1 — 사전 연막", N, **base, pre_smoke=True)
                    if side == "W":
                        summary(f"{terr} · {lab} 1:1 — 사전 연막(일반, 열상 투과)", N, **base, pre_smoke=True, smoke_kind="normal")
                    summary(f"{terr} · {lab} 2:1 2대 — 사전 연막", N, **dict(base, n_att=2, ifv=2), pre_smoke=True)
                    if side == "W":
                        summary(f"{terr} · {lab} 2:1 2대 — 사전 연막(일반, 열상 투과)", N, **dict(base, n_att=2, ifv=2), pre_smoke=True, smoke_kind="normal")
            sys.exit()
        if "pos" in sys.argv:
            for terr in ("개활지", "숲", "시가지"):
                for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                    for pos, pl in (("back", "뒤 150m"), ("with", "같이"), ("front", "앞 50m")):
                        summary(f"{terr} · {lab} 1대 {pl}, 1:1, 엄호 효과", N, terrain=terr, att_side=side, ifv=1, at=True, ifv_pos=pos, armor_buff=True)
                    summary(f"{terr} · {lab} 1대 같이, 1:1, 엄호 효과 없음", N, terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with")
                    summary(f"{terr} · {lab} 2대 같이, 2:1, 엄호 효과", N, terrain=terr, att_side=side, n_att=2, ifv=2, at=True, ifv_pos="with", armor_buff=True)
            sys.exit()
        for terr in ("개활지", "숲", "시가지"):
            for side, lab, v in (("E", "소련 + BMP-2", "BMP-2"), ("W", "서방 + M2A2", "M2A2")):
                summary(f"{terr} · {lab} 1대, 1:1, 대전차화기 없음", N, terrain=terr, att_side=side, ifv=1)
                summary(f"{terr} · {lab} 1대, 1:1, **대전차화기 있음**", N, terrain=terr, att_side=side, ifv=1, at=True)
                summary(f"{terr} · {lab} 2대, 2:1, **대전차화기 있음**", N, terrain=terr, att_side=side, n_att=2, ifv=2, at=True)
        sys.exit()
    print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 명중률 | IFV 손실 |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for terr in ("개활지", "숲", "시가지"):
        for att_side, lab in (("E", "소련 분대 → 서방 분대"), ("W", "서방 분대 → 소련 분대")):
            summary(f"{terr} · {lab} 1:1", N, terrain=terr, att_side=att_side, n_att=1)
            summary(f"{terr} · {lab} 2:1", N, terrain=terr, att_side=att_side, n_att=2)
    summary("개활지 · 소련 2:1, 소련 6B3TM-01", N, terrain="개활지", att_side="E", n_att=2, arm_sov="6B3TM-01")
    summary("시가지 · 서방 2:1 → 6B3TM-01", N, terrain="시가지", att_side="W", n_att=2, arm_sov="6B3TM-01")
    print("|  **강행·IFV 지원** | | | | | |")
    for terr in ("개활지", "숲", "시가지"):
        summary(f"{terr} · 소련 1:1 강행(제압 무시, 공황 전까지 전진)", N, terrain=terr, att_side="E", force=True)
        summary(f"{terr} · 소련 1:1 + BMP-2 1대 지원", N, terrain=terr, att_side="E", ifv=1)
        summary(f"{terr} · 서방 1:1 + M2 1대 지원", N, terrain=terr, att_side="W", ifv=1)
        summary(f"{terr} · 소련 2:1 + BMP-2 2대 지원", N, terrain=terr, att_side="E", n_att=2, ifv=2)
