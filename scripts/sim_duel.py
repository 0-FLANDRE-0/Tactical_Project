#!/usr/bin/env python3
"""1:1 전차 교전 중간 통합 시험 (게임 설계 검토용, 게임 코드 아님).

2026-12-10까지 정한 규칙을 한 번에 묶어 본다:
  관측(식별 3단계·채널 거리·노출) → 조준(협동 인계·흔들림) → 명중·띠·관통(sim_frontal_bands)
  → HP·내부 피해(sim_internal_damage: 부상 점수·모듈 점수·탄약고) → 스트레스(증가·단계 효과·공황 발작)
  → 사격 판단(무의미 사격 허용 발수)·장전(장전 곡선, 자동장전기).
정본: GROUND_OBSERVATION.md, MODULE_CREW_AMMO_INCIDENTS.md(§4-A, §5-A, §8), INTERNAL_DAMAGE_LAYOUT.md, TWO_STAGE_HIT.md.

시험용 가정(정본에 없음 — 결과 해석 시 주의):
- 관측 단계 완료 시간 t = T0 × (0.5 + 1.5 × (거리/단계거리)²) ÷ 관측 속도, T0 탐지 4s·분류 3s·식별 4s. 단계 거리 밖이면 불가.
- 사격은 '분류' 이상이면 가능. '탐지'만 된 표적(밤의 포구 화염 등)은 σ ×1.5로 사격 가능. 약점 조준·사격 판단은 '식별' 때만.
- 첫 조준 3.0s, 이후 재조준 1.5s(표적 인계·사격통제·선회 배율 적용). 비행시간 생략(즉시 착탄). 수동 장전 5.98s, 자동장전 7.1s.
- 정면 2km 교전, 서로 정면을 향함, 내부 피해는 차체 전면/포탑 전면만.\n- 매복: 반차폐 + 엔진 정지(상대 열상 ×0.8). 이동: 개활지 노출, 분류하거나 사격을 받으면 2초 뒤 정지 후 사격(이동 사격 없음), 이동 중 관측 품질 ×0.5, 상대 탐지 거리 ×1.3·탐지 속도 ×2.
실행: python3 scripts/sim_duel.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402
import sim_side_hits as SH  # noqa: E402

PTS = [0, 15, 30, 45, 60, 75, 90, 100]


def curve(v, ys):
    for i in range(len(PTS) - 1):
        if PTS[i] <= v <= PTS[i + 1]:
            t = (v - PTS[i]) / (PTS[i + 1] - PTS[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


OBS_SPEED = [.70, .80, .90, 1.0, 1.10, 1.20, 1.40, 1.55]
OBS_RANGE = [.85, .90, .95, 1.0, 1.04, 1.08, 1.15, 1.20]
LOAD_T = [1.25, 1.18, 1.10, 1.0, .95, .90, .83, .78]
HANDOFF = [1.20, 1.12, 1.05, 1.0, .95, .90, .80, .75]
COOP_STRESS = [1.0, 1.0, .97, .94, .91, .88, .82, .78]
MIND_INC = [1.35, 1.25, 1.12, 1.0, .90, .80, .62, .50]
WASTE_ALLOW = {"신병": 4, "일반": 3, "숙련": 2, "전문": 1, "베테랑": 1, "정예": 0, "최정예": 0}
GRADE_V = {"신병": 8, "일반": 23, "숙련": 38, "전문": 53, "베테랑": 68, "정예": 83, "최정예": 95}

# 채널: (식별, 분류, 탐지 상한)
CH = {"주간광학포수": (3000, 5000, 10000), "주간광학전차장": (2500, 4200, 10000),
      "열상1": (2000, 3300, 4000), "미광증폭": (800, 1300, 1500), "능동적외선": (800, 1000, 1000),
      "열상소련": (1600, 2600, 3000),
      "야간맨눈": (250, 420, 800)}

TANKS = {
    "M1A1 HA": dict(round="M829A1", fam="에이브럼스", auto=False, ap=25, night=("열상1", "야간맨눈"), fcs=5, stab="독립", trav=40),
    "T-80U (1989)": dict(round="3BM42", fam="소련 자동장전", auto=True, ap=21, night=("열상소련", "미광증폭"), fcs=4, stab="독립", trav=24),
    "Leopard 2A4 C": dict(round="DM33A1", fam="레오파르트 2", auto=False, ap=26, night=("열상1", "야간맨눈"), fcs=5, stab="독립", trav=40),
    "T-72B (1989)": dict(round="3BM42", fam="소련 자동장전", auto=True, ap=20, night=("미광증폭", "능동적외선"), fcs=3, stab="2축", trav=24),
}
# 전차포 조준 (GUN_LAYING_FCS.md, 2026-12-10 확정): 사통 단계 → (m/km, 표적 이동 배율, 조준 정착 s, 짧은 정지 정착 s)
FCS_GEN = {1: (.40, 1.6, 4.0, 2.5), 2: (.32, 1.4, 3.0, 1.8), 3: (.28, 1.3, 2.5, 1.5), 4: (.25, 1.15, 2.0, 1.2), 5: (.22, 1.05, 1.5, .8)}
STAB_M = {"없음": 3.5, "2축": 2.3, "독립": 1.6}
MOVE_SKILL = [1.30, 1.20, 1.10, 1.0, .92, .85, .75, .70]
USE_FCS = True
DMG_MUL = next((float(a.split('=')[1]) for a in __import__('sys').argv if a.startswith('dmg=')), 1.0)  # TTK 시험(2026-12-15): 관통·근접 피해 배율
PEN_ONLY = 'penonly' in __import__('sys').argv  # 배율을 관통 피해에만(비관통 근접 피해는 그대로)
CRIT_EXTRA = next((float(a.split('=')[1]) for a in __import__('sys').argv if a.startswith('crit=')), 0.0)  # TTK 시험: 관통 1발당 추가 격파(치명) 확률
MBT_OVERPEN_FLOOR = 0.65  # 2026-12-10 확정: 전차 표적 과관통 HP 배율 하한 (APFSDS_DAMAGE_CURVES.md)
# 2026-12-10 사용자: 날탄 = A안(무력화 효과 강화) + 3안(과관통 감쇄 시작 늦추기) 시험
CURVE_STRETCH = .6   # 3안: 곡선 정점 뒤 r' = 정점 + (r − 정점) × 0.6 (1.0이면 기존)
CURVE_PEAK = {"120": .142857, "125": .18, "105": .12}
A_MODE = True        # A안: 중상 0.50, 포수 중상 시 전차장 인계, 중상 2명 이상·주포 기능상실이면 교전 이탈
INJ_EFF_A = {"정상": 1.0, "경상": .85, "중상": .50}
TAKEOVER_T = 4.0     # 전차장이 포수석을 넘겨받는 시간(1회)
CMDR_GUN = .85       # 전차장이 대신 쏠 때 정밀·속도 배율
# 교전 이탈 행동 (MODULE_CREW_AMMO_INCIDENTS "교전 이탈", 2026-12-10): 엄폐물로 후진, 명중 예상 시 짧은 정지 응사
RETREAT_SIM = False  # False면 이탈 = 즉시 패배로 셈(이전 시험과 같음)
COVER_T = 10.0       # 엄폐물 도달까지 후진 시간(시험값)
RETREAT_THR = [.30, .30, .20, .10, 0.0]  # 스트레스 단계 0~4별 응사 기준 예상 명중률
# 연막 (SMOKE_OBSCURANTS.md, 2026-12-10): 이탈 후진 시작 시 자동 1회 일제. (종류, 형성 s)
SMOKE_ON = False
SMOKE = {"M1A1 HA": ("적외선", 2.0), "Leopard 2A4 C": ("일반", 2.0), "T-72B (1989)": ("일반", 10.0), "T-80U (1989)": ("일반", 10.0)}
RANGE_ERR = {"신병": .15, "일반": .12, "숙련": .10, "전문": .08, "베테랑": .07, "정예": .06, "최정예": .05}
MUZZLE_V = {"M829A1": 1575, "DM33A1": 1650, "3BM42": 1700}


def smoke_between(a, b, t):
    """a와 b 사이에 형성된 연막이 있으면 그 종류(둘 중 하나가 친 것)."""
    for x in (a, b):
        st = getattr(x, "smoke_t", None)
        if st is not None and t >= st + SMOKE[x.name][1]:
            return SMOKE[x.name][0]
    return None


def can_see_through(sh, kind):
    return kind == "일반" and sh.d["night"][0].startswith("열상")


def calc_sigma(sh, tg, t):
    g_eff = sh.eff("포수", "prec")
    if USE_FCS:
        fbase, lead, _, _ = FCS_GEN[sh.d["fcs"]]
        mk = curve(sh.v, MOVE_SKILL)
        sig = sh.dist / 1000 * fbase / g_eff
        if sh.moving:
            sig *= 1 + (STAB_M[sh.d["stab"]] - 1) * mk
        if tg.moving:
            sig *= 1 + (lead - 1) * (1 + (mk - 1) * (.5 if sh.d["fcs"] >= 4 else 1.0))
    else:
        sig = .5 / g_eff
    sig *= MOD_SIGMA[sh.mstate("주포/약실")] * FCS_S[sh.mstate("사격통제")] * sh.shake(t)
    if sh.stage < 2:
        sig *= 1.5
    if SMOKE_ON and smoke_between(sh, tg, t):  # 레이저 거리측정 불가 → 목측 세로 오차 (등방 σ로 근사: 절반 반영)
        v = MUZZLE_V[sh.d["round"]]
        sv = RANGE_ERR[sh.grade] * sh.dist * 9.81 * sh.dist / v ** 2
        sig = math.sqrt(sig ** 2 + .5 * sv ** 2)
    return min(sig, .5 * 3.33)


def est_phit(sh, tg, t):
    """정지 사격 가정 예상 명중률(구역 확률 합)."""
    mv, sh.moving = sh.moving, False
    sig = calc_sigma(sh, tg, t)
    sh.moving = mv
    if getattr(tg, "phi", 0) != 0:
        return sum(z[1] for z in SH.side_zones(tg.name, sig, tg.phi, tg.phit))
    P = S.ROUNDS[sh.d["round"]][0]
    return sum(z[1] for z in S.zones(tg.name, sig, 0 if tg.cover == "open" else "half", next(iter(S.SKILL)), P))


def retreat_stage(tk):
    if I.inj_state(tk.inj.get("전차장", 0)) == "중상":
        return max(stress_stage(tk.stress[m]) for m in tk.crew)
    return stress_stage(tk.stress["전차장"])
I.ROUND_CLASS.setdefault("3BM42", "APFSDS-W")
TRAV_SPD = {"정상": 1, "경미": .85, "중간": .65, "심각": .40, "기능상실": .10}
STRIKE_K = .9  # 강타 계수(전차포 APFSDS 시험 공통)


def stress_stage(x):
    return 4 if x >= 80 else 3 if x >= 60 else 2 if x >= 40 else 1 if x >= 20 else 0


STAGE_SPEED = [1.0, 1.05, .90, .78, .60]
STAGE_PREC = [1.0, .97, .90, .78, .60]
INJ_EFF = {"정상": 1.0, "경상": .85, "중상": .65}
MOD_SIGMA = {"정상": 1, "경미": 1.10, "중간": 1.25, "심각": 1.50, "기능상실": 99}
FCS_T = {"정상": 1, "경미": 1.15, "중간": 1.35, "심각": 1.70, "기능상실": 2.0}
FCS_S = {"정상": 1, "경미": 1.05, "중간": 1.15, "심각": 1.30, "기능상실": 1.6}
TRAV = {"정상": 1, "경미": 1 / .85, "중간": 1 / .65, "심각": 1 / .40, "기능상실": 10}
AL_T = {"정상": 1, "경미": 1.15, "중간": 1.40, "심각": 2.0, "기능상실": 4.0}
OBS_M = {"정상": 1, "경미": .9, "중간": .75, "심각": .5, "기능상실": .25}


class Tank:
    def __init__(self, name, grade, cover, night):
        self.name, self.d = name, TANKS[name]
        self.grade, self.v = grade, GRADE_V[grade]
        self.cover, self.night = cover, night
        self.crew = I.CREWS[I.FAMILY[self.d["fam"]]["crew"]]
        self.hp = S.TARGETS[name]["hp"]
        self.ap = self.d["ap"]
        self.stress = {m: 0.0 for m in self.crew}
        self.inj = {}
        self.mods = {}
        self.dead = None
        self.fire_t = None
        self.fire_tries = 0
        self.stage = 0          # 0 없음, 1 탐지, 2 분류, 3 식별 (상대에 대한 인식)
        self.prog = 0.0
        self.ready_t = 0.0      # 다음 행동 가능 시각
        self.aimed_once = False
        self.loaded = True
        self.shake_peak, self.shake_t = 1.0, -99
        self.panic_until = -1
        self.waste = 0
        self.hold = False
        self.shots = 0
        self.flash_t = -99
        self.era_cov = None
        self.aim_start = None
        self.moving = False      # 이동 중(분류 후 2초 정지하고 사격)
        self.halt_at = None
        self.engine_off = False  # 매복: 엔진 정지(열상 거리 ×0.8)
        self.first_shot_t = None

    # 능력 배율
    def eff(self, m, kind):
        st = STAGE_SPEED if kind == "speed" else STAGE_PREC
        if A_MODE and m == "포수" and getattr(self, "cmdr_gun", False):
            return max(.3, st[stress_stage(self.stress.get("전차장", 0))] * INJ_EFF_A[I.inj_state(self.inj.get("전차장", 0))] * CMDR_GUN)
        tab = INJ_EFF_A if A_MODE else INJ_EFF
        return max(.3, st[stress_stage(self.stress.get(m, 0))] * tab[I.inj_state(self.inj.get(m, 0))])

    def serious(self):
        return sum(I.inj_state(self.inj.get(m, 0)) == "중상" for m in self.crew)

    def mstate(self, k):
        return I.mod_state(self.mods.get(k, 0))

    def add_stress(self, amount, who=None, t=0):
        coop = curve(self.v, COOP_STRESS)
        for m in (who or self.crew):
            k = curve(self.v, MIND_INC) * (coop if m != "전차장" else 1.0)
            before = self.stress[m]
            self.stress[m] = min(100, self.stress[m] + amount * k)
            if m == "전차장" and before >= 80 and amount >= 8:
                self.panic_until = t + 10

    def shake(self, t):
        if t - self.shake_t > 4:
            return 1.0
        dt = t - self.shake_t
        return self.shake_peak if dt <= 1 else 1 + (self.shake_peak - 1) * (1 - (dt - 1) / 3)

    def add_shake(self, t, k_mult):
        add = k_mult * STRIKE_K * curve(self.v, MIND_INC)
        cur = self.shake(t)
        new = 1 + add
        self.shake_peak = min(2.2, max(cur, new) + (.2 if cur > 1 else 0))
        self.shake_t = t


def channel_ranges(tk, foe, dist):
    """관측 채널별 (식별, 분류, 탐지) — 노출·능력·모듈 반영, 최대값."""
    if tk.night:
        chans = [(tk.d["night"][0], "사격통제"), (tk.d["night"][1], "관측장비")]
    else:
        chans = [("주간광학포수", "사격통제"), ("주간광학전차장", "관측장비")]
    expo = math.sqrt(.5) if foe.cover == "half" else 1.0
    rr = curve(tk.v, OBS_RANGE)
    best = [0, 0, 0]
    for ch, mod in chans:
        idn, cls, cap = CH[ch]
        m = OBS_M[tk.mstate(mod)] * expo * rr
        if ch.startswith("열상") and foe.engine_off:
            m *= .8
        mv = 1.3 if foe.moving else 1.0
        best = [max(best[0], min(idn * m, cap)), max(best[1], min(cls * m, cap)), max(best[2], min(idn / .3 * m * mv, cap * expo * mv))]
    return best


def observe(tk, foe, dist, t, dt):
    if tk.stage >= 3:
        return
    idn, cls, det = channel_ranges(tk, foe, dist)
    if foe.flash_t >= 0 and t - foe.flash_t <= 5:
        if tk.night:
            det = max(det, dist + 1)  # 야간 포구 화염: 상한 무시 탐지
        else:
            det *= 2
    R = [det, cls, idn][tk.stage]
    if dist > R:
        return
    T0 = [4, 3, 4][tk.stage]
    spd = curve(tk.v, OBS_SPEED) * max(tk.eff("전차장", "speed"), tk.eff("포수", "speed"))
    q = (.5 if tk.moving else 1.0) * (2.0 if (foe.moving and tk.stage == 0) else 1.0)
    need = T0 * (.5 + 1.5 * (dist / R) ** 2) / (spd * q)
    tk.prog += dt / need
    if tk.prog >= 1:
        tk.stage += 1
        tk.prog = 0


def fire(sh, tg, t, rng, log):
    P, base, cal = S.ROUNDS[sh.d["round"]]
    ident = sh.stage >= 3
    # 사격 판단
    side = getattr(tg, "phi", 0) != 0
    if ident and not side:
        gc, roof, W, rh, rtw = S.TARGETS[tg.name]["sil"]
        ht = gc + (roof - gc) * rh
        c = {0: 0.0, "half": gc + (ht - gc) * .5}[0 if tg.cover == "open" else "half"]
        k_aim, _ = S.skill_params(sh.v)
        cpr = S.center_pen_ratio(S.TARGETS[tg.name], gc, ht, roof, W, W * rtw, c, max(ht, (max(gc, c) + roof) / 2), .5, k_aim, max(gc, c), P)
        if cpr < .15:
            allow = WASTE_ALLOW[sh.grade] + (1 if stress_stage(sh.stress["전차장"]) >= 3 else 0)
            if sh.waste >= allow:
                sh.hold = True
                return
            sh.waste += 1
    sh.shots += 1
    sh.ap -= 1
    sh.flash_t = t
    sig = calc_sigma(sh, tg, t)
    k_aim, shift = S.skill_params(sh.v)
    key = f"_d{round(k_aim,3)}_{round(shift if ident else 0,3)}"
    S.SKILL[key] = (k_aim, shift if ident else 0.0)
    if side:
        Z7 = SH.side_zones(tg.name, sig, tg.phi, tg.phit)
        Z = [(z[0], z[1], z[2], z[3], z[4], z[5]) for z in Z7]
        faces = {z[0]: z[6] for z in Z7}
    else:
        Z = S.zones(tg.name, sig, 0 if tg.cover == "open" else "half", key, P)
        faces = {}
    if tg.era_cov is None:
        tg.era_cov = {}
    for z in Z:
        tg.era_cov.setdefault(z[0], z[4])
    u = rng.random()
    acc = 0.0
    hit = None
    for z in Z:
        acc += z[1]
        if u < acc:
            hit = z
            break
    tg.add_stress(2, t=t)  # 근처 착탄 또는 피격 기본 +2
    if hit is None:
        log["miss"] += 1
        return
    name, _, R, era, _, ric = hit
    if ric and rng.random() < ric:
        log["ric"] += 1
        return
    if era and rng.random() * 100 < tg.era_cov.get(name, 0):
        if era == "SB":
            R += S.ADDON_TUR["SB"]
        else:
            loss, add = S.ERA[era]
            R += add
            tg.era_cov[name] = max(0, tg.era_cov[name] - loss)
    face = faces.get(name) or ("포탑 전면" if name == "포탑" else "차체 전면")
    if P < R:
        d = (R - P) / P
        if d < S.NONPEN["D"]:
            tg.add_stress(6, t=t)
            tg.add_shake(t, .5)
            if rng.random() < S.NONPEN["p"]:
                tg.hp -= (1.0 if PEN_ONLY else DMG_MUL) * base * S.NONPEN["A"] * S.inv_sq(d, S.NONPEN["D"], S.NONPEN["k"])
            log["near"] += 1
        else:
            tg.add_stress(4 * STRIKE_K, t=t)
            tg.add_shake(t, .8)
            log["strike"] += 1
    else:
        r = (P - R) / P
        pk = CURVE_PEAK[cal]
        rc = pk + (r - pk) * CURVE_STRETCH if r > pk else r
        tg.hp -= DMG_MUL * base * max(MBT_OVERPEN_FLOOR, S.interp(rc, *S.CURVES[cal]))
        log["pen"] += 1
        tg.add_stress(10, t=t)
        tg.add_shake(t, .5)
        before = {m: I.inj_state(tg.inj.get(m, 0)) for m in tg.crew}
        mbefore = {k: I.mod_state(v) for k, v in tg.mods.items()}
        seg = name.split(":")[-1] if ":" in name and not face.endswith("전면") else None
        if seg == "앞부분":
            seg = None
        if seg and seg[:2] in ("앞쪽", "중앙", "뒤쪽", "버슬") or seg in ("중앙앞", "중앙뒤"):
            side = "우측" if "우측" in face else "좌측"
            lt, se, mo, am, fuel = I.internal_roll_seg(rng, tg.d["fam"], seg, I.ROUND_CLASS[sh.d["round"]], r, tg.inj, tg.mods, side)
            if fuel and tg.fire_t is None:
                tg.fire_t, tg.fire_tries = t, 0
                log["fuel"] = log.get("fuel", 0) + 1
        else:
            ov = I.band_ammo(tg.d["fam"], name.split(":")[-1]) if face == "차체 전면" else None
            lt, se, mo, am = I.internal_roll(rng, tg.d["fam"], face, I.ROUND_CLASS[sh.d["round"]], r, ov, tg.inj, None, tg.mods)
        for m in tg.crew:
            a = I.inj_state(tg.inj.get(m, 0))
            if a != before[m]:
                tg.add_stress(20 if a == "중상" else 10, who=[m], t=t)
                tg.add_stress(8 if a == "중상" else 4, who=[x for x in tg.crew if x != m], t=t)
        for k, v in tg.mods.items():
            a = I.mod_state(v)
            if a != mbefore.get(k, "정상"):
                tg.add_stress({"경미": 1, "중간": 3, "심각": 5, "기능상실": 8}[a], t=t)
        if am == "치명":
            tg.dead = "치명"
            return
        if CRIT_EXTRA and rng.random() < CRIT_EXTRA:
            tg.dead = "치명"                                   # (나) 관통 충격·화재·승무원 다수 부상으로 전투 불능
            return
        if A_MODE and not tg.dead:
            if I.inj_state(tg.inj.get("포수", 0)) == "중상" and not getattr(tg, "cmdr_gun", False) \
                    and I.inj_state(tg.inj.get("전차장", 0)) != "중상":
                tg.cmdr_gun = True
                tg.ready_t = max(tg.ready_t, t + TAKEOVER_T)
            if (tg.serious() >= 2 or tg.mstate("주포/약실") == "기능상실") and getattr(tg, "retreat_t", None) is None and tg.hp > 0:
                if RETREAT_SIM:
                    tg.retreat_t = t
                    if SMOKE_ON and tg.name in SMOKE:
                        tg.smoke_t = t
                    tg.moving, tg.move_fire = True, False
                else:
                    tg.dead = "이탈"
        if am:
            tg.add_stress(15, t=t)
    if tg.hp <= 0:
        tg.dead = "HP"


def duel(a_name, a_grade, b_name, b_grade, rng, dist=2000, cover_a="open", cover_b="open", night=False, tmax=180,
         ambush_a=False, moving_b=False, move_fire_b=False, flank_b=0.0, side_b=False, angle_b=0.0, rear_b=0.0):
    A = Tank(a_name, a_grade, cover_a, night)
    B = Tank(b_name, b_grade, cover_b, night)
    A.dist = B.dist = dist
    B.flank = flank_b
    B.move_fire = move_fire_b
    if side_b:  # A가 B의 측면(90°)을 봄, B 포탑은 A 쪽으로 돌리기 전까지 90°
        B.phi, B.phit = 90.0, 90.0
    if rear_b:  # A가 B의 후방(방위 rear_b)을 봄, B 포탑도 같은 방향 → 돌리기 전까지 후면이 보임
        B.phi, B.phit = rear_b, rear_b
        B.flank = rear_b
    if angle_b:  # B가 차체를 비스듬히 돌림(포탑은 A를 향함)
        B.phi, B.phit = angle_b, 0.0
    if ambush_a:
        A.cover, A.engine_off = "half", True
    if moving_b:
        B.moving, B.cover = True, "open"
    logs = {id(A): dict(miss=0, ric=0, near=0, strike=0, pen=0), id(B): dict(miss=0, ric=0, near=0, strike=0, pen=0)}
    t, dt = 0.0, .1
    while t < tmax:
        for tk, foe in ((A, B), (B, A)):
            observe(tk, foe, dist, t, dt)
            # 연료 화재 (INTERNAL_DAMAGE_LAYOUT §4-G): 5초마다 번짐 → 아니면 소화
            if tk.fire_t is not None and not tk.dead and t - tk.fire_t >= 5:
                tk.fire_t = t
                tk.hp -= 50
                tk.add_stress(3, t=t)
                tk.mods["엔진"] = min(100, tk.mods.get("엔진", 0) + 10)
                if rng.random() < I.FUEL_FIRE_SPREAD[tk.d["fam"]]:
                    tk.fire_t = None
                    if rng.random() < I.FATAL_G[I.FUEL_FATAL[tk.d["fam"]]]:
                        tk.dead = "치명"
                elif rng.random() < (.70 if tk.fire_tries == 0 else .40):
                    tk.fire_t = None
                else:
                    tk.fire_tries += 1
                if tk.hp <= 0 and not tk.dead:
                    tk.dead = "HP"
        for tk, foe in ((A, B), (B, A)):
            if getattr(tk, "retreat_t", None) is not None and not tk.dead and t - tk.retreat_t >= COVER_T:
                tk.escaped = True
        if getattr(A, "escaped", False) or getattr(B, "escaped", False):
            break
        for tk, foe in ((A, B), (B, A)):
            if getattr(tk, "retreat_t", None) is not None:
                continue
            if tk.moving and not getattr(tk, "move_fire", False) and (tk.stage >= 2 or foe.first_shot_t is not None):  # 분류했거나 사격을 받으면 정지
                if tk.halt_at is None:
                    tk.halt_at = t + (FCS_GEN[tk.d["fcs"]][3] + .5 if USE_FCS else 2.0)
                elif t >= tk.halt_at:
                    tk.moving = False
        for tk, foe in ((A, B), (B, A)):
            ret = getattr(tk, "retreat_t", None) is not None
            if tk.moving and not getattr(tk, "move_fire", False) and not ret:
                continue
            if ret and tk.aim_start is None and not (tk.dead or foe.dead or t < tk.ready_t or t < tk.panic_until):
                if tk.stage < 2 or est_phit(tk, foe, t) < RETREAT_THR[retreat_stage(tk)]:
                    continue
            if tk.dead or foe.dead or tk.hold or tk.ap <= 0 or t < tk.ready_t or t < tk.panic_until:
                continue
            if tk.stage < 1 or (tk.stage < 2 and not (night and foe.flash_t >= 0)):
                continue
            if I.mod_state(tk.mods.get("주포/약실", 0)) == "기능상실":
                continue
            if SMOKE_ON:
                k = smoke_between(tk, foe, t)
                if k and not can_see_through(tk, k):
                    tk.aim_start = None
                    continue
            # 흔들림 중 사격 지연(σ 배율 1.2 이상이면 최대 4초 대기)
            if tk.shake(t) > 1.2 and t - tk.shake_t < 4:
                continue
            spd = tk.eff("포수", "speed")
            if USE_FCS:
                settle = FCS_GEN[tk.d["fcs"]][2]
                trav_t = getattr(tk, "flank", 0.0) / (tk.d["trav"] * TRAV_SPD[tk.mstate("선회장치")]) if not tk.aimed_once else 0
                aim = trav_t + (settle if not tk.aimed_once else settle * .6) * curve(tk.v, HANDOFF) * FCS_T[tk.mstate("사격통제")] / spd
            else:
                aim = (3.0 if not tk.aimed_once else 1.5) * curve(tk.v, HANDOFF) * FCS_T[tk.mstate("사격통제")] * \
                    (TRAV[tk.mstate("선회장치")] if not tk.aimed_once else 1) / spd
            if ret:
                aim += FCS_GEN[tk.d["fcs"]][3]  # 짧은 정지 안정 시간
            if tk.aim_start is None:
                tk.aim_start = t
                if ret:
                    tk.moving = False
            if t - tk.aim_start < aim:
                continue
            tk.aim_start = None
            if getattr(tk, "phi", 0) >= 90.0 and not tk.aimed_once:
                tk.phit = 0.0  # 포탑을 공격자 쪽으로 돌림 → 이제 포탑 정면이 보임
            tk.aimed_once = True
            if tk.first_shot_t is None:
                tk.first_shot_t = t
            fire(tk, foe, t, rng, logs[id(tk)])
            if ret:
                tk.ret_shots = getattr(tk, "ret_shots", 0) + 1
                if not tk.dead:
                    tk.moving = True
            if tk.auto:
                rl = tk.d.get("auto_t", 7.1) * AL_T[tk.mstate("자동장전기")]  # 2026-12-18: 차량별 자동장전 시간(기본 7.1)
            else:
                rl = 5.98 * curve(tk.v, LOAD_T) / tk.eff("탄약수", "speed")
            tk.ready_t = t + rl
        if A.dead or B.dead or ((A.hold or A.ap <= 0) and (B.hold or B.ap <= 0)):
            break
        t += dt
    return A, B, t, logs[id(A)], logs[id(B)]


Tank.auto = property(lambda self: self.d["auto"])


def run(label, a, ag, b, bg, N=1500, **kw):
    rng = random.Random(1989)
    wa = wb = draw = 0
    why = {}
    ta = []
    sa = sb = 0
    holds = 0
    panic = 0
    first_a = 0
    for _ in range(N):
        A, B, t, la, lb = duel(a, ag, b, bg, rng, **kw)
        if B.dead and not A.dead:
            why[B.dead] = why.get(B.dead, 0) + 1
        if A.dead and not B.dead:
            why[A.dead] = why.get(A.dead, 0) + 1
        for X in (A, B):
            if getattr(X, "escaped", False):
                why["이탈성공"] = why.get("이탈성공", 0) + 1
            if getattr(X, "retreat_t", None) is not None:
                why["_이탈발생"] = why.get("_이탈발생", 0) + 1
                why["_이탈중응사"] = why.get("_이탈중응사", 0) + getattr(X, "ret_shots", 0)
                if X.dead:
                    why["이탈중격파"] = why.get("이탈중격파", 0) + 1
                if (X is A and B.dead) or (X is B and A.dead):
                    why["이탈측역전"] = why.get("이탈측역전", 0) + 1
        if B.dead and not A.dead:
            wa += 1
            ta.append(t)
        elif A.dead and not B.dead:
            wb += 1
            ta.append(t)
        else:
            draw += 1
        sa += A.shots
        sb += B.shots
        holds += A.hold or B.hold
        fa, fb = A.first_shot_t, B.first_shot_t
        first_a += fa is not None and (fb is None or fa < fb)
        panic += (A.panic_until > 0) or (B.panic_until > 0)
    mt = sum(ta) / len(ta) if ta else float("nan")
    print(f"| {label} | {wa/N*100:.0f}% | {wb/N*100:.0f}% | {draw/N*100:.0f}% | {first_a/N*100:.0f}% | {mt:.0f}s | {sa/N:.1f} / {sb/N:.1f} | {holds/N*100:.0f}% | {panic/N*100:.0f}% | " + " ".join((f"{k} {v/N*100:.0f}%" if k != "_이탈중응사" else f"{k} {v/max(1, why.get('_이탈발생', 1)):.1f}발") for k, v in sorted(why.items())) + " |")


if __name__ == "__main__":
    print("| 시나리오 (A vs B, 2km) | A 승 | B 승 | 무승부·보류 | A 선제 사격 | 결착 시간 | 발사 A / B | 사격 보류 | 공황 발작 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    E = ("전문", "전문")
    if "rear" in sys.argv:
        for ang in (180, 135):
            run(f"후방 {ang}°: T-72B(89) 매복 vs Leo2A4C", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], ambush_a=True, rear_b=ang)
            run(f"후방 {ang}°: Leo2A4C 매복 vs T-72B(89)", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], ambush_a=True, rear_b=ang)
            run(f"후방 {ang}°: T-80U(89) 매복 vs M1A1 HA", "T-80U (1989)", E[1], "M1A1 HA", E[0], ambush_a=True, rear_b=ang)
            run(f"후방 {ang}°: M1A1 HA 매복 vs T-80U(89)", "M1A1 HA", E[0], "T-80U (1989)", E[1], ambush_a=True, rear_b=ang)
        sys.exit()
    if "side" in sys.argv:
        run("측면 90°: T-72B(89) 매복 vs Leo2A4C 측면 노출", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: Leo2A4C 매복 vs T-72B(89) 측면 노출", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: T-80U(89) 매복 vs M1A1 HA 측면 노출", "T-80U (1989)", E[1], "M1A1 HA", E[0], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: M1A1 HA 매복 vs T-80U(89) 측면 노출", "M1A1 HA", E[0], "T-80U (1989)", E[1], ambush_a=True, flank_b=90, side_b=True)
        run("정면 비교: T-72B(89) 매복 vs Leo2A4C 정면", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], ambush_a=True)
        run("정면 비교: Leo2A4C 매복 vs T-72B(89) 정면", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], ambush_a=True)
        run("사선 30°: T-72B(89) vs Leo2A4C 차체 30° 비틀기", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], angle_b=30)
        run("사선 30°: Leo2A4C vs T-72B(89) 차체 30° 비틀기", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], angle_b=30)
        sys.exit()
    if "fcs" in sys.argv:
        for use in (False, True):
            USE_FCS = use
            tag = "새 조준식" if use else "기존 σ 0.5"
            run(f"{tag} 주간 M1A1 HA vs T-80U(89) 정지", "M1A1 HA", E[0], "T-80U (1989)", E[1])
            run(f"{tag} 주간 Leo2A4C vs T-72B(89) 정지", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1])
            run(f"{tag} 주간 M1A1 HA 매복 vs T-80U(89) 이동", "M1A1 HA", E[0], "T-80U (1989)", E[1], ambush_a=True, moving_b=True)
            run(f"{tag} 주간 T-72B(89) 매복 vs Leo2A4C 이동", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], ambush_a=True, moving_b=True)
        USE_FCS = True
        run("기동전: T-72B(89) 정지 vs Leo2A4C 이동 사격", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], moving_b=True, move_fire_b=True)
        run("기동전: Leo2A4C 정지 vs T-72B(89) 이동 사격", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], moving_b=True, move_fire_b=True)
        run("기동전: M1A1 HA 정지 vs T-80U(89) 이동 사격", "M1A1 HA", E[0], "T-80U (1989)", E[1], moving_b=True, move_fire_b=True)
        run("측면 90°: T-72B(89) 매복 vs Leo2A4C 측면 노출", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: Leo2A4C 매복 vs T-72B(89) 측면 노출", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: T-80U(89) 매복 vs M1A1 HA 측면 노출", "T-80U (1989)", E[1], "M1A1 HA", E[0], ambush_a=True, flank_b=90, side_b=True)
        run("측면 90°: M1A1 HA 매복 vs T-80U(89) 측면 노출", "M1A1 HA", E[0], "T-80U (1989)", E[1], ambush_a=True, flank_b=90, side_b=True)
        run("사선 30°: T-72B(89) vs Leo2A4C 차체 30° 비틀기", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], angle_b=30)
        run("사선 30°: Leo2A4C vs T-72B(89) 차체 30° 비틀기", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], angle_b=30)
        sys.exit()
    for night in (False, True):
        tag = "야간" if night else "주간"
        run(f"{tag} M1A1 HA vs T-80U(89), 둘 다 정지·개활지", "M1A1 HA", E[0], "T-80U (1989)", E[1], night=night)
        run(f"{tag} M1A1 HA 매복 vs T-80U(89) 이동", "M1A1 HA", E[0], "T-80U (1989)", E[1], night=night, ambush_a=True, moving_b=True)
        run(f"{tag} T-80U(89) 매복 vs M1A1 HA 이동", "T-80U (1989)", E[1], "M1A1 HA", E[0], night=night, ambush_a=True, moving_b=True)
        run(f"{tag} T-72B(89) 매복 vs Leo2A4C 이동", "T-72B (1989)", E[1], "Leopard 2A4 C", E[0], night=night, ambush_a=True, moving_b=True)
        run(f"{tag} Leo2A4C 매복 vs T-72B(89) 이동", "Leopard 2A4 C", E[0], "T-72B (1989)", E[1], night=night, ambush_a=True, moving_b=True)
