#!/usr/bin/env python3
"""보병 소대 + 차량 공격 대 보병 소대 + 차량 방어 시험 — 2026-12-12 (게임 설계 검토용, 시험값).

분대 시뮬(sim_squad_fight.py)을 소대로 키우고, 차량 대 차량 교전(ATGM·기관포 철갑·전차포)을 붙인다.
규칙 출처:
  보병: units/infantry/DESIGN §10~13, ARMOR_AMMO, AT_WEAPONS §1~2-C, VEHICLE_WEAPONS_VS_INFANTRY §1-B
  차량: vehicles/1989 (BMP-2·M2A2·T-80B·M1A1 장갑·HP), ammunition (콩쿠르스·TOW 2·M829·3BM42·M830·3BK29),
        systems/combat SIDE_OBLIQUE_HITS §2, APFSDS_DAMAGE_CURVES, AUTOCANNON_DAMAGE §1-A, INTERNAL_DAMAGE_LAYOUT
편제(시험, AT_WEAPONS §5):
  소련 BMP 소대 = BMP-2 3대 + 분대 3개(8명: AK-74 ×5, RPK-74, PKM, RPG-7 1정 + RPG-22 2발)
  미군 브래들리 소대 = M2A2 4대 + 하차 분대 2개(9명: M16A2 ×7, M249 ×2, 분대마다 드래곤 II 1기 + AT4 2발) + 소대 드래곤 1기
단순화: 2D, 낮·맑음, 하차 상태로 시작, 방어 측 IFV는 분대 뒤 60m 차체 은폐 진지(포탑만 노출), 차량 승무원 스트레스 없음.
실행: python3 scripts/sim_platoon_combined.py [회수]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from infantry_params import *  # noqa: F401,F403,E402
from sim_internal_damage import internal_roll, inj_state  # noqa: E402
from sim_squad_fight import Soldier, wound, frag_wound, p_rect, TERRAIN, EYE_IDENT  # noqa: E402

DT = 0.5
TMAX = 900.0
START = {"개활지": 500.0, "숲": 180.0, "시가지": 220.0}        # 하차 지점(분대 시뮬과 같음)
VEH_START = {"개활지": 1500.0, "숲": 180.0, "시가지": 220.0}    # 차량(탑승 상태) 출발
MOUNTED_SPEED = 6.0                                             # 탑승 접근 속도 m/s
LOS_CAP = {"개활지": 1e9, "숲": 150.0, "시가지": 200.0}


def lin_ke(ap, d):
    return ap["ke10"] + (ap["ke2k"] - ap["ke10"]) * min(d, 2000) / 2000


# ---------------- 편제 ----------------
def sov_squad(x0, y0, skill, armor="6B2", rpg=True):
    w = ["AK-74", "AK-74", "RPK-74", "AK-74", "PKM", "AK-74", "AK-74", "AK-74"]
    out = [Soldier("E", wp, armor, x0 + 5.7 * i, y0, skill, team=0 if i < 4 else 1, leader=(i == 7)) for i, wp in enumerate(w)]
    at = []
    if rpg:
        at = [dict(AT_SETS["E"][0], who=out[1]), dict(AT_SETS["E"][1], who=out[3]), dict(AT_SETS["E"][2], who=out[6])]
    return out, at


def us_squad(x0, y0, skill):
    w = ["M16A2"] * 3 + ["M249"] + ["M16A2"] * 3 + ["M249"] + ["M16A2"]
    out = [Soldier("W", wp, "PASGT", x0 + 5 * i, y0, skill, team=0 if i < 4 else 1, leader=(i == 8)) for i, wp in enumerate(w)]
    at = [dict(AT_SETS["W"][0], who=out[2]), dict(AT_SETS["W"][1], who=out[1]), dict(AT_SETS["W"][2], who=out[5])]
    return out, at


def make_side(side, role, y0, skill, n_veh, tanks, extra_at, rng):
    """role: 'att' 또는 'def'. 반환 (병사들, 대전차 목록, 차량들)."""
    men, ats = [], []
    if side == "E":
        for k in range(3):
            m, a = sov_squad(-20 + 60 * k, y0, skill)
            men += m; ats += a
    else:
        for k in range(2):
            m, a = us_squad(-5 + 75 * k, y0, skill)
            men += m; ats += a
        ats.append(dict(AT_SETS["W"][0], who=men[11]))           # 소대 드래곤 1기(시험 가정: 2분대 소총수)
    for name in extra_at:                                        # 대대 대전차 배속(2인조) — 사수만 둔다
        s = Soldier(side, "AK-74" if side == "E" else "M16A2", "6B2" if side == "E" else "PASGT",
                    rng.uniform(-30, 150), y0 + (-15 if role == "def" else 20), skill)
        men.append(s)
        ats.append(dict(AT_EXTRA[name], who=s))
    vname = ("BMP-2" if side == "E" else "M2A2")
    tname = TANK_NAME[side]
    vehs = []
    for k in range(n_veh):
        vehs.append(new_veh(vname, -10 + 140 * k / max(1, n_veh - 1), y0 + (-30 if role == "def" else 0), role))
    for k in range(tanks):
        vehs.append(new_veh(tname, 10 + 120 * k / max(1, tanks - 1) if tanks > 1 else 60, y0 + (-30 if role == "def" else 0), role))
    if role == "att":                                         # 탑승: 분대 k는 차량 k에 탄다
        sq = 8 if side == "E" else 9
        for i, m in enumerate(men):
            k = min(i // sq, n_veh - 1) if n_veh else -1
            m.ride = vehs[k] if k >= 0 and i < sq * (3 if side == "E" else 2) else None
    for a in ats:
        a.update(next=0.0, prog=0.0, elev=0.0)
    return men, ats, vehs


def new_veh(name, x, y, role):
    v = dict(VEH[name])
    v.update(name=name, x=x, y=y, role=role, alive=True, hp=VEH[name]["hp"], fired_t=-99.0, cool=random.random() * 3,
             hull_down=(role == "def"), pts={}, mpts={}, immob=False, fire_mul=1.0, gun_mul=1.0,
             m_ammo=0, m_ready=0, m_reload=0.0, guiding_until=-1.0, he_left=0, tgt=None)
    if "atgm" in v:
        v["m_ammo"], v["m_ready"] = v["atgm"]["ammo"], v["atgm"]["ready"]
    if v["kind"] == "tank":
        v["he_left"] = v["he_n"]
    return v


# ---------------- 차량 피격 판정 ----------------
def bearing(V, sx, sy):
    """V에서 본 사수 방위(0 정면, 90 측면, 180 후면). 공격 측은 -y, 방어 측은 +y를 본다."""
    dx, dy = sx - V["x"], sy - V["y"]
    fwd = -dy if V["role"] == "att" else dy
    return math.degrees(math.atan2(abs(dx), fwd)), dx


def face_area(V, phi):
    pr = math.radians(phi if phi <= 90 else 180 - phi)
    w = V["w"] * abs(math.cos(pr)) + V["L"] * abs(math.sin(pr))
    h = V["h"] * (HULL_DOWN_EXP if V["hull_down"] else 1.0)
    return w, h


def roll_zone(V, phi, alpha, rng):
    """한 발 → (구역, 입사각, (KE, CE))."""
    w, h = face_area(V, phi)
    if alpha > 0 and rng.random() < top_hit_prob(V["L"], V["w"], w * h, alpha):
        return "상부", max(0.0, 60 - alpha), V["arm"]["top"]
    rear, hf, hs, tf, ts = zone_probs(V["zt"], phi)
    if V["hull_down"]:                                        # 차체 은폐: 포탑만
        hf = hs = 0.0
        if tf + ts == 0:
            tf = 1.0
    z = rng.choices(("hf", "hs", "tf", "ts"), weights=(hf, hs, tf, ts))[0]
    ph = 180 - phi if rear else phi
    if z in ("hf", "tf"):
        key = ("hr" if z == "hf" else "tr") if rear else z
        return {"hf": "차체 전면", "tf": "포탑 전면", "hr": "차체 후면", "tr": "포탑 후면"}[key], ph, V["arm"][key]
    if z == "hs":
        r = rng.random(); acc = 0.0; arm = V["arm"]["hs"][-1][1]
        for frac, val in V["arm"]["hs"]:
            acc += frac
            if r < acc:
                arm = val; break
        return "차체 측면", 90 - ph, arm
    return "포탑 측면", 90 - ph, V["arm"]["ts"]


VDMG = {"veh": next((float(a.split("=")[1]) for a in sys.argv if a.startswith("vdmg=")), 1.0),   # TTK 시험(2026-12-15): 차량·전차포·기관포·차량 ATGM
        "inf": next((float(a.split("=")[1]) for a in sys.argv if a.startswith("infdmg=")), None)}   # 보병 대전차(없으면 veh와 같음)


def resolve(V, rnd, phi, dx, alpha, rng, log):
    """rnd = dict(kind 'KE'|'AC'|'HEAT'|'ATGM', pen(0°), hp). 관통하면 HP·내부 피해."""
    zone, th, (ke, ce) = roll_zone(V, phi, alpha, rng)
    if rnd["kind"] in ("KE", "AC"):
        P, R = rnd["pen"] * interp(KE_ANGLE, th), ke
    else:
        P, R = rnd["pen"] * heat_angle_mul(th), ce
    log.setdefault("vz", {}).setdefault(V["name"], {})
    if P < R:
        log["vz"][V["name"]]["비관통"] = log["vz"][V["name"]].get("비관통", 0) + 1
        return
    log["vz"][V["name"]][zone] = log["vz"][V["name"]].get(zone, 0) + 1
    r = (P - R) / P
    if rnd["kind"] in ("KE", "AC"):
        dmg = rnd["hp"] * interp(AP_CURVE[rnd["kind"]], r)
    else:
        dmg = rnd["hp"] * (LIGHT_HEAT_MUL if V["kind"] == "ifv" else 1.0)
    dmg *= VDMG["inf"] if (rnd.get("src") == "inf" and VDMG["inf"] is not None) else VDMG["veh"]
    V["hp"] -= dmg
    if V["kind"] == "tank":
        side = "우측" if dx < 0 else "좌측"
        face = ("포탑 전면" if rng.random() < .5 else "차체 후면") if zone == "상부" else \
            (zone[:2] + " " + side) if "측면" in zone else zone
        cls = {"KE": "APFSDS-W", "AC": "AC-AP", "HEAT": "HEAT", "ATGM": "ATGM"}[rnd["kind"]]
        _, _, _, ammo = internal_roll(rng, V["fam"], face, cls, r, pts=V["pts"], mpts=V["mpts"])
        if ammo in ("치명", "화재"):
            V["hp"] = 0
            log.setdefault("ev", {})[ammo] = log.setdefault("ev", {}).get(ammo, 0) + 1
        st = {m: inj_state(p) for m, p in V["pts"].items()}
        g, c = st.get("포수") == "중상", st.get("전차장") == "중상"
        V["fire_mul"] = 0.0 if (g and c) else .4 if (g or c) else 1.0
        if max(V["mpts"].get("주행장치", 0), V["mpts"].get("엔진", 0)) >= MOD_BAD or st.get("조종수") == "중상":
            V["immob"] = True
        gun = max(V["mpts"].get("주포/약실", 0), V["mpts"].get("사격통제", 0))
        V["gun_mul"] = 99 if gun >= MOD_OUT else 2.0 if gun >= MOD_BAD else 1.0
    if V["hp"] <= 0 and V["alive"]:
        V["alive"] = False
        log.setdefault("lost", {})[V["role"] + ":" + V["name"]] = log.setdefault("lost", {}).get(V["role"] + ":" + V["name"], 0) + 1


# ---------------- 한 판 ----------------
def run(rng, terrain="숲", att_side="E", skill_a=45, skill_d=45, att_veh=3, att_tank=0, def_veh=3, def_extra=(),
        att_extra=(), elev=False, flank=False, pre_smoke=False, support="none", fort=0):
    T = TERRAIN[terrain]
    def_side = "W" if att_side == "E" else "E"
    if att_side == "W" and att_veh == 3:
        att_veh = 4
    if def_side == "W" and def_veh == 3:
        def_veh = 4
    att, at_a, veh_a = make_side(att_side, "att", START[terrain], skill_a, att_veh, att_tank, att_extra, rng)
    dfn, at_d, veh_d = make_side(def_side, "def", 0.0, skill_d, def_veh, 0, def_extra, rng)
    # 혼합 진지: 기관총 자리만 벙커(미군 M249 4 / 18명, 소련 PKM·RPK 6 / 24명 ≈ 22~25%), 나머지는 엄개호(mix) 또는 개인호(mix2)
    for s_ in dfn:
        if fort in ("mix", "mix2"):
            L = 4 if s_.weapon in ("PKM", "M249", "RPK-74", "M60") else (3 if fort == "mix" else 2)
        else:
            L = fort
        s_.buff = getattr(s_, "buff", 1.0) * FORT_STRESS[L]
        s_.pos_lvl = L
        s_.pos_hp = POS_HP.get(L, 0)
    for s_ in att:
        s_.pos_lvl = 0
    log_s = {}                                           # 진지 붕괴·직사 관통 기록 → 끝에 log로 합침

    def lvl(f):
        return getattr(f, "pos_lvl", 0)

    def struct_hit(f, shell, dist):
        """진지 구조 피해(직격 반경 안). 무너지면 개인호(2단계)로 떨어지고 안의 병사가 다칠 수 있다."""
        L = lvl(f)
        R = STRUCT_R_BY.get(shell, STRUCT_R)
        if L < 3 or dist > R or shell not in SHELL_STRUCT:
            return
        dmg, anti, cp = SHELL_STRUCT[shell]
        red = POS_RED[L] * (.5 if cp else 1.0)
        mul = 1.0 if anti else .8
        if shell in ("25mm", "30mm UOF8", "30mm UOR6"):
            mul, red = .1, min(.9, red * 2)
        f.pos_hp -= dmg * mul * (1 - red) * (1 - dist / (R * 2))
        if f.pos_hp <= 0:
            f.pos_lvl = 2
            log_s["collapse"] = log_s.get("collapse", 0) + 1
            if f.alive and rng.random() < COLLAPSE_WOUND[L]:
                frag_wound(f, rng, t, dfn, 20, pen_serious=False)
            f.add_stress(25, t)
    if elev and terrain in SHOOTER_ELEV:
        for a in at_d:
            a["elev"] = rng.choice(SHOOTER_ELEV[terrain])
    if flank and at_d:                                          # 측면 매복: 방어 측 대전차 사수 1명(드래곤·RPG-7)을 공격 축 옆으로
        w0 = at_d[0]["who"]
        w0.x, w0.y = max(f.x for f in dfn) + FLANK_POS[0], FLANK_POS[1]
        w0.hide = AMBUSH_HIDE
    att_set = set(map(id, att))
    for V in veh_a:
        V["y"] = VEH_START[terrain]
    mounted = VEH_START[terrain] > START[terrain]
    if not mounted:
        for m in att:
            m.ride = None
    log = dict(shots=0, hits=0)
    log_s = log
    sensor_mul = {s: (OPTIC_CAMO_MUL[terrain] if VEH_SENSOR[s] == "광학" else 1.0) for s in ("E", "W")}
    t = phase_t = 0.0
    moving_team = 0
    best_front = START[terrain]
    progress_t = 0.0

    def is_att(s):
        return id(s) in att_set

    # ---- 연막 구름 (ARTILLERY §1-F) ----
    smokes = []

    def seg_hits_rect(ax, ay, bx, by, c):
        x0, x1 = c["x"] - c["w"] / 2, c["x"] + c["w"] / 2
        y0, y1 = c["y"] - c["d"] / 2, c["y"] + c["d"] / 2
        u0, u1 = 0.0, 1.0
        dx, dy = bx - ax, by - ay
        for p_, q_ in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
            if p_ == 0:
                if q_ < 0:
                    return False
            else:
                r_ = q_ / p_
                if p_ < 0:
                    u0 = max(u0, r_)
                else:
                    u1 = min(u1, r_)
                if u0 > u1:
                    return False
        return True

    def smoke_mul(ax, ay, bx, by, thermal):
        """시선이 지나는 연막 구름들의 식별 거리 배율. 맨눈·광학 = 0(형성 중 0.5), 열상 = 인 연막 곡선."""
        m = 1.0
        for c in smokes:
            if not (c["t0"] <= t <= c["t0"] + c["form"] + c["dur"]):
                continue
            if not seg_hits_rect(ax, ay, bx, by, c):
                continue
            forming = t < c["t0"] + c["form"]
            if thermal:
                m *= 0.8 if forming else phos_thermal_mul(t - c["t0"] - c["form"], c["dur"])
            else:
                m *= 0.5 if forming else 0.0
            if m == 0.0:
                break
        return m

    sus_y = rng.gauss(0, SUSPECT_ERR_Y[terrain])
    xs_d = [f.x for f in dfn]
    sus_x = (min(xs_d) - SUSPECT_PAD_X, max(xs_d) + SUSPECT_PAD_X)
    mort = {"att": dict(MORTAR[att_side], left=MORTAR[att_side]["volleys"], next=5.0, sig=MORTAR_SIG0, aim=None),
            "def": dict(MORTAR[def_side], left=MORTAR[def_side]["volleys"], next=0.0, sig=MORTAR_SIG0, aim=None)} \
        if support in ("mortar", "smoke") else {}
    prep = ARTY_HE["E_CP" if (support == "arty_cp" and att_side == "E") else
                   att_side + "_H" if support == "arty_heavy" else att_side] \
        if support in ("arty", "arty_cp", "arty_heavy") else None          # 공격 준비사격: 돌격 전에 방어선에 일제 사격
    sm_cfg = ARTY_SMOKE[att_side] if support == "smoke" else None
    sm_next = 0.0
    seen_att = []                                       # 방어 측이 이번 틱에 본 공격 측 병사(박격포 관측)

    def posture(s):
        return ("stand" if s.moving else "prone") if is_att(s) else "prone"

    def exposure(s):
        return (1.0 if s.moving else T["exp_att_halt"]) if is_att(s) else T["exp_def"] * FORT_SA[lvl(s)]

    def conceal(s):
        return (T["conc_att"] if is_att(s) else T["conc_def"] * FORT_DET[lvl(s)]) * getattr(s, "hide", 1.0)

    def ident_man(tg, base, extra=1.0, frm=None, thermal=False):
        size = math.sqrt(0.45 * SIL_H[posture(tg)] * exposure(tg) / 8.3)
        r = base * size * conceal(tg) * extra
        if tg.moving:
            r *= 1.5
        if t - tg.fired_t < 5:
            r *= 2.0
        if frm is not None and smokes:
            r *= smoke_mul(frm[0], frm[1], tg.x, tg.y, thermal)
        return r

    def ident_veh(V, base, frm=None, thermal=False):
        expo = HULL_DOWN_EXP if V["hull_down"] else 1.0
        size = math.sqrt(V["w"] * V["h"] * expo / 8.3)
        conc = T["conc_def"] if V["role"] == "def" else T["conc_att"]
        r = base * size * conc
        if t - V["fired_t"] < 5:
            r *= 2.0
        if frm is not None and smokes:
            r *= smoke_mul(frm[0], frm[1], V["x"], V["y"], thermal)
        return r

    def fort_h(f, bx, by, table):
        """진지 안 방어 병사의 파편 노출 높이. 호 안 직격(FORT_DIRECT_R 안)은 3단계 미만이면 방호 없음."""
        if math.hypot(f.x - bx, f.y - by) < FORT_DIRECT_R and lvl(f) < 3:
            return SIL_H["prone"]
        return SIL_H["prone"] * table[lvl(f)]

    def vis_ok(ax, ay, bx, by):
        return abs(ay - by) <= LOS_CAP[terrain] + 1e-6 or terrain == "개활지"     # 숲·건물 깊이(앞뒤 간격)로 시야 제한

    if prep:                                                 # 준비사격(시계 시작 전, 관측 조정 사격)
        sig = prep["sig0"]
        for _v in range(prep["volleys"]):
            aim = (rng.uniform(*sus_x), sus_y)
            bias = (rng.gauss(0, sig), rng.gauss(0, sig))
            for _ in range(prep["tubes"]):
                bx = aim[0] + bias[0] + rng.gauss(0, prep["sigmin"])
                by = aim[1] + bias[1] + rng.gauss(0, prep["sigmin"])
                pool = [f for f in dfn if f.alive]
                for f in pool:
                    struct_hit(f, prep["shell"], math.hypot(f.x - bx, f.y - by))

                def _hit(f, fd, pool_=pool):
                    log["prep_frag"] = log.get("prep_frag", 0) + 1
                    frag_wound(f, rng, t, pool_, fd, pen_serious=False)

                def _st(f, df, st0):
                    f.add_stress(st0 * df, t)
                frag_burst(rng, bx, by, prep["shell"], pool,
                           lambda f, bx=bx, by=by: fort_h(f, bx, by, FORT_GROUND) if lvl(f) else SIL_H["prone"] * exposure(f),
                           _hit, _st)
            sig = max(prep["sigmin"], sig * prep["adj"])

    while t < TMAX:
        t += DT
        # ---- 탑승 접근: 차량이 하차 지점까지 (그동안 보병은 행동 불가, 차량이 격파되면 탄 분대 전원 전투 불능) ----
        if mounted:
            for V in veh_a:
                if V["alive"] and not V["immob"]:
                    V["y"] = max(START[terrain], V["y"] - MOUNTED_SPEED * DT)
            for m in att:
                R = getattr(m, "ride", None)
                if R is None:
                    continue
                if not R["alive"] and m.alive and m.state == "ok":
                    m.state = "serious" if rng.random() < .5 else "dead"     # 탑승 중 격파: 사상(시험 가정)
                    m.ride = None
                    log["mounted_cas"] = log.get("mounted_cas", 0) + 1
                elif R["y"] <= START[terrain] + 1 or R["immob"]:
                    m.ride = None                                            # 하차
                    m.y = R["y"]
            if any(getattr(m, "ride", None) for m in att):
                riding = True
            else:
                riding = False
                mounted = False
        else:
            riding = False
        # ---- 공격 측 보병 이동 ----
        if t - phase_t >= 10:
            phase_t, moving_team = t, 1 - moving_team
        for s in att:
            s.moving = False
            if getattr(s, "ride", None) is not None:
                continue
            if not s.effective or s.aiding or s.stage() >= 3:
                continue
            if s.team == moving_team and s.y > 40:
                s.moving = True
                s.y = max(40.0, s.y - 2.5 * (0.7 if s.stage() == 2 else 1.0) * DT)
        front = min((s.y for s in att if s.alive and getattr(s, "ride", None) is None), default=40.0)
        for V in veh_a:                                             # 차량은 보병과 같이, 시야 한계까지
            if V["alive"] and not V["immob"] and not riding:
                V["y"] = max(20.0, min(front, LOS_CAP[terrain] if terrain != "개활지" else front))
                if pre_smoke and not V.get("smoked") and V["y"] <= 300:
                    V["smoked"] = True
                    V["sm1"] = t + 75.0
        for m in att:
            dmin = min((math.hypot(V["x"] - m.x, V["y"] - m.y) for V in veh_a if V["alive"]), default=1e9)
            m.buff = next((mul for lim, mul in ARMOR_BUFF if dmin <= lim), 1.0)

        # ---- 박격포·포병 연막 ----
        if mort or sm_cfg:
            a_front = min((s.y for s in att if s.alive and getattr(s, "ride", None) is None), default=1e9)
            if sm_cfg and t >= sm_next and a_front > 100 and not riding or (sm_cfg and t >= sm_next and riding):
                # 방어선 앞(y=+40)에 선형 차장, 구름이 열상에 뚫리기 전에(지속의 60%) 다시 쏨
                n = max(1, math.ceil((sus_x[1] - sus_x[0] + 60) / sm_cfg["w"]))
                for k in range(n):
                    cx = sus_x[0] - 30 + (k + .5) * (sus_x[1] - sus_x[0] + 60) / n
                    smokes.append(dict(x=cx + rng.gauss(0, ARTY_SMOKE_SIG * .5), y=40 + rng.gauss(0, ARTY_SMOKE_SIG * .5),
                                       w=sm_cfg["w"], d=sm_cfg["d"], t0=t, form=sm_cfg["form"], dur=sm_cfg["dur"]))
                log["smoke_rds"] = log.get("smoke_rds", 0) + n
                sm_next = t + sm_cfg["form"] + sm_cfg["dur"] * sm_cfg["refire"]
            smokes[:] = [c for c in smokes if t <= c["t0"] + c["form"] + c["dur"]]
            for role, M in mort.items():
                if M["left"] <= 0 or t < M["next"]:
                    continue
                if role == "att":
                    if a_front < M.get("danger", MORTAR_DANGER_CLOSE):
                        continue
                    aim = (rng.uniform(*sus_x), sus_y)                  # 매복 의심 선(숲 가장자리·건물 줄)
                    tgts = dfn
                else:
                    vis_a = [f for f in seen_att if f.alive]
                    if not vis_a or a_front < MORTAR_DANGER_CLOSE:
                        continue
                    f0 = rng.choice(vis_a)
                    aim = (f0.x, f0.y)
                    tgts = att
                if M["aim"] is not None and math.hypot(aim[0] - M["aim"][0], aim[1] - M["aim"][1]) < 60:
                    M["sig"] = max(M.get("sigmin", MORTAR_SIG_MIN), M["sig"] * M.get("adj", MORTAR_ADJ))   # 같은 곳을 계속 쏘면 조정
                else:
                    M["sig"] = MORTAR_SIG0
                M["aim"] = aim
                M["left"] -= 1
                M["next"] = t + M["interval"]
                log["mortar_" + role] = log.get("mortar_" + role, 0) + M["tubes"]
                bias = (rng.gauss(0, M["sig"]), rng.gauss(0, M["sig"]))
                for _ in range(M["tubes"]):
                    bx = aim[0] + bias[0] + rng.gauss(0, M.get("sigmin", MORTAR_SIG_MIN))
                    by = aim[1] + bias[1] + rng.gauss(0, M.get("sigmin", MORTAR_SIG_MIN))
                    pool = [f for f in tgts if f.alive and getattr(f, "ride", None) is None]

                    def _st(f, df, st0, pool_=pool):
                        f.add_stress(st0 * df * (1.5 if exposure(f) >= 1.0 else 1.0) * (2 if t - f.quiet_since < 3 else 1), t)

                    def _hit(f, fd, pool_=pool):
                        log["mfrag_" + role] = log.get("mfrag_" + role, 0) + 1
                        frag_wound(f, rng, t, pool_, fd, pen_serious=False)
                    for f in pool:
                        struct_hit(f, M["shell"], math.hypot(f.x - bx, f.y - by))
                    frag_burst(rng, bx, by, M["shell"], pool,
                               lambda f, bx=bx, by=by: fort_h(f, bx, by, FORT_AIR) if (lvl(f) and not is_att(f)) else
                               SIL_H[posture(f)] * (exposure(f) + (1 - exposure(f)) * (COVER_SPALL.get(terrain, {}).get(M["shell"], 0.0) if exposure(f) < 1 else 0.0)),
                               _hit, _st)
        seen_att = []

        # ---- 보병 소화기 ----
        for s in att + dfn:
            if not s.effective or s.moving or s.aiding or s.stage() >= 4 or getattr(s, "ride", None) is not None:
                continue
            s.cool -= DT
            if s.cool > 0:
                continue
            ammo, rpm, burst, wsig, rmax = WEAPON[s.weapon]
            foes = dfn if is_att(s) else att
            if not is_att(s) and s.stress < 20:
                rmax = min(rmax, FIRE_DISCIPLINE[1] if burst > 1 else FIRE_DISCIPLINE[0])
            if any(a["who"] is s and a["ammo"] > 0 for a in (at_a if is_att(s) else at_d)) and \
                    any(V["alive"] and math.hypot(V["x"] - s.x, V["y"] - s.y) <= 1000 for V in (veh_d if is_att(s) else veh_a)):
                continue
            vis, blind = [], []
            for f in foes:
                if not f.alive or getattr(f, "ride", None) is not None:
                    continue
                d = math.hypot(f.x - s.x, f.y - s.y)
                if d > rmax:
                    continue
                if d <= ident_man(f, EYE_IDENT, frm=(s.x, s.y)):
                    vis.append((d + (40 if not f.effective else 0), d, f))
                    if not is_att(s):
                        seen_att.append(f)
                elif t - f.fired_t < BLIND_FIRE_WINDOW and (not smokes or smoke_mul(s.x, s.y, f.x, f.y, False) > 0):
                    blind.append((d, d, f))
            unseen = not vis
            pool = vis or blind
            if not pool:
                continue
            pool.sort(key=lambda z: z[0])
            _, d, tg = pool[0] if rng.random() < .6 else pool[rng.randrange(len(pool))]
            supp = s.stage() == 3
            s.cool = 60.0 / rpm * burst * (2.0 if supp else 1.0) * rng.uniform(.8, 1.2)
            s.fired_t = t
            long_mg = s.weapon in ("PKM", "M249", "RPK-74") and d > MG_SWEEP_FROM
            wm = wsig * (1 + (d - MG_SWEEP_FROM) / MG_SWEEP_FROM) if long_mg else wsig
            ae = aim_err(s.skill) * .7 * (2.0 if supp else 1.15 if s.stage() == 2 else 1.0) * (2.0 if unseen else 1.0)
            h_full = SIL_H[posture(tg)] * exposure(tg) * (.5 if tg.stage() == 3 else 1.0)
            rf = range_factor(d)
            for b in range(burst):
                sig = d / 1000 * math.hypot(wm + .2 * b, ae)
                dx, dy = rng.gauss(0, sig), rng.gauss(0, sig)
                log["shots"] += 1
                hit = abs(dx) <= .225 and abs(dy) <= h_full / 2 and tg.alive
                covered = (not hit and abs(dx) <= .225 and abs(dy) <= SIL_H[posture(tg)] / 2
                           and exposure(tg) < 1 and max(T["cover_ke"], FORT_KE[lvl(tg)]) > pen_at(ammo, d))
                for f in foes:
                    if not f.alive or abs(f.y - tg.y) > 10 or (f is tg and hit):
                        continue
                    dd = math.hypot(abs(f.x - (tg.x + dx)), max(0.0, abs(dy) - SIL_H[posture(f)] / 2))
                    add = near_add(dd) * rf
                    if f is tg and covered:
                        add = max(add, 6 * rf)
                    if add:
                        f.add_stress(add * (2 if t - f.quiet_since < 3 else 1), t)
                if hit:
                    log["hits"] += 1
                    wound(tg, ammo, d, rng, t, foes, posture(tg))
                    if not tg.alive:
                        break

        # ---- 차량 ----
        for V in veh_a + veh_d:
            if not V["alive"] or V["fire_mul"] <= 0 or t < V["cool"] or t < V["guiding_until"]:
                continue
            if V.get("sm1", -1) >= t:
                continue
            mine_att = V["role"] == "att"
            foes_v = veh_d if mine_att else veh_a
            foes_m = dfn if mine_att else att
            side = att_side if mine_att else def_side
            obs = 3000 * sensor_mul[side]
            # 1) 적 차량
            seen_v = [(math.hypot(U["x"] - V["x"], U["y"] - V["y"]), U) for U in foes_v if U["alive"]
                      and vis_ok(V["x"], V["y"], U["x"], U["y"])]
            thermal = VEH_SENSOR[side] == "열상"
            seen_v = [(d, U) for d, U in seen_v if d <= ident_veh(U, obs * 1.6, frm=(V["x"], V["y"]), thermal=thermal)]   # 차량은 사람보다 큼(크기 식에 이미) — 광학 배율
            fired = False
            if seen_v:
                seen_v.sort(key=lambda z: (0 if z[1]["kind"] == "tank" else 1, z[0]))
                for d, U in seen_v:
                    phi, dx = bearing(U, V["x"], V["y"])
                    # ATGM
                    A = V.get("atgm")
                    ac_no = U["kind"] == "tank" or lin_ke(V["ap"], d) < min(U["arm"]["tf"][0], U["arm"]["hf"][0]) * .9 or d > 2000
                    if A and V["m_ready"] > 0 and A["minr"] <= d <= A["rng"] and ac_no:   # 기관포로 안 되는 표적에 ATGM
                        V["m_ready"] -= 1; V["m_ammo"] -= 1
                        if V["m_ready"] == 0 and V["m_ammo"] > 0:
                            V["m_reload"] = t + A["reload"]
                        fl = d / A["v"]
                        V["guiding_until"] = t + fl
                        V["fired_t"] = t
                        log["atgm"] = log.get("atgm", 0) + 1
                        p = A["p"] / crew_aim_mul(skill_a if mine_att else skill_d) ** .3
                        w, h = face_area(U, phi)
                        if rng.random() < min(.95, p) * min(1.0, (w * h) / 4.0):
                            resolve(U, dict(kind="ATGM", pen=A["ce"], hp=A["hp"]), phi, dx, 0.0, rng, log)
                        fired = True
                        break
                    if V["kind"] == "tank" and V["gun_mul"] < 9:
                        rnd = dict(kind="KE", pen=lin_ke(V["ap"], d), hp=V["ap"]["hp"]) if U["kind"] == "tank" else \
                            dict(kind="HEAT", pen=V["heat"]["ce"], hp=V["heat"]["hp"])
                        V["cool"] = t + V["reload"] * rng.uniform(.9, 1.2) / V["fire_mul"]
                        V["fired_t"] = t
                        sig = d / 1000 * math.hypot(.3, .5 * crew_aim_mul(skill_a if mine_att else skill_d)) * V["gun_mul"]
                        w, h = face_area(U, phi)
                        log["tank_gun"] = log.get("tank_gun", 0) + 1
                        if rng.random() < p_rect(w, h, sig):
                            resolve(U, rnd, phi, dx, 0.0, rng, log)
                        fired = True
                        break
                    if V["kind"] == "ifv" and d <= 2000:
                        ke = lin_ke(V["ap"], d)
                        if ke * interp(KE_ANGLE, 0) < min(U["arm"]["tf"][0], U["arm"]["hf"][0]) * .9:
                            continue                                    # 기관포로 못 뚫는 차량은 건너뜀
                        V["cool"] = t + 4.0 * rng.uniform(.8, 1.2)
                        V["fired_t"] = t
                        sig = d / 1000 * math.hypot(.5, crew_aim_mul(skill_a if mine_att else skill_d))
                        w, h = face_area(U, phi)
                        for _ in range(3):
                            if rng.random() < p_rect(w, h, sig):
                                resolve(U, dict(kind="AC", pen=ke, hp=V["ap"]["hp"]), phi, dx, 0.0, rng, log)
                        fired = True
                        break
            if V.get("atgm") and V["m_ready"] == 0 and V["m_ammo"] > 0 and t >= V["m_reload"]:
                V["m_ready"] = 1
            if fired:
                continue
            # 2) 보병: 고폭(파편 수 방식, 엄폐물 면 조준)
            cand = []
            for f in foes_m:
                if not f.alive or getattr(f, "ride", None) is not None or not vis_ok(V["x"], V["y"], f.x, f.y):
                    continue
                d = math.hypot(f.x - V["x"], f.y - V["y"])
                sm_ok = (not smokes) or smoke_mul(V["x"], V["y"], f.x, f.y, thermal) > 0
                if d <= ident_man(f, obs, crew_obs_mul(skill_a if mine_att else skill_d), frm=(V["x"], V["y"]), thermal=thermal) \
                        or (t - f.fired_t < 8 and sm_ok):
                    cand.append((d, f))
            ok = [c for c in cand if c[1].effective]
            cand = ok or cand
            if not cand:
                V["cool"] = t + 1.0
                continue
            atm = [c for c in cand if any(a["who"] is c[1] and t - a.get("shot_t", -99) < 15 for a in (at_d if mine_att else at_a))]
            d, tg = min(atm or cand, key=lambda z: z[0])
            if V["kind"] == "tank" and V["gun_mul"] < 9 and lvl(tg) >= 3:
                shell, n, iv = (V["he"] if V["he"] in ("HEP", "HEAT-MP") else "HEAT"), 1, V["reload"] * 1.2   # 진지·벙커: 관통탄두(HEAT·HEAT-MP·HEP)
            elif V["kind"] == "tank" and V["he_left"] > 0 and V["gun_mul"] < 9:
                shell, n, iv = V["he"], 1, V["reload"] * 1.2
                V["he_left"] -= 1
            elif V["kind"] == "ifv":
                shell, n, iv = V["he"], 3, 4.0
            else:
                V["cool"] = t + 3.0
                continue
            V["cool"] = t + iv * rng.uniform(.8, 1.2) / V["fire_mul"]
            V["fired_t"] = t
            log["he_" + V["role"]] = log.get("he_" + V["role"], 0) + n
            ax, ay = tg.x, tg.y
            covered_t = exposure(tg) < 1.0
            if covered_t:
                ay = tg.y + rng.uniform(*COVER_AIM_OFFSET.get(terrain, (0.5, 1.0))) * (1 if V["y"] > tg.y else -1)
            expo = 1.5 if exposure(tg) >= 1.0 else 1.0
            sp = COVER_SPALL.get(terrain, {}).get(shell, 0.0) if covered_t else 0.0
            for _ in range(n):
                sig = d / 1000 * math.hypot(.5 if V["kind"] == "ifv" else .3, crew_aim_mul(skill_a if mine_att else skill_d))
                bx, by = ax + rng.gauss(0, sig), ay + rng.gauss(0, sig)

                def _st(f, df, st0):
                    f.add_stress(st0 * df * expo * (2 if t - f.quiet_since < 3 else 1), t)

                def _hit(f, fd):
                    log["frag"] = log.get("frag", 0) + 1
                    frag_wound(f, rng, t, foes_m, fd, pen_serious=False)
                if not mine_att:
                    pass
                elif lvl(tg) >= 3:
                    dd = math.hypot(tg.x - bx, tg.y - by)
                    struct_hit(tg, shell, dd)
                    key = (shell if shell in ("HEAT", "HEAT-MP", "HEP") else None, lvl(tg))
                    if dd < 1.0 and key in DIRECT_INSIDE and tg.alive and rng.random() < DIRECT_INSIDE[key]:
                        log_s["inside"] = log_s.get("inside", 0) + 1
                        frag_wound(tg, rng, t, foes_m, 20 if key[0] == "HEP" else 30, pen_serious=(key[0] != "HEP"))
                    if dd < 1.0:
                        tg.add_stress(20, t)
                frag_burst(rng, bx, by, shell, [f for f in foes_m if f.alive and getattr(f, "ride", None) is None],
                           lambda f, bx=bx, by=by: fort_h(f, bx, by, FORT_GROUND) if (lvl(f) and not is_att(f)) else
                           SIL_H[posture(f)] * (exposure(f) + (1 - exposure(f)) * sp), _hit, _st)

        # ---- 보병 대전차 ----
        for ats, my_side, foes_v in ((at_a, att_side, veh_d), (at_d, def_side, veh_a)):
            for a in ats:
                w = a["who"]
                if a["ammo"] <= 0 or t < a["next"] or not w.effective or w.aiding or w.stage() >= 4:
                    a["prog"] = max(0.0, a["prog"] - DT / 2)
                    continue
                live = []
                for U in foes_v:
                    if not U["alive"] or U.get("sm1", -1) >= t or not vis_ok(w.x, w.y, U["x"], U["y"]):
                        continue
                    d = math.hypot(U["x"] - w.x, U["y"] - w.y)
                    if d > a["rng"] or d < a.get("minr", 65 if a.get("guided") else 0) or d > ident_veh(U, EYE_IDENT * 1.2, frm=(w.x, w.y)):
                        continue
                    phi, dx = bearing(U, w.x, w.y)
                    alpha = math.degrees(math.atan2(a["elev"], d)) if a["elev"] else 0.0
                    r7 = random.Random(7)
                    pp = sum(1 for _ in range(30) if (lambda z: a["pen"] * (heat_angle_mul(z[1])) >= z[2][1])(roll_zone(U, phi, alpha, r7))) / 30
                    if U["kind"] == "tank" and pp < AT_MIN_PEN_P:
                        continue
                    live.append((0 if (U["kind"] == "tank" and pp >= .5) else 1, d, U, phi, dx, alpha))
                if not live:
                    a["prog"] = max(0.0, a["prog"] - DT / 2)
                    continue
                live.sort(key=lambda z: (z[0], z[1]))
                _, d, U, phi, dx, alpha = live[0]
                a["prog"] = min(1.0, a["prog"] + DT / (a["aim"] * at_skill_sig(w.skill)) * (.5 if w.stage() == 3 else 1.0))
                urgent = w.stage() >= 2 or U.get("tgt") is w
                if a["prog"] < 1.0 and not (urgent and a["prog"] >= AT_URGENT_PROG):
                    continue
                bs = (w.skill + w.skill) / 2                               # 사격·정신력 평균(시뮬은 같은 값)
                if rng.random() < min(.95, AT_BALK[w.stage()] * balk_skill(bs)):
                    a["next"] = t + rng.uniform(*AT_BALK_DELAY)
                    a["prog"] *= .5
                    log["balk"] = log.get("balk", 0) + 1
                    continue
                under = t - w.last_ev < AT_UNDER_FIRE_WIN
                aim_mul = aim_penalty(a["prog"])
                a["prog"] = 0.0
                a["ammo"] -= 1
                a["next"] = t + max(a["reload"], 1.0)
                a["shot_t"] = t
                w.fired_t = t
                if getattr(w, "hide", 1.0) < 1.0:
                    w.hide = 1.0
                log["at_shots"] = log.get("at_shots", 0) + 1
                fw, fh = face_area(U, phi)
                if a.get("guided"):
                    p = .75 * (1 - .3 * (w.stage() >= 2)) * (.5 if w.stage() == 3 else 1.0) / (1 + .25 * (aim_mul - 1))
                    p *= AT_COMBAT_GUIDED * (AT_UNDER_FIRE_GUIDED if under else 1.0)
                    p *= min(1.0, fw * fh / 4.0)
                else:
                    frac = d / a["rng"]
                    sig = 1.35 * frac * at_skill_sig(w.skill) * (1 + frac * frac) / 2 * \
                        (2.0 if w.stage() == 3 else 1.15 if w.stage() == 2 else 1.0) * aim_mul * AT_COMBAT_SIG * (AT_UNDER_FIRE_SIG if under else 1.0)
                    lead = (0.0 if U["hull_down"] or U["immob"] else 3.0) * d / a["vel"] * at_skill_lead(w.skill)
                    p = p_rect(fw, fh, math.hypot(sig, lead))
                if rng.random() < p:
                    log["at_hits"] = log.get("at_hits", 0) + 1
                    resolve(U, dict(kind="ATGM" if a.get("guided") else "HEAT", pen=a["pen"], hp=a["hp"], src="inf"), phi, dx, alpha, rng, log)
                    if not U["alive"]:
                        for m in (dfn if U["role"] == "def" else att):
                            if m.alive:
                                m.add_stress(10, t)

        # ---- 출혈·응급처치·회복 ----
        for side in (att, dfn):
            for s in side:
                if s.state == "serious" and s.bleed:
                    s.dmg += BLEED_PER_S * DT
                    if s.dmg >= DEAD_AT:
                        s.state = "dead"
                        for m in side:
                            if m.alive and m is not s:
                                m.add_stress(20, t)
                if s.state == "serious" and s.bleed and s.aid_by is None:
                    hs = [m for m in side if m.effective and m.aiding is None and m.stage() <= 2]
                    if hs:
                        h = min(hs, key=lambda m: math.hypot(m.x - s.x, m.y - s.y))
                        h.aiding, s.aid_by, h.aid_left = s, h, first_aid_time(h.skill)
            for h in side:
                if h.aiding is not None:
                    p = h.aiding
                    if not h.effective or not p.alive:
                        p.aid_by = None; h.aiding = None
                        continue
                    h.aid_left -= DT / (1.5 if t - h.last_ev < 3 else 1.0)
                    if h.aid_left <= 0:
                        p.bleed = False; p.aid_by = None; h.aiding = None
        for s in att + dfn:
            if s.alive and t - s.last_ev >= 5 and s.stress > 40:
                s.stress = max(40.0, s.stress - decay_rate(s.stress) / 60 * DT * .5)
            if t - s.last_ev > 30:
                s.quiet_since = t

        # ---- 종료 ----
        if riding:
            progress_t = t
        a_fit = [s for s in att if s.effective]
        d_fit = [s for s in dfn if s.effective]
        a_close = [s for s in a_fit if s.y <= 40 and s.stage() < 4]
        if a_fit:
            fr = min(s.y for s in a_fit)
            if fr < best_front - 1:
                best_front, progress_t = fr, t
        if not d_fit or (len(a_close) >= 6 and len(a_close) >= 2 * len(d_fit)):
            return "공격 성공", t, att, dfn, veh_a, veh_d, log
        if len(a_fit) <= max(4, len(att) // 3):
            return "공격 실패", t, att, dfn, veh_a, veh_d, log
        if t - progress_t > 150:
            return "공격 돈좌", t, att, dfn, veh_a, veh_d, log
    return "시간 초과", t, att, dfn, veh_a, veh_d, log


def summary(label, N, **kw):
    rng = random.Random(21)
    random.seed(21)                                           # new_veh 등 전역 random도 고정(2026-12-13 재현성)
    res, ca, cd, tt = {}, 0.0, 0.0, 0.0
    la = ld = 0.0
    ats = ath = atgm = 0
    na = nd = 0
    col = ins = 0
    for _ in range(N):
        r, t, att, dfn, va, vd, log = run(rng, **kw)
        res[r] = res.get(r, 0) + 1
        ca += sum(not s.effective for s in att) / len(att)
        cd += sum(not s.effective for s in dfn) / len(dfn)
        la += sum(not v["alive"] for v in va); ld += sum(not v["alive"] for v in vd)
        na, nd = len(va), len(vd)
        tt += t
        ats += log.get("at_shots", 0); ath += log.get("at_hits", 0); atgm += log.get("atgm", 0)
        col += log.get("collapse", 0); ins += log.get("inside", 0)
    succ = res.get("공격 성공", 0) / N * 100
    print(f"| {label} | {succ:.0f}% | {ca/N*100:.0f}% | {cd/N*100:.0f}% | {la/N:.2f} / {na} | {ld/N:.2f} / {nd} | "
          f"{ats/N:.1f} ({ath/max(1,ats)*100:.0f}%) | {atgm/N:.1f} | {tt/N:.0f}s |" + (f" {col/N:.1f} | {ins/N:.1f} |" if kw.get("fort") else ""))


TANK_NAME = {"E": "T-80B", "W": "M1A1"}

if __name__ == "__main__" and "fortfire" in sys.argv:          # 진지 파괴 수단 시험(2026-12-13)
    N = int(sys.argv[1]) if sys.argv[1].isdigit() else 100
    terrs = [a for a in sys.argv if a in ("개활지", "숲", "시가지")] or ["개활지", "숲", "시가지"]
    print("| 조건 | 공격 성공 | 공격 측 보병 전투 불능 | 방어 측 보병 전투 불능 | 공격 차량 손실 | 방어 차량 손실 | 보병 대전차 발사 (명중) | 차량 ATGM 발사 | 평균 시간 | 진지 붕괴 | 직사 관통 부상 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    FN = {3: "엄개호", 4: "벙커", "mix": "혼합(기관총 벙커 + 엄개)", "mix2": "혼합(기관총 벙커 + 개인호)"}
    FORT_LEVELS = ("mix", "mix2") if "mix" in sys.argv else (3, 4)
    for terr in terrs:
        for side, lab, tanks in ((("W", "미군 → 소련", ("M1A1",)),) if "m1a1" in sys.argv else
                                 (("E", "소련 → 미군", ("T-72A",)), ("W", "미군 → 소련", ("IPM1", "M1A1")))):
            for tn in tanks:
                TANK_NAME[side] = tn
                for fl in FORT_LEVELS:
                    sups = (("none", "지원 없음"), ("arty", "152mm 고폭"), ("arty_cp", "152mm 콘크리트 관통"), ("arty_heavy", "203mm 중포병")) if side == "E" else \
                           (("none", "지원 없음"), ("arty", "155mm 고폭"), ("arty_heavy", "203mm 중포병"))
                    for sp, sl in sups:
                        summary(f"{terr} · {lab}({tn} ×3) · 방어 {fl} {FN[fl]} · {sl}", N, terrain=terr, att_side=side, att_tank=3, fort=fl, support=sp)
    sys.exit()

if __name__ == "__main__" and "fort" in sys.argv:              # 진지 단계 시험(2026-12-13)
    TANK_NAME.update(E="T-72A", W="IPM1")                       # FOB 1단계 전차 기준
    N = int(sys.argv[1]) if sys.argv[1].isdigit() else 100
    terrs = [a for a in sys.argv if a in ("개활지", "숲", "시가지")] or ["개활지", "숲", "시가지"]
    print("| 조건 | 공격 성공 | 공격 측 보병 전투 불능 | 방어 측 보병 전투 불능 | 공격 차량 손실 | 방어 차량 손실 | 보병 대전차 발사 (명중) | 차량 ATGM 발사 | 평균 시간 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    FN = {0: "무방비", 1: "급조호", 2: "개인호", 3: "엄개호", 4: "벙커"}
    for terr in terrs:
        for side, lab in (("E", "소련 → 미군"), ("W", "미군 → 소련")):
            for tk in (3, 0):
                for fl in ((0, 1, 2, 3, 4) if tk else (0, 2, 3)):
                    summary(f"{terr} · {lab} {'+ 전차 3' if tk else '(전차 없음)'} · 방어 {fl} {FN[fl]}", N,
                            terrain=terr, att_side=side, att_tank=tk, fort=fl)
    sys.exit()

if __name__ == "__main__":
    if "tier1" in sys.argv:                                   # FOB 1단계 전차(T-72A(1983) / IPM1)
        TANK_NAME.update(E="T-72A", W="IPM1")
    N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 100
    if "support" in sys.argv:
        sides = [a for a in sys.argv if a in ("E", "W")] or ["E", "W"]
        print("| 조건 | 공격 성공 | 공격 측 보병 전투 불능 | 방어 측 보병 전투 불능 | 공격 차량 손실 | 방어 차량 손실 | 보병 대전차 발사 (명중) | 차량 ATGM 발사 | 평균 시간 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for terr in ("개활지", "숲", "시가지"):
            for side in sides:
                lab = "소련 BMP 소대 → 미군 브래들리 소대" if side == "E" else "미군 브래들리 소대 → 소련 BMP 소대"
                for tk in (0, 3):
                    tl = " + 전차 3" if tk else ""
                    for sup, sl in (("none", "지원 없음"), ("mortar", "양측 박격포"), ("smoke", "양측 박격포 + 공격 측 포병 연막")):
                        summary(f"{terr} · {lab}{tl} — {sl}", N, terrain=terr, att_side=side, att_tank=tk, support=sup)
        sys.exit()
    print("| 조건 | 공격 성공 | 공격 측 보병 전투 불능 | 방어 측 보병 전투 불능 | 공격 차량 손실 | 방어 차량 손실 | 보병 대전차 발사 (명중) | 차량 ATGM 발사 | 평균 시간 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for terr in ("개활지", "숲", "시가지"):
        for side, lab in (("E", "소련 BMP 소대 → 미군 브래들리 소대"), ("W", "미군 브래들리 소대 → 소련 BMP 소대")):
            summary(f"{terr} · {lab}", N, terrain=terr, att_side=side)
            summary(f"{terr} · {lab} + 공격 전차 3대", N, terrain=terr, att_side=side, att_tank=3)
            ex = ("메티스", "메티스") if side == "W" else ()
            if ex:
                summary(f"{terr} · {lab} + 공격 전차 3대, 방어 메티스 2", N, terrain=terr, att_side=side, att_tank=3, def_extra=ex)
                summary(f"{terr} · {lab} + 공격 전차 3대, 방어 SPG-9 2", N, terrain=terr, att_side=side, att_tank=3, def_extra=("SPG-9", "SPG-9"))
            if terr != "개활지":
                summary(f"{terr} · {lab} + 공격 전차 3대, 측면 매복", N, terrain=terr, att_side=side, att_tank=3, flank=True,
                        def_extra=ex, elev=(terr == "시가지"))
