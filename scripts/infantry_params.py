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
    "W": [dict(kind="드래곤 II", idx=2, ammo=3, rng=1000, hp=445, guided=True, reload=20.0, vel=100.0, aim=4.0),
          dict(kind="AT4", idx=1, ammo=1, rng=300, hp=375, guided=False, reload=0.0, vel=285.0, aim=4.0),
          dict(kind="AT4", idx=5, ammo=1, rng=300, hp=375, guided=False, reload=0.0, vel=285.0, aim=4.0)],
    "E": [dict(kind="RPG-7 PG-7VL", idx=1, ammo=5, rng=300, hp=390, guided=False, reload=8.0, vel=200.0, aim=5.0),
          dict(kind="RPG-22", idx=3, ammo=1, rng=250, hp=355, guided=False, reload=0.0, vel=133.0, aim=4.0),
          dict(kind="RPG-22", idx=6, ammo=1, rng=250, hp=355, guided=False, reload=0.0, vel=133.0, aim=4.0)],
}
LIGHT_ARMOR_MUL = 1.30                        # 폭발형 탄약 경장갑 피해 배율 (INTERNAL_DAMAGE_LAYOUT)

# IFV 기관포 고폭 (VWI §1) — R50 범위(사용자 확정), 스트레스 기본·파편 피해(시험값)
IFV_HE = {"E": dict(name="BMP-2 30mm 3UOF8", r50=(3.0, 5.0), stress=1.9, frag=15),
          "W": dict(name="M2A2 25mm M792", r50=(2.0, 3.0), stress=1.5, frag=12)}
IFV_HP = {"E": 500, "W": 650}
IFV_FRONT = {"E": (3.15, 2.45), "W": (3.6, 2.97)}
