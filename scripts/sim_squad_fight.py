#!/usr/bin/env python3
"""보병 분대 대 분대 교전 시험 — 2026-12-12 (게임 설계 검토용, 시험값).

규칙 출처: archive/library/units/infantry/DESIGN.md §10(부상) §11(명중·발견·은엄폐·응급처치) §12(제압),
          ARMOR_AMMO.md §5(탄약) §7(방어구).
단순화: 2D 평면, 분대 9명(서방) / 8명(소련), 사격조 둘이 번갈아 전진(엄호·약진), 대전차화기·유탄 없음.

실행: python3 scripts/sim_squad_fight.py [회수]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_internal_damage import internal_roll, inj_state  # noqa: E402 — 전차 관통 후 내부 피해

DT = 0.25
TMAX = 480.0

from infantry_params import *  # noqa: F401,F403 — 공용 수치 (문서 출처는 그 파일에)

SPIRIT_FROM_SKILL = "grade" in sys.argv     # 등급 시험에서만 정신력 = 숙련(기존 시험 결과 유지)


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
        self.spirit = skill if SPIRIT_FROM_SKILL else 45    # 정신력(시험: 숙련과 같은 값)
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
        self.stress = min(100.0, self.stress + v * spirit_mul(self.spirit) * getattr(self, "buff", 1.0))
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


def run(rng, terrain, att_side="E", n_att=1, arm_sov="6B2", skill_w=45, skill_e=45, force=False, ifv=0, at=False, ifv_pos="back", armor_buff=False, at_prio=False, ifv_smoke=False, pre_smoke=False, smoke_kind="ir", frag="old", recon=False, tfix=False, spall=False, at_real=False, crew=45, tank=0, elev=False, flank=False, hide=1.0, sensor=False, internal=False):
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
    IFV_HP_V = IFV_HP[att_side]
    IFV_W, IFV_H = IFV_FRONT[att_side]
    # 연막: 서방 M2A2 = M257 8발(M76 적외선, 2초 형성, 60초 — 자기 열상도 막힘), 소련 BMP-2 = 902V 6발(3D6, 10초 형성, 75초)
    SMOKE = (2.0, 60.0) if att_side == "W" else (10.0, 75.0)
    ifvs = [dict(hp=IFV_HP_V, x=15.0 + 30 * k, alive=True, fired_t=-99.0, smoke=1 if ifv_smoke else 0, sm0=-1.0, sm1=-1.0)
            for k in range(ifv)]
    log["ifv_lost"] = 0
    log["tank_lost"] = 0
    log["tank_nonpen"] = 0
    TK = TANK[att_side]
    tanks = [dict(kind="tank", hp=TK["hp"], x=0.0 + 30 * k, alive=True, fired_t=-99.0, smoke=1 if ifv_smoke else 0, sm0=-1.0, sm1=-1.0,
                  w=TK["w"], h=TK["h"], he=TK["he"], gun_t=rng.uniform(0, 3), coax_t=rng.uniform(0, 2)) for k in range(tank)]
    GUN_MUL, OBS_MUL = crew_aim_mul(crew), crew_obs_mul(crew)
    if sensor and VEH_SENSOR[att_side] == "광학":            # 열상 없는 차량: 위장 속 보병을 덜 찾음
        OBS_MUL *= OPTIC_CAMO_MUL[terrain]
    for V in tanks:
        V.update(pts={}, mpts={}, immob=False, gun_mul=1.0, fire_mul=1.0, obs_mul=1.0)

    def tank_geom(V, w, elev_m):
        """사수 w에서 본 전차: 방위 phi, 내리꽂는 각도 alpha, 투영 폭."""
        dx, dy = w.x - V["x"], V["y"] - w.y        # 전차는 -y 방향으로 진행
        phi = math.degrees(math.atan2(abs(dx), dy)) if (dx or dy) else 0.0
        d = math.hypot(dx, dy)
        alpha = math.degrees(math.atan2(elev_m, d)) if elev_m > 0 else 0.0
        pr = math.radians(min(phi, 180 - phi) if phi <= 180 else 0)
        width = TK["w"] * abs(math.cos(pr)) + TK["L"] * abs(math.sin(pr))
        return phi, alpha, width

    def tank_zone(phi, alpha, width, a, rng_):
        """한 발의 피격면 → (구역 이름, 유효 관통, 방호 CE)."""
        if rng_.random() < top_hit_prob(TK["L"], TK["w"], width * TK["h"], alpha):
            return "상부", a["pen"] * heat_angle_mul(max(0.0, 90 - alpha - 30)), TK["top"]   # 윗면 입사각 대략 90-α, 경사 30° 보정(시험)
        rear, hf, hs, tf, ts = zone_probs(TK["zt"], phi)
        z = rng_.choices(("hf", "hs", "tf", "ts"), weights=(hf, hs, tf, ts))[0]
        ph = 180 - phi if rear else phi
        if z in ("hf", "tf"):                       # 전면(또는 후면) 판, 입사각 = 방위
            th = ph
            if rear:
                ce = TK["rear"][0] if z == "hf" else TK["rear"][1]
            elif z == "hf":
                ce = TK["ce"][0]
                if alpha > 0 and rng_.random() < GLACIS_SHARE:
                    ce *= interp(GLACIS_MUL[TK["glacis"]], alpha)
            else:
                ce = TK["ce"][1]
        else:                                       # 측면 판, 입사각 = 90 − 방위
            th = 90 - ph
            if z == "hs":
                r = rng_.random(); acc = 0.0; ce = TK["side"][-1][1]
                for frac, c in TK["side"]:
                    acc += frac
                    if r < acc:
                        ce = c; break
            else:
                ce = TK["tside"]
        return {"hf": "차체 전면", "hs": "차체 측면", "tf": "포탑 전면", "ts": "포탑 측면"}[z] + (" (후면)" if rear and z in ("hf", "tf") else ""), a["pen"] * heat_angle_mul(th), ce

    def tank_internal(V, w, zname, a, r):
        """관통 1발 → 내부 피해(승무원·모듈·탄약), sim_internal_damage.internal_roll 재사용."""
        side = "우측" if (w.x - V["x"]) < 0 else "좌측"     # 전차는 -y로 진행 → 오른쪽은 -x
        if zname == "상부":
            face = "포탑 전면" if rng.random() < 0.5 else "차체 후면"      # 포탑 지붕 / 기관실 덮개 (시험 가정)
        elif "후면" in zname:
            face = "차체 후면" if zname.startswith("차체") else "포탑 후면"
        elif "측면" in zname:
            face = zname[:2] + " " + side
        else:
            face = zname
        cls = "ATGM" if a.get("guided") else "HEAT"
        _, _, _, ammo = internal_roll(rng, TANK_FAMILY[att_side], face, cls, r, pts=V["pts"], mpts=V["mpts"])
        ev = log.setdefault("tank_ev", {})
        if ammo:
            ev[ammo] = ev.get(ammo, 0) + 1
        if ammo in ("치명", "화재"):                 # 유폭 = 격파, 화재 = 승무원 탈출(전투 이탈)
            V["hp"] = 0
            return
        st = {m: inj_state(p) for m, p in V["pts"].items()}
        g_bad, c_bad = st.get("포수") == "중상", st.get("전차장") == "중상"
        V["fire_mul"] = 0.0 if (g_bad and c_bad) else 0.4 if (g_bad or c_bad) else 1.0
        mp = V["mpts"]
        if max(mp.get("주행장치", 0), mp.get("엔진", 0)) >= MOD_BAD or st.get("조종수") == "중상":
            if not V["immob"]:
                ev["기동 불능"] = ev.get("기동 불능", 0) + 1
            V["immob"] = True
        gun = max(mp.get("주포/약실", 0), mp.get("사격통제", 0))
        V["gun_mul"] = 99 if gun >= MOD_OUT else 2.0 if gun >= MOD_BAD else 1.0
        V["obs_mul"] = 0.6 if mp.get("관측장비", 0) >= MOD_BAD else 1.0
        if V["fire_mul"] <= 0 or V["gun_mul"] >= 99:
            ev["화력 상실"] = ev.get("화력 상실", 0) + 1

    def tank_pen_p(V, w, a):
        phi, alpha, width = tank_geom(V, w, a["elev"])
        r = random.Random(7)                       # 사수가 아는 대략의 관통 가망(고정 난수로 40발 어림)
        n = 0
        for _ in range(40):
            _, peff, ce = tank_zone(phi, alpha, width, a, r)
            n += peff >= ce
        return n / 40
    # 방어 측 대전차화기 (AT_WEAPONS.md): 소련 방어 = RPG-7(PG-7VL) 1정 + RPG-22 2발, 서방 방어 = 드래곤 II 1기 + AT4 2발
    at_list = []
    if at:
        dside = "W" if att_side == "E" else "E"      # 방어 측 편성
        at_list = [dict(a, who=dfn[a["idx"]]) for a in AT_SETS[dside]]
        for a in at_list:
            a["next"] = 0.0
            a["prog"] = 0.0
            a["elev"] = rng.choice(SHOOTER_ELEV[terrain]) if elev and terrain in SHOOTER_ELEV else 0.0
        if flank and at_list:                      # 측면 매복: 주 대전차화기 사수를 공격 축 옆으로
            w0 = at_list[0]["who"]
            w0.x, w0.y = max(f.x for f in dfn) + FLANK_POS[0], FLANK_POS[1]
            w0.hide = hide                          # 준비된 매복 은폐(쏘기 전까지 발견 거리 배율)

    def is_att(s):
        return id(s) in att_set

    # 정찰 사격용 의심 지점: 방어선 깊이를 한 번 잘못 짐작(편향) + 좌우로 훑음
    xs = [f.x for f in dfn]
    sus_x = (min(xs) - SUSPECT_PAD_X, max(xs) + SUSPECT_PAD_X)
    sus_y = rng.gauss(0, SUSPECT_ERR_Y[terrain]) if recon else 0.0   # recon 아닐 때는 난수를 쓰지 않음(기존 결과 유지)
    log["recon_rds"] = 0
    log["frag_hits"] = 0

    def posture(s):
        if is_att(s):
            return "stand" if s.moving else "prone"
        return "prone"

    def exposure(s):
        if is_att(s):
            return 1.0 if s.moving else T["exp_att_halt"]
        return T["exp_def"]

    def conceal(s):
        return (T["conc_att"] if is_att(s) else T["conc_def"]) * getattr(s, "hide", 1.0)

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
                dmin = min((math.hypot(V["x"] - m.x, V.get("y", 1e9) - m.y) for V in ifvs + tanks if V["alive"]), default=1e9)
                m.buff = next((mul for lim, mul in ARMOR_BUFF if dmin <= lim), 1.0)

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
                rmax = min(rmax, FIRE_DISCIPLINE[1] if burst > 1 else FIRE_DISCIPLINE[0])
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
                elif t - f.fired_t < BLIND_FIRE_WINDOW:   # 총구 화염 쪽으로 응사(식별 없음)
                    blind.append((d, f))
            unseen = False
            if not vis and not blind and recon and is_att(s):
                # 지역 사격: 최근 6초 안 IFV 착탄 지점(예광·폭연을 보고) 없으면 의심 선을 훑음
                imp = [V["impact"] for V in ifvs if V.get("impact") and t - V["impact"][2] < 6]
                px, py = (imp[-1][0], imp[-1][1]) if imp else (rng.uniform(*sus_x), sus_y)
                d = math.hypot(px - s.x, py - s.y)
                if d > rmax or (not imp and not any(V["alive"] for V in ifvs)):
                    continue
                s.cool = 60.0 / rpm * burst / AREA_FIRE_RATE * (2.0 if s.stage() == 3 else 1.0) * rng.uniform(.8, 1.2)
                s.fired_t = t
                ae = aim_err(s.skill) * 0.7 * 2.0 * (2.0 if s.stage() == 3 else 1.0)
                rf = range_factor(d)
                for b in range(burst):
                    sig = d / 1000 * math.hypot(wsig + 0.2 * b, ae)
                    ix, dy = px + rng.gauss(0, sig) + rng.gauss(0, 3.0), rng.gauss(0, sig)   # 지점 자체가 대충(±3m)
                    log["shots"] += 1
                    for f in foes:
                        if not f.alive or abs(f.y - py) > 10:
                            continue
                        lat = abs(f.x - ix)
                        hf = SIL_H[posture(f)] * exposure(f)
                        if lat <= .225 and abs(dy) <= hf / 2:
                            log["hits"] += 1
                            wound(f, ammo, d, rng, t, foes, posture(f))
                            continue
                        add = near_add(math.hypot(lat, max(0.0, abs(dy) - SIL_H[posture(f)] / 2))) * rf
                        if add:
                            f.add_stress(add * (2 if t - f.quiet_since < 3 else 1), t)
                continue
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
            long_mg = s.weapon in ("PKM", "M249", "RPK-74") and d > MG_SWEEP_FROM
            wm = wsig * (1 + (d - MG_SWEEP_FROM) / MG_SWEEP_FROM) if long_mg else wsig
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
                r_id = 3000 * size * T["conc_def"] * getattr(f, "hide", 1.0) * (2.0 if t - f.fired_t < 5 else 1.0) * OBS_MUL   # 차량 광학·열상, 전차장 관측(열상 유무 반영)
                if d <= r_id or t - f.fired_t < 8:
                    cand.append((d, f, d <= r_id))
            if not cand and not recon:
                log[key] = t + 1.0
                continue
            if cand and tfix:                              # 전투 불능(중상·사망 직전) 병사는 뒤로
                ok = [c for c in cand if c[1].effective]
                cand = ok or cand
            if cand:
                at_men = [c for c in cand if any(a["who"] is c[1] and t - a.get("shot_t", -99) < 15 for a in at_list)]
                d, tg, seen = min(at_men or cand, key=lambda z: z[0])   # 대전차 사수를 먼저 노림
                ax, ay = tg.x, tg.y
                if spall and T["exp_def"] < 1.0:           # 엄폐 뒤: 병사 대신 바로 앞 엄폐물 면에 쏨
                    ax, ay = tg.x, tg.y + rng.uniform(*COVER_AIM_OFFSET[terrain]) * (1 if vy > tg.y else -1)
            else:                                          # 정찰 사격: 매복 의심 선을 훑음
                tg, seen = None, False
                ax, ay = rng.uniform(*sus_x), sus_y
                d = math.hypot(ax - 15, ay - vy)
                log["recon_rds"] += 3
            log[key] = t + 4.0 * rng.uniform(.8, 1.2)      # 3발 점사, 4초마다
            V["fired_t"] = t
            V["tgt"] = tg
            # 기관포 고폭(VEHICLE_WEAPONS_VS_INFANTRY §1): BMP-2 30mm 3UOF8 R50 3~5m·스트레스 기본 1.9·파편 15, M2A2 25mm 2~3m·1.5·12
            he = IFV_HE[att_side]
            R50, ST0, FD = rng.uniform(*he["r50"]), he["stress"], he["frag"]
            expo = 1.5 if T["exp_def"] >= 1.0 else 1.0                 # 엎드림 1.5, 엄폐(숲·시가지) 1.0
            for b in range(3):
                sig = d / 1000 * math.hypot(0.5, 1.0 * (1 if seen else 2) * GUN_MUL)   # 포수 사격 → 조준 흔들림
                bx, by = ax + rng.gauss(0, sig), ay + rng.gauss(0, sig)
                V["impact"] = (bx, by, t)
                if frag == "count":                        # 파편 수 기반 다중 피격 (VWI §1-B)
                    def _st(f, df, st0):
                        f.add_stress(st0 * df * expo * (2 if t - f.quiet_since < 3 else 1), t)
                    def _hit(f, fd):
                        log["frag_hits"] += 1
                        frag_wound(f, rng, t, dfn, fd, pen_serious=False)
                    sp = COVER_SPALL.get(terrain, {}).get(IFV_GUN[att_side], 0.0) if spall else 0.0
                    e_eff = T["exp_def"] + (1 - T["exp_def"]) * sp
                    frag_burst(rng, bx, by, IFV_GUN[att_side], [f for f in dfn if f.alive],
                               lambda f: SIL_H["prone"] * e_eff, _hit, _st)
                    continue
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

        # ---- 전차 지원 (주포 고폭 + 공축 기관총) ----
        for k, V in enumerate(tanks):
            if not V["alive"]:
                continue
            front_y = min(s.y for s in att if s.alive) if any(s.alive for s in att) else 40.0
            off = {"back": 150.0, "with": 0.0, "front": -50.0}[ifv_pos]
            if not V["immob"] or "y" not in V:
                V["y"] = max(20.0, min(front_y + off, {"개활지": 1e9, "숲": 150.0, "시가지": 200.0}[terrain]))
            if V["fire_mul"] <= 0:
                continue
            if pre_smoke and V["smoke"] and V["y"] <= 300:
                V["smoke"] -= 1
                V["sm0"], V["sm1"] = t, t + SMOKE[0] + SMOKE[1]
            if V["sm0"] <= t <= V["sm1"]:
                continue
            vx, vy = V["x"], V["y"]
            cand = []
            for f in dfn:
                if not f.alive:
                    continue
                d = math.hypot(f.x - vx, f.y - vy)
                size = math.sqrt(0.45 * SIL_H["prone"] * T["exp_def"] / 8.3)
                r_id = 3000 * size * T["conc_def"] * getattr(f, "hide", 1.0) * (2.0 if t - f.fired_t < 5 else 1.0) * OBS_MUL * V["obs_mul"]
                if d <= r_id or t - f.fired_t < 8:
                    cand.append((d, f, d <= r_id))
            ok = [c for c in cand if c[1].effective]
            cand = ok or cand
            if not cand:
                continue
            at_men = [c for c in cand if any(a["who"] is c[1] and t - a.get("shot_t", -99) < 15 for a in at_list)]
            d, tg, seen = min(at_men or cand, key=lambda z: z[0])
            V["fired_t"] = t
            V["tgt"] = tg
            # 주포 고폭: 1발, 8초마다. 엄폐 뒤면 엄폐물 면에 쏨
            if t >= V["gun_t"] and V["he"] > 0 and V["gun_mul"] < 9:
                V["gun_t"] = t + TK["reload"] * rng.uniform(.9, 1.2) / V["fire_mul"]
                V["he"] -= 1
                log.setdefault("tank_he", 0); log["tank_he"] += 1
                ax, ay = tg.x, tg.y
                if spall and T["exp_def"] < 1.0:
                    ay = tg.y + rng.uniform(*COVER_AIM_OFFSET[terrain]) * (1 if vy > tg.y else -1)
                sig = d / 1000 * math.hypot(0.3, 0.5 * (1 if seen else 2) * GUN_MUL) * V["gun_mul"]
                bx, by = ax + rng.gauss(0, sig), ay + rng.gauss(0, sig)
                V["impact"] = (bx, by, t)
                expo = 1.5 if T["exp_def"] >= 1.0 else 1.0
                def _st(f, df, st0):
                    f.add_stress(st0 * df * expo * (2 if t - f.quiet_since < 3 else 1), t)
                def _hit(f, fd):
                    log["frag_hits"] += 1
                    frag_wound(f, rng, t, dfn, fd, pen_serious=False)
                sp = COVER_SPALL.get(terrain, {}).get(TK["shell"], 0.0) if spall else 0.0
                e_eff = T["exp_def"] + (1 - T["exp_def"]) * sp
                frag_burst(rng, bx, by, TK["shell"], [f for f in dfn if f.alive], lambda f: SIL_H["prone"] * e_eff, _hit, _st)
            # 공축 기관총: 식별된 표적에만
            if seen and t >= V["coax_t"]:
                V["coax_t"] = t + COAX_INTERVAL * rng.uniform(.8, 1.2) / V["fire_mul"]
                ae = 0.7 * GUN_MUL
                h_full = SIL_H["prone"] * T["exp_def"] * (0.5 if tg.stage() == 3 else 1.0)
                rf = range_factor(d)
                for b in range(COAX_BURST):
                    sg = d / 1000 * math.hypot(COAX_SIG + 0.1 * b, ae)
                    dx, dy = rng.gauss(0, sg), rng.gauss(0, sg)
                    hit = abs(dx) <= .225 and abs(dy) <= h_full / 2 and tg.state != "dead"
                    covered_hit = (not hit and abs(dx) <= .225 and abs(dy) <= SIL_H["prone"] / 2
                                   and T["exp_def"] < 1 and T["cover_ke"] > pen_at(TK["coax"], d))
                    for f in dfn:
                        if not f.alive or abs(f.y - tg.y) > 10 or (f is tg and hit):
                            continue
                        dd = math.hypot(abs(f.x - (tg.x + dx)), max(0.0, abs(dy) - SIL_H["prone"] / 2))
                        add = near_add(dd) * rf
                        if f is tg and covered_hit:
                            add = max(add, 6 * rf)
                        if add:
                            f.add_stress(add * (2 if t - f.quiet_since < 3 else 1), t)
                    if hit:
                        log.setdefault("coax_hits", 0); log["coax_hits"] += 1
                        wound(tg, TK["coax"], d, rng, t, dfn, "prone")
                        if tg.state == "dead":
                            break

        # ---- 방어 측 대전차 사격 (AT_WEAPONS §2-A 조준 시간) ----
        for a in at_list:
            w = a["who"]
            if a["ammo"] <= 0 or t < a["next"] or not w.effective or w.aiding or w.stage() >= 4:
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            live = [V for V in ifvs + tanks if V["alive"] and not (V["sm0"] <= t <= V["sm1"])
                    and (V.get("kind") != "tank" or tank_pen_p(V, w, a) >= AT_MIN_PEN_P)]   # 뚫을 가망이 없는 전차는 안 쏨
            if not live:
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            # 표적: 잘 뚫리는 전차(측면·상부가 드러남, 관통 가망 50% 이상)를 먼저, 아니면 가까운 차량 (AI 시험값)
            V = min(live, key=lambda V: (0 if V.get("kind") == "tank" and tank_pen_p(V, w, a) >= 0.5 else 1,
                                         math.hypot(V["x"] - w.x, V["y"] - w.y)))
            d = math.hypot(V["x"] - w.x, V["y"] - w.y)
            if d > a["rng"] or (a["guided"] and d < 65):
                a["prog"] = max(0.0, a["prog"] - DT / 2)
                continue
            # 조준 진행: LOS가 있으면 자세와 상관없이 진행. 숙련 배율(45 기준 1.0), 제압(동요)이면 절반 속도
            a["prog"] = min(1.0, a["prog"] + DT / (a["aim"] * (at_skill_sig(w.skill) if at_real else 1.0)) * (0.5 if w.stage() == 3 else 1.0))
            urgent = w.stage() >= 2 or (V.get("tgt") is w and V["fired_t"] > t - 4)   # 급박: 불안 이상이거나 그 IFV가 나를 쏘는 중
            if a["prog"] < 1.0 and not (urgent and a["prog"] >= AT_URGENT_PROG):
                continue
            if at_real:                                    # 망설임: 스트레스 단계별로 쏘려는 순간 못 쏨 (AT_WEAPONS §2-B)
                if rng.random() < min(0.95, AT_BALK[w.stage()] * balk_skill(w.skill)):
                    a["next"] = t + rng.uniform(*AT_BALK_DELAY)
                    a["prog"] *= 0.5
                    log.setdefault("at_balk", 0); log["at_balk"] += 1
                    continue
            elif w.stage() == 3 and rng.random() < 0.5:   # 제압(동요): 쏠 기회 절반
                a["next"] = t + 2.0
                continue
            under = at_real and t - w.last_ev < AT_UNDER_FIRE_WIN
            aim_mul = aim_penalty(a["prog"])
            a["prog"] = 0.0
            a["ammo"] -= 1
            a["next"] = t + max(a["reload"], 1.0)
            a["shot_t"] = t
            w.fired_t = t
            if getattr(w, "hide", 1.0) < 1.0:
                w.hide = 1.0                            # 쏘면 매복이 드러남
            if a["guided"]:
                p = 0.75 * (1 - 0.3 * (w.stage() >= 2)) * (0.5 if w.stage() == 3 else 1.0) / (1 + 0.25 * (aim_mul - 1))   # 드래곤: 유도라 조준 미완 영향 작음
                if at_real:
                    p *= AT_COMBAT_GUIDED * (AT_UNDER_FIRE_GUIDED if under else 1.0)
            else:
                frac = d / a["rng"]
                sig = 1.35 * frac * (at_skill_sig(w.skill) if at_real else 1.0) * (1 + frac * frac) / 2 * (2.0 if w.stage() == 3 else 1.15 if w.stage() == 2 else 1.0) * aim_mul \
                    * ((AT_COMBAT_SIG * (AT_UNDER_FIRE_SIG if under else 1.0)) if at_real else 1.0)
                lead = 3.0 * d / a["vel"] * (at_skill_lead(w.skill) if at_real else 0.25)                     # IFV는 엄호 중 천천히 움직임(초속 3m)
                VW, VH = (tank_geom(V, w, a["elev"])[2], V["h"]) if V.get("kind") == "tank" else (IFV_W, IFV_H)
                p = p_rect(VW, VH, math.hypot(sig, lead)) * (math.erf(VH / 2 / (sig * math.sqrt(2))) / max(1e-9, math.erf(VH / 2 / (math.hypot(sig, lead) * math.sqrt(2)))))
                p = min(1.0, p)
            log.setdefault("at_shots", 0); log["at_shots"] += 1
            if V["smoke"] and rng.random() < 0.6:          # 발사 목격(SMOKE_OBSCURANTS §4-A 기본 60%) → 연막 일제
                V["smoke"] -= 1
                V["sm0"], V["sm1"] = t + SMOKE[0], t + SMOKE[0] + SMOKE[1]
                log.setdefault("smoke_used", 0); log["smoke_used"] += 1
            if rng.random() < p:
                log.setdefault("at_hits", 0); log["at_hits"] += 1
                if V.get("kind") == "tank":
                    zname, peff, ce = tank_zone(*tank_geom(V, w, a["elev"]), a, rng)
                    log.setdefault("tz", {}); log["tz"][zname] = log["tz"].get(zname, 0) + 1
                    if peff >= ce:
                        V["hp"] -= a["hp"]
                        log.setdefault("tank_pen", 0); log["tank_pen"] += 1
                        if internal:
                            tank_internal(V, w, zname, a, (peff - ce) / peff)
                    else:
                        log["tank_nonpen"] += 1
                else:
                    V["hp"] -= a["hp"] * LIGHT_ARMOR_MUL
                if V["hp"] <= 0:
                    V["alive"] = False
                    log["tank_lost" if V.get("kind") == "tank" else "ifv_lost"] += 1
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


def frag_wound(tg, rng, t, side, base=25, pen_serious=True):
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
    elif tg.dmg >= 60 or (pen_serious and z == "몸통" and not blocked):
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
    rec = fh = 0
    ats = ath = atb = 0
    tkl = tkhe = 0
    tkp = tkn = 0
    tz = {}
    tev = {}
    for _ in range(N):
        r, t, att, dfn, log = run(rng, **kw)
        lost += log.get("ifv_lost", 0)
        ats += log.get("at_shots", 0); ath += log.get("at_hits", 0); atb += log.get("at_balk", 0)
        tkl += log.get("tank_lost", 0); tkhe += log.get("tank_he", 0)
        tkp += log.get("tank_pen", 0); tkn += log.get("tank_nonpen", 0)
        for zn, c in log.get("tz", {}).items():
            tz[zn] = tz.get(zn, 0) + c
        for e, c in log.get("tank_ev", {}).items():
            tev[e] = tev.get(e, 0) + c
        rec += log.get("recon_rds", 0); fh += log.get("frag_hits", 0)
        res[r] = res.get(r, 0) + 1
        cas_a += sum(not s.effective for s in att)
        cas_d += sum(not s.effective for s in dfn)
        dead_a += sum(s.state == "dead" for s in att)
        dead_d += sum(s.state == "dead" for s in dfn)
        tt += t
        hits += log["hits"]; shots += log["shots"]
    succ = res.get("공격 성공", 0) / N * 100
    ifv_txt = f" | {lost/N:.2f}" if kw.get("ifv") else " | —"
    extra = f" {rec/N:.0f} | {fh/N:.1f} |" if kw.get("frag") == "count" or kw.get("recon") else ""
    if kw.get("at"):
        extra += f" {ats/N:.2f} | {ath/max(1,ats)*100:.0f}% | {atb/N:.2f} |"
    if "tank" in sys.argv:
        extra += f" {tkl/N:.2f} | {tkhe/N:.1f} |"
    if "ambush" in sys.argv:
        tot = sum(tz.values()) or 1
        zs = ", ".join(f"{k} {v/tot*100:.0f}%" for k, v in sorted(tz.items(), key=lambda z: -z[1]))
        es = ", ".join(f"{k} {v/N:.2f}" for k, v in sorted(tev.items(), key=lambda z: -z[1]))
        extra += f" {(tkp+tkn)/N:.2f} | {tkp/max(1,tkp+tkn)*100:.0f}% | {tkl/N:.2f} | {zs} | {es} |"
    print(f"| {label} | {succ:.0f}% | {cas_a/N:.1f} ({dead_a/N:.1f}) | {cas_d/N:.1f} ({dead_d/N:.1f}) | {tt/N:.0f}s | {hits/max(1,shots)*100:.1f}%{ifv_txt} |{extra}")


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 100
    if "atreal" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 | 대전차 발사/판 | 대전차 명중률 | 망설임/판 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("개활지", "숲", "시가지"):
            for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                base = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True)
                summary(f"{terr} · {lab} 같이 1:1 — §8 기준", N, **base)
                summary(f"{terr} · {lab} 같이 1:1 — 실전 요인", N, **base, at_real=True)
                summary(f"{terr} · {lab} 같이 1:1 — 실전 요인 + 정찰 사격", N, **base, at_real=True, recon=True)
                summary(f"{terr} · {lab} 같이 2:1 2대 — 실전 요인", N, **dict(base, n_att=2, ifv=2), at_real=True)
        sys.exit()
    if "ambush" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 | 대전차 발사/판 | 대전차 명중률 | 망설임/판 | 전차 피탄/판 | 전차 관통률 | 전차 손실 | 피탄 구역 | 전차 내부 사건/판 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
        if "v2" in sys.argv:
            for terr in ("개활지", "숲", "시가지"):
                for side, lab in (("E", "소련 BMP-2 + T-80B (광학)"), ("W", "서방 M2A2 + M1A1 (열상)")):
                    base = dict(terrain=terr, att_side=side, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True,
                                at_real=True, recon=True, ifv=1, tank=1, sensor=True, internal=True)
                    summary(f"{terr} · {lab} 1:1 — 정면 방어선", N, **base)
                    if terr == "개활지":
                        continue
                    summary(f"{terr} · {lab} 1:1 — 측면 매복(위장)", N, **base, flank=True, hide=AMBUSH_HIDE)
                    if terr == "시가지":
                        summary(f"{terr} · {lab} 1:1 — 측면 매복(위장) + 건물 층", N, **base, flank=True, hide=AMBUSH_HIDE, elev=True)
                    summary(f"{terr} · {lab} 1:1 — 측면 매복(위장), 전차만", N, **dict(base, ifv=0), flank=True, hide=AMBUSH_HIDE)
                    summary(f"{terr} · {lab} 1:1 — IFV만(비교)", N, **dict(base, tank=0))
            sys.exit()
        for terr in ("숲", "시가지"):
            for side, lab in (("E", "소련 BMP-2 + T-80B"), ("W", "서방 M2A2 + M1A1")):
                base = dict(terrain=terr, att_side=side, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True, at_real=True, recon=True, ifv=1, tank=1)
                summary(f"{terr} · {lab} 1:1 — 정면 방어선", N, **base)
                if terr == "시가지":
                    summary(f"{terr} · {lab} 1:1 — 건물 층(0·3·6·9m)", N, **base, elev=True)
                summary(f"{terr} · {lab} 1:1 — 측면 매복", N, **base, flank=True)
                summary(f"{terr} · {lab} 1:1 — 측면 매복(위장, 발견 거리 ×0.4)", N, **base, flank=True, hide=0.4)
                if terr == "시가지":
                    summary(f"{terr} · {lab} 1:1 — 측면 매복 + 건물 층", N, **base, flank=True, elev=True)
                    summary(f"{terr} · {lab} 1:1 — 측면 매복(위장) + 건물 층", N, **base, flank=True, elev=True, hide=0.4)
        sys.exit()
    if "tank" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 | 대전차 발사/판 | 대전차 명중률 | 망설임/판 | 전차 손실 | 전차 고폭 발수 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("개활지", "숲", "시가지"):
            for side, lab in (("E", "소련 BMP-2 / T-80B"), ("W", "서방 M2A2 / M1A1")):
                base = dict(terrain=terr, att_side=side, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True, at_real=True, recon=True)
                summary(f"{terr} · {lab} 1:1 — IFV 1대 (승무원 숙련)", N, **base, ifv=1)
                for cs, cl in ((15, "신병"), (75, "베테랑"), (100, "최정예")):
                    summary(f"{terr} · {lab} 1:1 — IFV 1대 (승무원 {cl})", N, **base, ifv=1, crew=cs)
                summary(f"{terr} · {lab} 1:1 — IFV 1대 + 전차 1대", N, **base, ifv=1, tank=1)
                summary(f"{terr} · {lab} 1:1 — 전차 1대만", N, **base, ifv=0, tank=1)
        sys.exit()
    if "grade" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 | 대전차 발사/판 | 대전차 명중률 | 망설임/판 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("숲", "시가지"):
            for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                for sk, sl in ((15, "신병"), (45, "숙련"), (75, "베테랑"), (90, "정예"), (100, "최정예")):
                    kw = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True, at_real=True, recon=True)
                    kw["skill_w" if side == "E" else "skill_e"] = sk
                    summary(f"{terr} · {lab} 1:1 — 방어 측 {sl}({sk})", N, **kw)
                for sk, sl in ((15, "신병"), (75, "베테랑"), (100, "최정예")):
                    kw = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True, at_real=True, recon=True)
                    kw["skill_e" if side == "E" else "skill_w"] = sk
                    summary(f"{terr} · {lab} 1:1 — 공격 측 {sl}({sk}), 방어 측 숙련", N, **kw)
        sys.exit()
    if "balk" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 | 대전차 발사/판 | 대전차 명중률 | 망설임/판 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("숲", "시가지"):
            for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                for sk, sl in ((15, "신병"), (45, "숙련"), (75, "베테랑")):
                    kw = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True, frag="count", tfix=True, spall=True, at_real=True, recon=True)
                    kw["skill_w" if side == "E" else "skill_e"] = sk          # 방어 측 숙련만 바꿈
                    summary(f"{terr} · {lab} 1:1 + 정찰 사격 — 방어 측 {sl}({sk})", N, **kw)
        sys.exit()
    if "recon" in sys.argv:
        print("| 조건 | 공격 성공 | 공격 측 전투 불능 (사망) | 방어 측 전투 불능 (사망) | 평균 시간 | 소화기 명중률 | IFV 손실 | 정찰 사격 탄 수 | 파편 명중 조각 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("개활지", "숲", "시가지"):
            for side, lab in (("E", "소련 + BMP-2"), ("W", "서방 + M2A2")):
                base = dict(terrain=terr, att_side=side, ifv=1, at=True, ifv_pos="with", armor_buff=True)
                summary(f"{terr} · {lab} 같이 1:1 — 옛 파편(§17 기준)", N, **base)
                summary(f"{terr} · {lab} 같이 1:1 — 파편 수", N, **base, frag="count")
                if "v2" not in sys.argv:
                    summary(f"{terr} · {lab} 같이 1:1 — 파편 수 + 정찰 사격", N, **base, frag="count", recon=True)
                    if terr != "개활지":
                        summary(f"{terr} · {lab} 같이 1:1 — 파편 수 + 정찰 사격 + 사전 연막", N, **base, frag="count", recon=True, ifv_smoke=True, pre_smoke=True)
                    summary(f"{terr} · {lab} 같이 2:1 2대 — 파편 수", N, **dict(base, n_att=2, ifv=2), frag="count")
                    summary(f"{terr} · {lab} 같이 2:1 2대 — 파편 수 + 정찰 사격", N, **dict(base, n_att=2, ifv=2), frag="count", recon=True)
                    continue
                v2 = dict(frag="count", tfix=True, spall=True)
                summary(f"{terr} · {lab} 같이 1:1 — 파편 수 + 표적 수정", N, **base, frag="count", tfix=True)
                summary(f"{terr} · {lab} 같이 1:1 — + 엄폐물 너머 파편", N, **base, **v2)
                summary(f"{terr} · {lab} 같이 1:1 — + 엄폐물 너머 파편 + 정찰 사격", N, **base, **v2, recon=True)
                summary(f"{terr} · {lab} 같이 2:1 2대 — + 엄폐물 너머 파편", N, **dict(base, n_att=2, ifv=2), **v2)
                summary(f"{terr} · {lab} 같이 2:1 2대 — + 엄폐물 너머 파편 + 정찰 사격", N, **dict(base, n_att=2, ifv=2), **v2, recon=True)
        sys.exit()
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
