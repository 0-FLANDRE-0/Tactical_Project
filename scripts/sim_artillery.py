#!/usr/bin/env python3
"""포병 대 차량 시험 (게임 설계 검토용, 게임 코드 아님) — 2026-12-11. 규칙: archive/library/systems/artillery/ARTILLERY.md §1-A~1-C.

표적: 같은 형식 4대, 가로 일렬 50m 간격, 정지. 조준점 = 대열 중심.
사격 임무: 포대 일제를 3회. 일제마다 조준점 오차 1회 + 탄마다 포 고유 산포.
- 좌표 사격: 조준점 오차 σ 80m 고정.
- 관측 사격: 첫 일제 σ 60m, 이후 일제마다 ×0.6(일반 유닛 관측).
판정(포탄마다 각 차량):
- 직격(차량 윗면 3.2 × 6.8m 안): 상부 CE ≤ 직격 기준이면 직격 피해, 아니면 외부 모듈 확률 2배.
- 근접: 파편 CE(r) = 최대 × (1 − (r/3R50)^n) > 측면 CE면 HP 피해 = 근접 기본 피해 × P(r), P(r) = 2^(−(r/R50)²).
  외부 모듈(관측·조준경·기관총·주행장치) 각 0.3 × P(r).
실행: python3 scripts/sim_artillery.py
"""
import math
import random

# 탄: R50, 최대 파편 CE, n, 근접 기본 피해, 직격 상부 기준 CE, 직격 피해, 포 고유 산포 비율
SHELL = {
    "120mm 박격포": (20, 20, 1.5, 70, 25, 180, .005),
    "122mm 곡사포": (20, 20, 1.5, 100, 25, 200, .003),
    "152mm": (24, 28, 2.0, 100, 40, 290, .0025),
    "155mm": (25, 30, 2.0, 100, 40, 300, .0025),
    "203mm": (34, 40, 2.5, 140, 50, 420, .0025),
    "122mm 로켓(BM-21)": (25, 22, 1.5, 100, 30, 220, .01),
}
# 차량: 측면 CE, 상부 CE, HP
VEH = {
    "M113A2": (15, 10, 400),
    "BMP-2": (20, 5, 500),
    "M2/M2A1 브래들리": (35, 15, 550),
    "M2A2 브래들리": (65, 20, 650),
    "T-72B(1989)": (180, 40, 1200),
}
# 임무: (탄, 포 수(일제당 발수), 일제 횟수, 사거리 m)
MISSION = {
    "155mm 포대 6문 × 3일제 (10km)": ("155mm", 6, 3, 10000),
    "152mm 포대 6문 × 3일제 (10km)": ("152mm", 6, 3, 10000),
    "122mm 포대 6문 × 3일제 (10km)": ("122mm 곡사포", 6, 3, 10000),
    "203mm 포대 4문 × 3일제 (15km)": ("203mm", 4, 3, 15000),
    "120mm 박격포 6문 × 3일제 (4km)": ("120mm 박격포", 6, 3, 4000),
    "BM-21 1대 40발 × 1일제 (15km)": ("122mm 로켓(BM-21)", 40, 1, 15000),
}


def frag_ce(sh, r):
    R50, mx, n = SHELL[sh][:3]
    return 0.0 if r >= 3 * R50 else mx * (1 - (r / (3 * R50)) ** n)


def p_hit(sh, r):
    R50 = SHELL[sh][0]
    return 0.0 if r >= 3 * R50 else 2 ** (-(r / R50) ** 2)


def run(mission, veh, observed, N=3000, seed=1989):
    rng = random.Random(seed)
    sh, guns, salvos, rng_m = MISSION[mission]
    R50, mx, n, near, top_th, direct, disp = SHELL[sh]
    side, top, hp0 = VEH[veh]
    sg = disp * rng_m
    kills = hp_lost = mods = direct_hits = mob = 0.0
    for _ in range(N):
        pos = [(-75 + 50 * i, 0.0) for i in range(4)]
        hp = [hp0] * 4
        modc = [0] * 4
        mobk = [False] * 4
        aim = 60.0 if observed else 80.0
        for s in range(salvos):
            ax, ay = rng.gauss(0, aim), rng.gauss(0, aim)
            for _g in range(guns):
                bx, by = ax + rng.gauss(0, sg), ay + rng.gauss(0, sg)
                for i, (vx, vy) in enumerate(pos):
                    dx, dy = bx - vx, by - vy
                    if abs(dx) <= 1.6 and abs(dy) <= 3.4:
                        direct_hits += 1
                        if top <= top_th:
                            hp[i] -= direct
                        else:
                            for _m in range(4):
                                if rng.random() < .6:
                                    modc[i] += 1
                        continue
                    r = math.hypot(dx, dy)
                    p = p_hit(sh, r)
                    if p <= 0:
                        continue
                    if frag_ce(sh, r) > side:
                        hp[i] -= near * p
                    for m in range(4):
                        if rng.random() < .3 * p:
                            modc[i] += 1
                            if m == 3:
                                mobk[i] = mobk[i] or rng.random() < .3
            if observed:
                aim *= .6
        kills += sum(h <= 0 for h in hp)
        hp_lost += sum(min(hp0, hp0 - h) for h in hp) / (4 * hp0)
        mods += sum(modc)
        mob += sum(mobk)
    return kills / N, hp_lost / N, mods / N, direct_hits / N, mob / N


if __name__ == "__main__":
    for observed in (True, False):
        print(f"\n### {'관측 사격(조정)' if observed else '좌표 사격(비관측)'} — 4대 대열 기준, 회당 평균")
        print("| 임무 | 표적 | 격파(4대 중) | HP 손실 평균 | 외부 모듈 손상 횟수 | 기동 불능 | 직격 |")
        print("|---|---|---:|---:|---:|---:|---:|")
        for ms in MISSION:
            for v in VEH:
                k, h, m, d, mb = run(ms, v, observed)
                print(f"| {ms} | {v} | {k:.2f} | {h*100:.0f}% | {m:.1f} | {mb:.2f} | {d:.2f} |")
