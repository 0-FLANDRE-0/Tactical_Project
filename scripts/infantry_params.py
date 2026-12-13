#!/usr/bin/env python3
"""보병 시뮬 공용 수치 (2026-12-12 정리).

여기 값은 아카이브 문서가 정본이다. 문서를 고치면 같은 값을 여기서도 고친다(각 값 옆에 출처 절).
  DESIGN = archive/library/units/infantry/DESIGN.md
  ARMOR_AMMO = archive/library/units/infantry/ARMOR_AMMO.md
  AT_WEAPONS = archive/library/units/infantry/AT_WEAPONS.md
  VWI = archive/library/units/infantry/VEHICLE_WEAPONS_VS_INFANTRY.md
쓰는 곳: sim_squad_fight.py, sim_infantry_wound.py, sim_infantry_suppress.py
"""
import math

DAMAGE_BASE = 40.0          # 5.56 M855 1발 = 상대 피해 1.0 (DESIGN §10-A)
SERIOUS_AT = 60.0           # 누적 60 이상 또는 몸통 관통 1발 = 중상 (DESIGN §10-A)
DEAD_AT = 100.0             # 병사 HP (DESIGN §10-A)
BLEED_PER_S = 0.3           # 중상 출혈 (DESIGN §10-B)
NONPEN_MUL = 0.15           # 방어구를 못 뚫으면 둔상 (ARMOR_AMMO §5-C)


def margin_mul(P, R):
    """관통 여유 배율: 겨우 뚫으면 0.6 → 방탄값 1.5배 이상이면 1.0 (ARMOR_AMMO §5-C)."""
    return min(1.0, .6 + .4 * (P / R - 1) / .5)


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


NEAR_ZONES = ((1.0, 8.0), (3.0, 6.0), (5.0, 2.0))   # 총탄이 지나간 거리 이내 → 스트레스 증가 (DESIGN §12-A)
MG_SWEEP_FROM = 400.0                                 # 이 거리 넘으면 기관총은 훑어 쏘기 + 산포 증가 (DESIGN §12-A)


def near_add(d):
    for lim, add in NEAR_ZONES:
        if d <= lim: return add
    return 0.0



# ---------- 보병-장갑 협동·AI (DESIGN §13, AT_WEAPONS §2-A) — 시험값 ----------
ARMOR_BUFF = ((50.0, 0.6), (100.0, 0.75))     # 아군 차량 거리 이내 → 스트레스 증가 배율 (DESIGN §13-B)
FIRE_DISCIPLINE = (300.0, 400.0)              # 먼저 맞기 전 사격 한계: 소총, 기관총 (DESIGN §13-D)
BLIND_FIRE_WINDOW = 8.0                       # 총구 화염 응사 가능 시간 (DESIGN §13-D)
AT_URGENT_PROG = 0.4                          # 급박 사격 최소 조준 진행도 (AT_WEAPONS §2-A)


def aim_penalty(prog):
    """조준 미완 산포 배율: 0% ×3, 50% ×1.5, 100% ×1 (AT_WEAPONS §2-A)."""
    return 1 + 2 * (1 - prog) ** 2


# 분대 대전차화기 편성(시험 가정). 피해 HP는 AT_WEAPONS §1-A, 조준 시간 §2-A
AT_SETS = {
    "W": [dict(kind="드래곤 II", idx=2, ammo=3, rng=1000, hp=445, pen=610, guided=True, reload=20.0, vel=100.0, aim=4.0),
          dict(kind="AT4", idx=1, ammo=1, rng=300, hp=375, pen=400, guided=False, reload=0.0, vel=285.0, aim=4.0),
          dict(kind="AT4", idx=5, ammo=1, rng=300, hp=375, pen=400, guided=False, reload=0.0, vel=285.0, aim=4.0)],
    "E": [dict(kind="RPG-7 PG-7VL", idx=1, ammo=5, rng=300, hp=390, pen=540, guided=False, reload=8.0, vel=200.0, aim=5.0),
          dict(kind="RPG-22", idx=3, ammo=1, rng=250, hp=355, pen=360, guided=False, reload=0.0, vel=133.0, aim=4.0),
          dict(kind="RPG-22", idx=6, ammo=1, rng=250, hp=355, pen=360, guided=False, reload=0.0, vel=133.0, aim=4.0)],
}
LIGHT_ARMOR_MUL = 1.30                        # 폭발형 탄약 경장갑 피해 배율 (INTERNAL_DAMAGE_LAYOUT)

# IFV 기관포 고폭 (VWI §1) — R50 범위(사용자 확정), 스트레스 기본·파편 피해(시험값)
IFV_HE = {"E": dict(name="BMP-2 30mm 3UOF8", r50=(3.0, 5.0), stress=1.9, frag=15),
          "W": dict(name="M2A2 25mm M792", r50=(2.0, 3.0), stress=1.5, frag=12)}   # 옛 방식(파편 1회) — 비교용

# ---------- 파편 수 기반 다중 피격 (VWI §1-B, 2026-12-12 확정) ----------
# 탄 이름: (R50 범위 m, 파편 수 범위, 조각 1개 피해, 스트레스 기본)
FRAG = {
    "20mm":      ((1.5, 2.0), (10, 25), 8, 0.6),
    "25mm":      ((2.0, 3.0), (20, 50), 8, 0.9),
    "30mm UOR6": ((2.0, 3.0), (20, 50), 8, 0.9),
    "30mm UOF8": ((3.0, 5.0), (50, 140), 8, 1.4),
    "73mm":      ((8.0, 10.0), (350, 550), 12, 3.2),
    "HEAT":      ((5.0, 8.0), (140, 350), 12, 2.5),
    "HEP":       ((8.0, 12.0), (350, 800), 12, 3.8),
    "HEAT-MP":   ((8.0, 12.0), (350, 800), 12, 3.8),   # M830·DM12 120mm 다목적 HEAT(파편 슬리브) — 대보병은 HEP 자리값 그대로 씀
    "125mm HE":  ((15.0, 18.0), (1200, 1800), 12, 5.9),
    "155mm":     ((25.0, 25.0), (2800, 4000), 12, 9.0),   # 포병 §1-B R50 25m, 파편 수는 R50에서 역산
}
IFV_GUN = {"E": "30mm UOF8", "W": "25mm"}
STAND_AREA_H = 1.75          # λ 기준: 선 자세 0.45 × 1.75m (VWI §1-B)
FRAG_STRESS_IDLE = 2.0       # 조용하던 병사가 갑자기 맞는 폭발 → 2배 (DESIGN §12-A 기습 배율과 같음)


def frag_burst(rng, bx, by, shell, targets, height_of, on_hit, on_stress=None):
    """폭발 1회: 파편 수 N을 고르고, 범위 안 병사마다 포아송으로 맞는 조각 수를 정한다. 합은 N을 넘지 않는다.
    height_of(f) = 그 병사의 보이는 높이(m, 노출 반영). on_hit(f, 조각피해), on_stress(f, 거리배율, 스트레스 기본)."""
    (r_lo, r_hi), (n_lo, n_hi), fdmg, st0 = FRAG[shell]
    R50 = rng.uniform(r_lo, r_hi)
    N = rng.randint(n_lo, n_hi)
    n_mid = (n_lo + n_hi) / 2
    hits = []
    for f in targets:
        r = math.hypot(f.x - bx, f.y - by)
        if r >= 3 * R50:
            continue
        if on_stress:
            on_stress(f, 1.0 if r <= R50 else (3 * R50 - r) / (2 * R50), st0)
        re = max(r, 0.5)
        lam = 0.69 * (N / n_mid) * (R50 / re) ** 2 * (height_of(f) / STAND_AREA_H) * (1 - (r / (3 * R50)) ** 2)
        k = poisson(rng, lam)
        if k:
            hits.append([f, k])
    tot = sum(k for _, k in hits)
    if tot > N:                                  # 상한: 모든 피격 조각의 합 ≤ N
        sc = N / tot
        for h in hits:
            h[1] = int(h[1] * sc + rng.random())
    for f, k in hits:
        for _ in range(k):
            on_hit(f, fdmg)
    return sum(k for _, k in hits)


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1

# 정찰 사격 (DESIGN §13-E, 2026-12-12 사용자 방향) — 시험값
# 의심 지점 = 매복이 있을 만한 선(숲 가장자리·건물 줄). 깊이(앞뒤) 추정 오차 σ와, 좌우로 훑는 폭(실제 방어 정면 ± 여유)
SUSPECT_ERR_Y = {"개활지": 25.0, "숲": 6.0, "시가지": 6.0}   # 개활지는 기댈 지형이 없어 크게 빗나감
SUSPECT_PAD_X = 25.0
AREA_FIRE_RATE = 0.5                                         # 보병 지역 사격 발사 속도 배율(조준 사격의 절반)
IFV_HP = {"E": 500, "W": 650}
IFV_FRONT = {"E": (3.15, 2.45), "W": (3.6, 2.97)}

# 엄폐물 너머 파편 (DESIGN §11-D, 2026-12-12 사용자 방향) — 시험값
# 엄폐 뒤 병사는 직접 맞히는 대신 바로 앞 엄폐물(벽·창틀·통나무)에 쏴서 터뜨린다 → 파편·벽 조각(스폴)이 엄폐 너머로 들어간다.
# 값 = 가려진 몸 중 그래도 파편에 노출되는 비율. 보이는 높이 = 실루엣 × (노출 + (1 − 노출) × 이 값)
COVER_SPALL = {
    "시가지": {"20mm": .20, "25mm": .25, "30mm UOR6": .25, "30mm UOF8": .35, "73mm": .55, "HEAT": .50, "HEP": .75, "HEAT-MP": .75, "125mm HE": .85, "155mm": .90},
    "숲":     {"20mm": .25, "25mm": .30, "30mm UOR6": .30, "30mm UOF8": .40, "73mm": .55, "HEAT": .50, "HEP": .70, "HEAT-MP": .70, "125mm HE": .85, "155mm": .90},
}
# 엄폐 뒤 병사를 노릴 때 조준점 = 병사 앞 엄폐물 면까지 거리(m), 탄마다 범위 안에서 고름 (DESIGN §11-F, 사용자 확정: 지형별로 다르게 + 편차)
COVER_AIM_OFFSET = {"시가지": (0.3, 1.0),   # 창틀·벽 바로 앞 ~ 벽 바깥
                    "숲": (0.5, 1.5)}       # 통나무·나무 앞, 뿌리·흙더미 바깥

# 대전차 사수 실전 요인 (AT_WEAPONS §2-B, 2026-12-12 사용자 방향 — 수치 시험값)
# 기본 산포(§2)는 사격장 시험(1975 미 육군 RPG-7: 100m 96%, 200m 51%, 300m 22%)과 비슷한 수준 → 실전에서는 더 나빠야 한다.
AT_COMBAT_SIG = 1.5                                   # 실전 긴장: 사격장보다 산포 ×1.5 (항상)
AT_BALK = {0: .05, 1: .10, 2: .25, 3: .50}            # 쏘려는 순간 못 쏘는 확률(망설임·몸을 못 일으킴), 스트레스 단계별. 4단계는 못 쏨
AT_BALK_DELAY = (2.0, 4.0)


def balk_skill(skill):
    """망설임 숙련 배율 (AT_WEAPONS §2-B, 사용자: 스트레스·숙련도에 따라 다름): 신병(15) 1.6, 숙련(45) 1.0, 베테랑(75) 0.6, 최정예(100) 0.35."""
    # 승무원 곡선(MODULE_CREW §5-A.1)과 같은 모양: 75까지 서서히, 정예~최정예 급하게
    pts = [(0, 1.9), (15, 1.6), (30, 1.3), (45, 1.0), (60, .8), (75, .6), (90, .4), (100, .3)]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if skill <= b:
            return x + (y - x) * (skill - a) / (b - a)
    return .3                            # 못 쏘면 다시 시도까지 초, 조준 진행도는 절반으로
AT_UNDER_FIRE_WIN = 3.0                               # 최근 3초 안에 근처 탄·폭발(스트레스 사건) = 사격 받는 중
AT_UNDER_FIRE_SIG = 1.5                               # 사격 받는 중이면 산포 ×1.5 (움찔)
AT_COMBAT_GUIDED = 0.8                                # 유도(드래곤) 실전 긴장: 명중 ×0.8 (항상) — 발사 반동·조준 유지 부담
AT_UNDER_FIRE_GUIDED = 0.7                            # 유도(드래곤): 비행 내내 조준 유지 → 사격 받는 중이면 명중 ×0.7


def interp(pts, x):
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if x <= b:
            return u + (v - u) * (max(x, a) - a) / (b - a)
    return pts[-1][1]


def at_skill_sig(skill):
    """대전차 무유도 산포·조준 시간 숙련 배율 (AT_WEAPONS §2, §2-A): 신병 1.3, 숙련 1.0, 베테랑 0.8, 최정예 0.65."""
    return interp([(0, 1.45), (15, 1.3), (30, 1.15), (45, 1.0), (60, .9), (75, .8), (90, .68), (100, .6)], skill)


def at_skill_lead(skill):
    """앞질러 쏘기 오차 숙련 계수 (AT_WEAPONS §2): 신병 0.35, 숙련 0.25, 베테랑 0.15, 최정예 0.10."""
    return interp([(0, .4), (15, .35), (30, .30), (45, .25), (60, .20), (75, .15), (90, .11), (100, .08)], skill)


# ---------- 차량 승무원 등급 (MODULE_CREW §5-A, 2026-12-12) ----------
def crew_aim_mul(gunner):
    """포수 사격 → 조준 흔들림 k_aim (MODULE_CREW §5-A.1 확정 곡선) ÷ 숙련(45) 0.30."""
    return interp([(0, .42), (15, .38), (30, .34), (45, .30), (60, .26), (75, .20), (90, .13), (100, .10)], gunner) / .30


def crew_obs_mul(commander):
    """전차장 관측 → 식별 거리 배율 (시험값, 승무원 곡선 모양)."""
    return interp([(0, .75), (15, .8), (30, .9), (45, 1.0), (60, 1.08), (75, 1.15), (90, 1.3), (100, 1.4)], commander)


# ---------- 전차 지원 (2026-12-12, 시험) ----------
# 정면만: 차체 하단 55%·포탑 상단 45%. CE는 전차 정본(vehicles/tanks/1989), 0° 정면.
TANK = {
    "E": dict(name="T-80B (1984)", hp=1200, ce=(540, 575), w=3.6, h=2.2, shell="125mm HE", he=15, reload=8.0, coax="7.62",
              L=6.98, side=((1.0, 185),), tside=215, rear=(40, 70), top=45, glacis="경사 상부", zt="short"),
    "W": dict(name="M1A1", hp=1200, ce=(740, 820), w=3.66, h=2.44, shell="HEAT-MP", he=12, reload=8.0, coax="7.62",
              L=7.92, side=((0.47, 270), (0.53, 115)), tside=340, rear=(40, 55), top=40, glacis="극경사", zt="long"),
}   # he = 대보병 고폭 적재(시험 가정): T-80B 3OF26, M1A1 M830 HEAT-MP
COAX_BURST, COAX_INTERVAL, COAX_SIG = 8, 3.0, 1.0      # 공축 기관총: 8발 점사, 3초마다, 산포 mrad


# ---------- 전차 피격면: 방위·내리꽂는 각도 (2026-12-12, SIDE_OBLIQUE_HITS §2 · ANGLE_RICOCHET_FUZE §4 · UPPER_ARMOR) ----------
# 방위별 투영 분포(차체 전면, 차체 측면, 포탑 전면, 포탑 측면) — SIDE_OBLIQUE_HITS §2 표(포탑 = 차체 방향)
ZONE_BY_BEARING = {
    "long":  [(0, (.55, 0, .45, 0)), (30, (.12, .43, .27, .18)), (45, (0, .55, .04, .41)), (90, (0, .55, 0, .45))],   # 에이브럼스
    "short": [(0, (.54, 0, .46, 0)), (30, (.19, .35, .41, .05)), (45, (0, .54, .26, .19)), (90, (0, .54, 0, .46))],   # T-72·T-80
}


def zone_probs(kind, phi):
    """phi = 방위(0 정면, 90 측면, 180 후면). 90 넘으면 후면 쪽으로 대칭(전면 몫 → 후면)."""
    rear = phi > 90
    ph = 180 - phi if rear else phi
    tab = ZONE_BY_BEARING[kind]
    for (a, u), (b, v) in zip(tab, tab[1:]):
        if ph <= b:
            f = (ph - a) / (b - a)
            hf, hs, tf, ts = (u[i] + (v[i] - u[i]) * f for i in range(4))
            break
    return rear, hf, hs, tf, ts


# 내리꽂는 각도 → 차체 전면 경사판 두께 배율 (ANGLE_RICOCHET_FUZE §4, 헬기 ATGM 규칙 재사용)
GLACIS_MUL = {"극경사": [(0, 1.0), (10, .80), (20, .65), (30, .55)], "경사 상부": [(0, 1.0), (10, .90), (20, .80), (30, .72)]}
GLACIS_SHARE = 0.5          # 차체 전면 명중 중 상부 경사판 띠 몫(시험값)


def heat_angle_mul(theta):
    """HEAT 계열 입사각 배율: 0° 1.0, 30° 0.866, 60° 0.5 (AT_WEAPONS 표 규칙), 80° 0.2, 그 너머 0.2."""
    return interp([(0, 1.0), (30, .866), (60, .5), (80, .2), (90, .2)], theta)


def top_hit_prob(L, W, face_area, alpha_deg):
    """상부 피탄 확률 = 보이는 윗면 ÷ (윗면 + 정면·측면 투영) — 내리꽂는 각도 alpha (시험값)."""
    a = math.radians(alpha_deg)
    top = L * W * math.sin(a)
    return top / (top + face_area * math.cos(a)) if a > 0 else 0.0

# 사격 위치 높이(시가지 건물 층, m) — 시험값. 숲·개활지는 지면(0)
SHOOTER_ELEV = {"시가지": (0.0, 3.0, 6.0, 9.0)}
FLANK_POS = (60.0, 50.0)    # 측면 매복: 방어선 끝에서 옆으로 60m, 앞으로 50m(공격 축 옆)
AT_MIN_PEN_P = 0.25         # 전차를 쏠지: 관통 기대 확률이 이 값 이상일 때만(AI 시험값). 50% 이상이면 IFV보다 먼저


# ---------- 차량 관측 장비 (GROUND_OBSERVATION §1 표, 2026-12-12) ----------
# 1989: M2A2·M1A1 열상 1세대(ISU·TIS), BMP-2·T-80B는 주간 광학 + 야간 미광증폭 — 열상 없음.
VEH_SENSOR = {"W": "열상", "E": "광학"}
# 낮에 광학만 가진 차량은 위장·그늘 속 보병을 덜 찾는다(열상은 위장을 덜 탐, 나뭇잎·벽 가림은 같음 — §4-H). 시험값
OPTIC_CAMO_MUL = {"개활지": 0.85, "숲": 0.7, "시가지": 0.7}

# ---------- 매복 (2026-12-12 사용자: 정식 규칙, 시험값) ----------
AMBUSH_HIDE = 0.4           # 준비된 매복: 쏘기 전까지 발견 거리 배율
AMBUSH_PREP = 120.0         # 준비 시간(초): 그 자리에서 이만큼 은폐·정지해야 매복 효과(시뮬은 시작 전 준비 완료로 가정)

# ---------- 전차 관통 후 내부 피해 (INTERNAL_DAMAGE_LAYOUT, scripts/sim_internal_damage.py 재사용) ----------
TANK_FAMILY = {"E": "소련 자동장전", "W": "에이브럼스"}
MOD_OUT = 85                # 모듈 점수 85 이상 = 기능 상실
MOD_BAD = 60                # 60 이상 = 심각


# =====================================================================
# 소대 단위 (2026-12-12) — 차량 제원(정본 값), 대대 대전차 화기
# =====================================================================
# 장갑: 구역 → (KE, CE). 정본: BMP_1_1P_2 §1, BRADLEY §2-D, tanks/1989 SOVIET·US, UPPER_ARMOR
VEH = {
    "BMP-2": dict(kind="ifv", hp=500, w=3.15, h=2.45, L=6.72, zt="short", sensor="광학",
                  arm=dict(hf=(45, 45), hs=((1.0, (20, 20)),), hr=(25, 25), tf=(30, 30), ts=(20, 20), tr=(10, 10), top=(5, 5)),
                  ap=dict(name="3UBR6", ke10=65, ke2k=30, hp=85, kind="AC"), he="30mm UOF8",
                  atgm=dict(name="콩쿠르스", ce=600, hp=598, rng=4000, minr=75, v=210, p=.85, ammo=4, ready=1, reload=25.0)),
    "M2A2": dict(kind="ifv", hp=650, w=3.6, h=2.97, L=6.55, zt="short", sensor="열상",
                 arm=dict(hf=(80, 85), hs=((1.0, (60, 65)),), hr=(50, 55), tf=(80, 85), ts=(55, 60), tr=(40, 40), top=(20, 20)),
                 ap=dict(name="M791", ke10=80, ke2k=55, hp=87, kind="AC"), he="25mm",
                 atgm=dict(name="TOW 2", ce=880, hp=588, rng=3750, minr=65, v=195, p=.90, ammo=7, ready=2, reload=40.0)),
    "T-80B": dict(kind="tank", hp=1200, w=3.6, h=2.2, L=6.98, zt="short", sensor="광학", fam="소련 자동장전",
                  arm=dict(hf=(420, 540), hs=((1.0, (75, 185)),), hr=(40, 40), tf=(425, 575), ts=(160, 215), tr=(70, 70), top=(45, 45)),
                  ap=dict(name="3BM42", ke10=455, ke2k=400, hp=370, kind="KE"), heat=dict(name="3BK29", ce=650, hp=435),
                  he="125mm HE", he_n=15, reload=7.1),
    "M1A1": dict(kind="tank", hp=1200, w=3.66, h=2.44, L=7.92, zt="long", sensor="열상", fam="에이브럼스",
                 arm=dict(hf=(360, 740), hs=((0.47, (90, 270)), (0.53, (35, 115))), hr=(40, 40), tf=(430, 820), ts=(185, 340), tr=(55, 55), top=(40, 40)),
                 ap=dict(name="M829", ke10=455, ke2k=430, hp=368, kind="KE"), heat=dict(name="M830", ce=480, hp=435),
                 he="HEAT-MP", he_n=12, reload=6.0),   # 미·서독 120mm에는 HEP 없음 — M830 HEAT-MP(2026-12-13 사용자 지적)
    # FOB 1단계 전차(2026-12-13 해금표): 정본 vehicles/tanks/1989 US·SOVIET, 탄 DEFAULT_TANK_AMMO
    "T-72A": dict(kind="tank", hp=1000, w=3.59, h=2.23, L=6.95, zt="short", sensor="광학", fam="소련 자동장전",
                  arm=dict(hf=(385, 520), hs=((1.0, (75, 180)),), hr=(40, 40), tf=(420, 555), ts=(160, 220), tr=(65, 65), top=(45, 45)),
                  ap=dict(name="3BM26", ke10=435, ke2k=375, hp=372, kind="KE"), heat=dict(name="3BK18M", ce=550, hp=435),
                  he="125mm HE", he_n=15, reload=7.1),       # T-72A(1983). T-64B(1984)도 거의 같음(차체 400(520)·포탑 420(540))
    "IPM1": dict(kind="tank", hp=1100, w=3.66, h=2.37, L=7.92, zt="long", sensor="열상", fam="에이브럼스",
                 arm=dict(hf=(360, 740), hs=((0.47, (90, 270)), (0.53, (35, 115))), hr=(40, 40), tf=(430, 820), ts=(185, 340), tr=(55, 55), top=(40, 40)),
                 ap=dict(name="M833", ke10=400, ke2k=375, hp=347, kind="KE"), heat=dict(name="M456A2", ce=410, hp=385),
                 he="HEAT", he_n=12, reload=6.0),   # M456A2 HEAT를 대보병으로(파편 약함)
}
KE_ANGLE = [(0, 1.0), (30, .85), (60, .58), (80, .25), (90, .25)]          # 표의 0/30/60° KE 비율(M829 등) 평균
AP_CURVE = {"KE": [(0, .65), (.07, 1.05), (.14, 1.08), (.71, .65), (.86, .35), (.93, .20), (1, .20)],   # 120mm APFSDS 공통
            "AC": [(0, .70), (.08, 1.0), (.45, 1.0), (.60, .60), (.75, .35), (.90, .20), (1, .20)]}     # 기관포 AP (AUTOCANNON_DAMAGE §1-A)
LIGHT_HEAT_MUL = 1.30      # 폭발형 탄약 경장갑(IFV) 배율

# 보병 휴대·대대 대전차 화기 (AT_WEAPONS §1-B, 2026-12-12 사용자 확정)
AT_EXTRA = {
    "메티스": dict(kind="메티스", ammo=4, rng=1000, minr=40, hp=395, pen=460, guided=True, reload=10.0, vel=190.0, aim=4.0),
    "SPG-9": dict(kind="SPG-9", ammo=6, rng=800, minr=0, hp=355, pen=335, guided=False, reload=6.0, vel=435.0, aim=6.0),
}
HULL_DOWN_EXP = 0.45       # 차체 은폐(방어 측 IFV 진지): 포탑만 노출


# ---------- 박격포·포병 연막 (ARTILLERY §1-A·1-B·1-F, ARTILLERY_UNITS_1989 §2) — 소대 시험용 ----------
# 파편 수: R50에서 역산(약 5.5·R50², ±20%), 조각 피해 12, 스트레스 기본 = R50 비례(155mm 25m → 9)
FRAG.update({
    "82mm":  ((10.0, 10.0), (440, 660), 12, 3.6),
    "120mm 박격포": ((20.0, 20.0), (1760, 2640), 12, 7.2),     # 107mm M106·120mm 2S12 공통(R50 20m)
})
for _t in COVER_SPALL:                                         # 박격포: 고각으로 엄폐물 뒤에도 떨어짐(시험값)
    COVER_SPALL[_t]["120mm 박격포"] = {"숲": .70, "시가지": .55}[_t]
    COVER_SPALL[_t]["82mm"] = {"숲": .55, "시가지": .40}[_t]
MORTAR = {"E": dict(name="2S12 120mm", tubes=3, shell="120mm 박격포", interval=20.0, volleys=16),
          "W": dict(name="M106A2 107mm", tubes=3, shell="120mm 박격포", interval=20.0, volleys=16)}
MORTAR_SIG0, MORTAR_ADJ, MORTAR_SIG_MIN = 40.0, 0.6, 12.0      # 관측 사격: 첫 일제 σ 40m, 일제마다 ×0.6, 포 고유 산포 하한(시험값)
MORTAR_DANGER_CLOSE = 150.0                                     # 아군이 표적에서 이 거리 안이면 사격 중지(시험값)

# 포병 연막 (ARTILLERY §1-F 표) — 공격 측이 방어선 앞에 선형 차장
ARTY_SMOKE = {"E": dict(name="122mm 3D4", form=3.0, dur=60.0, w=30.0, d=20.0, phos=True, refire=0.6),
              "W": dict(name="155mm M825", form=15.0, dur=240.0, w=150.0, d=50.0, phos=True, refire=0.6)}
ARTY_SMOKE_SIG = 40.0                                           # 관측 사격 첫 일제 오차(연막도 고폭과 같은 정확도)


def phos_thermal_mul(elapsed, dur):
    """인 계열 연막의 열상 배율: 0.4 + 0.5 × (지난 시간 ÷ 지속)^1.5 (ARTILLERY §1-F, 사용자 확정)."""
    return 0.4 + 0.5 * min(1.0, max(0.0, elapsed / dur)) ** 1.5


# ---------- 진지 단계 (FIELD_FORTIFICATION §4 시험값, 2026-12-13 소대 시뮬 연결) ----------
# 0 무방비 / 1 급조 개인호 / 2 개인호 / 3 엄개·교통호 / 4 벙커. 방어 측 보병에만 적용.
FORT_SA = {0: 1.0, 1: .6, 2: .3, 3: .3, 4: .15}                 # 소화기 노출(지형 노출에 곱함)
FORT_KE = {0: 0, 1: 40, 2: 60, 3: 60, 4: 120}                     # 엄폐물 방탄값(지형 값과 큰 쪽)
FORT_GROUND = {0: 1.0, 1: .25 / .35, 2: .1 / .35, 3: .05 / .35, 4: .02 / .35}   # 지면 폭발 파편 — 0단계 엎드림 대비
FORT_AIR = {0: 1.0, 1: .7 / .8, 2: .5 / .8, 3: .05 / .8, 4: .02 / .8}           # 공중폭발·고각(박격포) 파편
FORT_DIRECT_R = 1.0                                               # 호 안에 떨어짐: 이 거리 안 폭발은 3단계 미만이면 방호 없음
FORT_DET = {0: 1.0, 1: 1.0, 2: .8, 3: .7, 4: .6}                  # 발견 배율
FORT_STRESS = {0: 1.0, 1: .9, 2: .8, 3: .7, 4: .6}                # 스트레스 증가 배율(호 안의 안정감, 가정)


# ---------- 진지 구조 피해·포병 고폭 (2026-12-13, BASES_SUPPLY_NETWORK 구조물 피해 규칙의 진지판 — 시험값) ----------
FRAG["203mm"] = ((32.0, 32.0), (4500, 6500), 12, 12.0)                # M110·2S7 고폭(시험값)
FRAG["152mm 콘크리트 관통"] = ((12.0, 12.0), (800, 1200), 12, 7.0)   # 두꺼운 탄체·작은 작약: 파편 적음
POS_HP = {3: 300, 4: 1000}                       # 진지 1개(병사 1명 자리) 덮개/벙커 체력
POS_RED = {3: .10, 4: .18}                       # 재질 감쇄: 흙·통나무 엄개 10%, 콘크리트 벙커 18%
STRUCT_R = 2.0                                   # 기본 구조 피해 반경(포탄별 STRUCT_R_BY 우선)
STRUCT_R_BY = {"82mm": 2.0, "120mm 박격포": 3.0, "125mm HE": 2.0, "155mm": 5.0, "152mm 콘크리트 관통": 4.0, "203mm": 7.0}
# 구조 피해(포탄 1발 직격 기준) · 대구조물 여부 · 콘크리트 관통(감쇄 절반)
SHELL_STRUCT = {
    "82mm": (50, False, False), "120mm 박격포": (110, False, False),
    "125mm HE": (180, False, False), "HEP": (160, False, False), "HEAT": (70, False, False), "HEAT-MP": (90, False, False),
    "155mm": (300, True, False), "152mm 콘크리트 관통": (550, True, True), "203mm": (650, True, False),
    "25mm": (12, False, False), "30mm UOF8": (15, False, False), "30mm UOR6": (12, False, False),
}
COLLAPSE_WOUND = {3: .30, 4: .50}                # 덮개·벙커가 무너질 때 안의 병사 부상 확률
# 직사 관통 효과(사용자 2026-12-13): HEAT는 콘크리트도 뚫지만 안쪽 피해는 작다, HEP는 안쪽 박리(스캐빙)로 어느 정도 피해
DIRECT_INSIDE = {("HEAT", 3): .30, ("HEAT", 4): .30, ("HEAT-MP", 3): .35, ("HEAT-MP", 4): .35, ("HEP", 3): .20, ("HEP", 4): .50}
# HEP/HESH 직사는 영국 120mm L31 HESH·미국 105mm M393A2 HEP(M60A3·M1 선택탄)만. 미·서독 120mm는 HEAT-MP.
ARTY_HE = {"E": dict(name="2S3 152mm", tubes=6, shell="155mm", interval=30.0, volleys=8, sig0=60.0, adj=.7, sigmin=20.0, danger=300.0),
           "W": dict(name="M109A3G 155mm", tubes=6, shell="155mm", interval=30.0, volleys=8, sig0=60.0, adj=.7, sigmin=20.0, danger=300.0),
           "E_H": dict(name="2S7 203mm", tubes=4, shell="203mm", interval=60.0, volleys=6, sig0=70.0, adj=.7, sigmin=25.0, danger=400.0),
           "W_H": dict(name="M110A2 203mm", tubes=4, shell="203mm", interval=60.0, volleys=6, sig0=70.0, adj=.7, sigmin=25.0, danger=400.0),
           "E_CP": dict(name="2S3 152mm 콘크리트 관통", tubes=6, shell="152mm 콘크리트 관통", interval=30.0, volleys=8, sig0=60.0, adj=.7, sigmin=20.0, danger=300.0)}
