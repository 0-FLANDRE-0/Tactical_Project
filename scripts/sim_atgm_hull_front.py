#!/usr/bin/env python3
"""ATGM → 전차 차체 전면 관통 확률 시험 (게임 설계 검토용, 게임 코드 아님).

2026-12-10 사용자 합의 규칙:
- 신관 작동 곡선(일반 면): 공격 방향 각도가 안정각 이하면 정상, 넘으면 선형으로 불발 증가.
  정면 사격(θ≈0°)에서는 일반 면 불발이 없으므로 이 시험에서는 경사판 띠만 불발이 생긴다.
- 경사판 ATGM 불발 = 경사판 HEAT 고유 도탄값 × 세대 계수(구형 1.0 / 2세대 0.25 / 헬파이어 0.15)
  × 헬기 발사 0.4 × 내리꽂는 각도 배율(0° 1.0 → 15° 0.5 → 30°+ 0.1).
- 두께 배율(내리꽂는 각도): 극경사(경사판 띠) 1.0/0.80/0.65/0.55(0/10/20/30°+),
  경사 상부 1.0/0.90/0.80/0.72, 레오2 상부 띠·모든 하부 띠는 적용 안 함.
- 내리꽂는 각도: 지령유도 = atan(고도/거리), 헬파이어 고정 25°.
시험 가정: 차체 전면 명중 지점은 높이 띠 비율대로 균등(정밀 조준의 경사판 집중은 반영 안 함).
ERA·증가장갑 미반영(소련 전차 상부 값은 기본값). 결과 = 차체 전면 명중 1발이 관통할 확률.
실행: python3 scripts/sim_atgm_hull_front.py
"""
import math

# 띠: (이름, 높이비, CE, 분류, 경사판 HEAT 고유 도탄)
TANK = {
    "M1A1": [("하부", .62, 740, None, 0), ("경사판", .38, 350, "극경사", .81)],
    "Leo 2A4": [("하부", .41, 235, None, 0), ("상부", .37, 580, None, 0), ("경사판", .22, 255, "극경사", .73)],
    "T-72B(1989)": [("하부", .46, 215, None, 0), ("상부", .54, 620, "경사", 0)],
    "T-80U(1989)": [("하부", .45, 245, None, 0), ("상부", .55, 690, "경사", 0)],
}
ATGM = {  # CE, 세대 계수
    "MILAN 2": (680, .25), "TOW 2": (880, .25), "콩쿠르스": (600, .25), "파곳": (400, .25),
    "말륫카-M": (400, 1.0), "슈투름(9M114M)": (635, .25), "팔랑가(9M17P)": (600, 1.0), "헬파이어": (1100, .15),
}
THICK = {"극경사": ([0, 10, 20, 30], [1, .80, .65, .55]), "경사": ([0, 10, 20, 30], [1, .90, .80, .72])}


def lin(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


def p_pen(tank, msl, heli=False, dive=0.0):
    ce, gen = ATGM[msl]
    tot = 0.0
    for name, w, R, cls, g_heat in TANK[tank]:
        dud = 0.0
        if cls == "극경사":
            dud = g_heat * gen * (.4 if heli else 1.0) * lin(dive, [0, 15, 30], [1, .5, .1])
        Reff = R * (lin(dive, *THICK[cls]) if cls else 1.0)
        tot += w * (1 - dud) * (1.0 if ce > Reff else 0.0)
    return tot


CASES = [
    ("지상 발사", False, 0.0),
    ("헬기 지형비행(30m, 3km)", True, math.degrees(math.atan(30 / 3000))),
    ("헬기 고도 300m, 1km", True, math.degrees(math.atan(300 / 1000))),
    ("헬파이어(25°)", True, 25.0),
]

if __name__ == "__main__":
    for tank in TANK:
        print(f"\n### {tank} 차체 전면 명중 1발 관통 확률")
        print("| 미사일 | " + " | ".join(c[0] for c in CASES) + " |")
        print("|---|" + "---:|" * len(CASES))
        for msl in ATGM:
            cells = []
            for lab, heli, dive in CASES:
                if msl == "헬파이어" and lab != "헬파이어(25°)":
                    cells.append("—")
                    continue
                if msl != "헬파이어" and lab == "헬파이어(25°)":
                    cells.append("—")
                    continue
                if msl in ("MILAN 2", "콩쿠르스", "파곳", "말륫카-M") and heli:
                    cells.append("—")
                    continue
                cells.append(f"{p_pen(tank, msl, heli, dive)*100:.0f}%")
            print(f"| {msl} | " + " | ".join(cells) + " |")
