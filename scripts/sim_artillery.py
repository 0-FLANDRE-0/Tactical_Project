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
    # 2026-12-11 사용자 확정: 직격 피해 = 360 × (TNT 환산 작약 kg)^(1/3) (125mm 3OF19 512 · 3OF26 612에 맞춤),
    # 근접 최대 = 직격 × 0.3, 고폭 관통(직격 상부 기준 CE) = 155mm 60 기준 세제곱근 비율
    "120mm 박격포": (20, 20, 1.5, 155, 47, 520, .005),
    "122mm 곡사포": (20, 20, 1.5, 165, 49, 555, .003),
    "152mm": (24, 28, 2.0, 195, 58, 650, .0025),
    "155mm": (25, 30, 2.0, 200, 60, 675, .0025),
    "203mm": (34, 40, 2.5, 275, 82, 915, .0025),
    "122mm 로켓(BM-21)": (25, 22, 1.5, 200, 59, 670, .01),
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
        aim = 40.0 if observed else 50.0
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


if __name__ == "__main__" and not ({"dpicm", "stress", "tbm"} & set(__import__("sys").argv)):
    for observed in (True, False):
        print(f"\n### {'관측 사격(조정)' if observed else '좌표 사격(비관측)'} — 4대 대열 기준, 회당 평균")
        print("| 임무 | 표적 | 격파(4대 중) | HP 손실 평균 | 외부 모듈 손상 횟수 | 기동 불능 | 직격 |")
        print("|---|---|---:|---:|---:|---:|---:|")
        for ms in MISSION:
            for v in VEH:
                k, h, m, d, mb = run(ms, v, observed)
                print(f"| {ms} | {v} | {k:.2f} | {h*100:.0f}% | {m:.1f} | {mb:.2f} | {d:.2f} |")


# ---- DPICM / 자탄 (ARTILLERY.md §1-E, 2026-12-11 초안) ----
# 탄: (일제당 탄 수 기본, 자탄 수, 패턴 반축 a,b m, 자탄 상부 CE, 자탄 관통 피해 HP, 치명 사고 확률, 불발률, 포 산포 비율)
DPICM = {
    "155mm M483A1 (자탄 88)": (88, 50, 50, 65, 60, .03, .03, .0025),
    "152mm 3-O-23 (자탄 42, 잠정)": (42, 45, 45, 60, 55, .03, .05, .0025),
    "MLRS M26 (자탄 644)": (644, 100, 50, 85, 70, .04, .05, .01),
}
FOOT = {"M113A2": (2.7, 4.9), "BMP-2": (3.2, 6.7), "M2/M2A1 브래들리": (3.2, 6.5), "M2A2 브래들리": (3.2, 6.5), "T-72B(1989)": (3.6, 6.9)}
ROOF_ERA = {"T-72B(1989)": .35}   # UPPER_ARMOR: K5 지붕 피복 35%, +460 CE


def run_dpicm(kind, rounds, salvos, rng_m, veh, observed, N=3000, seed=7):
    rng = random.Random(seed)
    nsub, a, b, ce, dmg, fatal, dud, disp = DPICM[kind]
    side, top, hp0 = VEH[veh]
    fw, fl = FOOT[veh]
    kills = pens = 0.0
    for _ in range(N):
        pos = [(-75 + 50 * i, 0.0) for i in range(4)]
        hp = [hp0] * 4
        dead = [False] * 4
        aim = 40.0 if observed else 50.0
        for _s in range(salvos):
            ax, ay = rng.gauss(0, aim), rng.gauss(0, aim)
            for _r in range(rounds):
                cx, cy = ax + rng.gauss(0, disp * rng_m), ay + rng.gauss(0, disp * rng_m)
                for i, (vx, vy) in enumerate(pos):
                    # 차량 윗면에 떨어지는 자탄 수 ≈ 자탄 수 × (윗면 넓이 / 패턴 넓이), 차량이 패턴 안일 때
                    if ((vx - cx) / a) ** 2 + ((vy - cy) / b) ** 2 > 1:
                        continue
                    lam = nsub * (1 - dud) * fw * fl / (math.pi * a * b)
                    k = 0
                    L, p = math.exp(-lam), 1.0   # 포아송
                    u = rng.random()
                    while True:
                        p *= rng.random()
                        if p < L:
                            break
                        k += 1
                    for _h in range(k):
                        c = top + (460 if rng.random() < ROOF_ERA.get(veh, 0) else 0)
                        if ce > c:
                            pens += 1
                            hp[i] -= dmg
                            if rng.random() < fatal:
                                dead[i] = True
            if observed:
                aim *= .6
        kills += sum(d or h <= 0 for d, h in zip(dead, hp))
    return kills / N, pens / N


def dpicm_table():
    print("\n### DPICM 자탄 — 4대 대열, 관측 / 좌표 사격 (격파 · 자탄 관통 횟수, 회당)")
    print("| 임무 | M113A2 | BMP-2 | M2A2 | T-72B(1989) |\n|---|---|---|---|---|")
    for lab, kind, rounds, salvos, rng_m in (("155mm DPICM 6문 × 3일제 (10km)", "155mm M483A1 (자탄 88)", 6, 3, 10000),
                                             ("152mm 자탄탄 6문 × 3일제 (10km)", "152mm 3-O-23 (자탄 42, 잠정)", 6, 3, 10000),
                                             ("MLRS 1대 12발 (25km)", "MLRS M26 (자탄 644)", 12, 1, 25000)):
        cells = []
        for v in ("M113A2", "BMP-2", "M2A2 브래들리", "T-72B(1989)"):
            k1, p1 = run_dpicm(kind, rounds, salvos, rng_m, v, True)
            k0, p0 = run_dpicm(kind, rounds, salvos, rng_m, v, False)
            cells.append(f"{k1:.2f} · {p1:.1f} / {k0:.2f} · {p0:.1f}")
        print(f"| {lab} | " + " | ".join(cells) + " |")


if __name__ == "__main__" and "dpicm" in __import__("sys").argv:
    dpicm_table()


# ---- 포격 스트레스 (MODULE_CREW_AMMO_INCIDENTS §8-B 초안, 2026-12-11) ----
ST_BASE = {"120mm 박격포": 6.75, "122mm 곡사포": 6.75, "152mm": 9, "155mm": 9, "203mm": 13.5, "122mm 로켓(BM-21)": 6.75}  # 2.25배(사용자 확정)
ST_CAP = 79   # 포격만으로는 동요(79)까지 — 공황은 관통·부상 같은 실제 피해가 있어야


def run_stress(mission, observed, N=2000, seed=11, buttoned=1.0):
    rng = random.Random(seed)
    sh, guns, salvos, rng_m = MISSION[mission]
    R50 = SHELL[sh][0]
    sg = SHELL[sh][6] * rng_m
    out = []
    for _ in range(N):
        pos = [(-75 + 50 * i, 0.0) for i in range(4)]
        st = [0.0] * 4
        aim = 40.0 if observed else 50.0
        for _s in range(salvos):
            ax, ay = rng.gauss(0, aim), rng.gauss(0, aim)
            for _g in range(guns):
                bx, by = ax + rng.gauss(0, sg), ay + rng.gauss(0, sg)
                for i, (vx, vy) in enumerate(pos):
                    r = math.hypot(bx - vx, by - vy)
                    near = 1.0 if r <= R50 else max(0.0, 1 - (r - R50) / (2 * R50))
                    rocket = "로켓" in sh
                    sur = 2 if ((not rocket and _s == 0) or (rocket and _g < guns * .25)) else 1  # 기습 ×2
                    if near > 0 and st[i] < ST_CAP:
                        st[i] = min(ST_CAP, st[i] + ST_BASE[sh] * near * buttoned * sur)
            if observed:
                aim *= .6
        out.extend(st)
    out.sort()
    n = len(out)
    stage = lambda x: 0 if x < 20 else 1 if x < 40 else 2 if x < 60 else 3  # noqa: E731
    dist = [sum(stage(x) == k for x in out) / n for k in range(4)]
    return sum(out) / n, out[n // 2], dist


if __name__ == "__main__" and "stress" in __import__("sys").argv:
    print("| 임무 | 관측 사격: 평균 · 중앙값 · 단계 분포(안정/긴장/불안/동요) | 좌표 사격 | 해치 연 차량(×1.5), 관측 |")
    print("|---|---|---|---|")
    for ms in MISSION:
        a = run_stress(ms, True)
        b = run_stress(ms, False)
        c = run_stress(ms, True, buttoned=1.5)
        f = lambda r: f"{r[0]:.0f} · {r[1]:.0f} · " + "/".join(f"{x*100:.0f}" for x in r[2])  # noqa: E731
        print(f"| {ms} | {f(a)} | {f(b)} | {f(c)} |")
    # 대대 집중(18문 × 3)
    MISSION["155mm 대대 18문 × 3일제 (10km)"] = ("155mm", 18, 3, 10000)
    MISSION["122mm 대대 18문 × 3일제 (10km)"] = ("122mm 곡사포", 18, 3, 10000)
    for ms in ("155mm 대대 18문 × 3일제 (10km)", "122mm 대대 18문 × 3일제 (10km)"):
        a = run_stress(ms, True); b = run_stress(ms, False); c = run_stress(ms, True, buttoned=1.5)
        f = lambda r: f"{r[0]:.0f} · {r[1]:.0f} · " + "/".join(f"{x*100:.0f}" for x in r[2])  # noqa: E731
        print(f"| {ms} | {f(a)} | {f(b)} | {f(c)} |")


# ---- 전술 미사일 (ARTILLERY §1-I 초안, 2026-12-11) ----
# 고폭 탄두: (R50, 최대 파편 CE, n, 근접 기본 피해, 직격 반경 m, 직격 상부 기준 CE, 직격 피해, CEP m)
TBM_HE = {
    "루나-M 9M21F 고폭": (80, 40, 2.5, 630, 15, 187, 2100, 400),      # 작약 약 200kg 추정
    "토치카 9N123F 고폭": (75, 40, 2.5, 590, 15, 175, 1960, 150),     # 작약 162.5kg
    "토치카-U 9N123F 고폭": (75, 40, 2.5, 590, 15, 175, 1960, 95),
    "스커드-B 고폭": (120, 45, 2.5, 960, 20, 284, 3200, 450),         # 작약 약 700kg 추정
}
# 자탄 탄두: (자탄 수, 패턴 반경 m, 자탄 R50, 자탄 최대 CE, n, 근접 기본 피해, CEP m)
TBM_CL = {
    "토치카 9N123K 자탄 50": (50, 90, 10, 12, 1.0, 60, 150),
    "랜스 M251 자탄 836": (836, 410, 6, 8, 1.0, 40, 150),
}
VEH_T = dict(VEH, **{"트럭(무장갑)": (0, 0, 150)})


def layout(kind, rng):
    if kind == "line":   # 4대 일렬 50m (포병 시험과 같음)
        return [(-75 + 50 * i, 0.0) for i in range(4)]
    return [(rng.uniform(-150, 150), rng.uniform(-75, 75)) for _ in range(10)]   # 중대 10대, 300 × 150m


def run_tbm(wh, veh, lay, N=3000, seed=23):
    rng = random.Random(seed)
    side, top, hp0 = VEH_T[veh]
    kills = hp_lost = mods = 0.0
    for _ in range(N):
        pos = layout(lay, rng)
        hp = [hp0] * len(pos)
        modc = 0
        if wh in TBM_HE:
            R50, mx, n, near, rd, top_th, direct, cep = TBM_HE[wh]
            sig = math.hypot(cep / 1.1774, 50)
            bx, by = rng.gauss(0, sig), rng.gauss(0, sig)
            for i, (vx, vy) in enumerate(pos):
                r = math.hypot(bx - vx, by - vy)
                if r <= rd:
                    if top <= top_th:
                        hp[i] -= direct
                    else:
                        modc += 4
                    continue
                if r >= 3 * R50:
                    continue
                p = 2 ** (-(r / R50) ** 2)
                if mx * (1 - (r / (3 * R50)) ** n) > side:
                    hp[i] -= near * p
                modc += sum(rng.random() < .3 * p for _m in range(4))
        else:
            nsub, rad, R50, mx, n, near, cep = TBM_CL[wh]
            sig = math.hypot(cep / 1.1774, 50)
            cx, cy = rng.gauss(0, sig), rng.gauss(0, sig)
            for _b in range(nsub):
                a, rr = rng.uniform(0, 2 * math.pi), rad * math.sqrt(rng.random())
                bx, by = cx + rr * math.cos(a), cy + rr * math.sin(a)
                for i, (vx, vy) in enumerate(pos):
                    dx, dy = bx - vx, by - vy
                    if abs(dx) > 3 * R50 or abs(dy) > 3 * R50:
                        continue
                    r = math.hypot(dx, dy)
                    if r >= 3 * R50:
                        continue
                    p = 2 ** (-(r / R50) ** 2)
                    if mx * (1 - (r / (3 * R50)) ** n) > side:
                        hp[i] -= near * p
                    modc += sum(rng.random() < .3 * p for _m in range(4))
        kills += sum(h <= 0 for h in hp)
        hp_lost += sum(min(hp0, hp0 - h) for h in hp) / (len(pos) * hp0)
        mods += modc
    return kills / N, hp_lost / N, mods / N


def tbm_table():
    for lay, lab in (("line", "4대 일렬 50m"), ("coy", "중대 10대 300 × 150m")):
        print(f"\n### 전술 미사일 1발 — {lab} (격파 · HP 손실 · 외부 모듈 손상 횟수, 회당)")
        vs = ("트럭(무장갑)", "M113A2", "BMP-2", "M2A2 브래들리", "T-72B(1989)")
        print("| 탄두 | " + " | ".join(vs) + " |\n|---|" + "---|" * len(vs))
        for wh in list(TBM_HE) + list(TBM_CL):
            cells = []
            for v in vs:
                k, h, m = run_tbm(wh, v, lay, N=1500 if wh == "랜스 M251 자탄 836" else 3000)
                cells.append(f"{k:.2f} · {h*100:.0f}% · {m:.1f}")
            print(f"| {wh} | " + " | ".join(cells) + " |")


if __name__ == "__main__" and "tbm" in __import__("sys").argv:
    tbm_table()
