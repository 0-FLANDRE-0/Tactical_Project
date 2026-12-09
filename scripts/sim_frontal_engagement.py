#!/usr/bin/env python3
"""정면 교전 통합 시험 도구 (게임 설계 검토용, 게임 코드 아님).

엮는 규칙 (값은 정본에서 옮긴 사본 — 정본이 바뀌면 함께 고친다):
- 산포 기반 명중·차체/포탑 배분: systems/combat/TWO_STAGE_HIT.md (2026-12-09 사용자 방향)
  조준점 = 포탑링(차체 상면) 높이 중앙, 2D 정규 산포 σ(좌우·상하 동일). σ 산출식은 미정이라 σ를 직접 바꿔 본다.
- 실루엣 박스: vehicles/tanks/SILHOUETTE.md (계열 비율 × 차량 공개 제원)
- 지형 차폐: 차폐 높이 아래 착탄 = 지형 피탄(빗나감). 지상고 공간 착탄도 빗나감.
- 장갑·ERA: 1989 국가별 정본 / 관통 피해 곡선: APFSDS_DAMAGE_CURVES.md
- 근접 비관통: NEAR_NONPEN_DAMAGE.md (KE D=5%, k=30, A=60%, 사건 50%)
- 강타 사건: MODULE_CREW_AMMO_INCIDENTS.md §8-A (HP 없음, 발생 횟수만 집계)
정면 2km·0°, 경사 보정 없음.
실행: python3 scripts/sim_frontal_engagement.py [--lfp] [--visible]
  --lfp: 차체 하부 띠 구역 사용(하부 KE는 임시값), --visible: 차폐 시 보이는 부분 중앙 조준
"""
import math
import random

CURVES = {
    "120": ([0, .071429, .142857, .714286, .857143, .93], [.65, 1.05, 1.08, .65, .35, .20]),
    "125": ([0, .09, .18, .77, .90, .96], [.65, 1.04, 1.07, .65, .35, .25]),
    "105": ([0, .06, .12, .65, .80, .90], [.65, 1.02, 1.05, .65, .35, .15]),
}
NONPEN = dict(D=.05, k=30, A=.60, p=.50)
ERA = {"K1": (8, 5), "K5": (15, 120)}  # APFSDS 피복 지점 소모 %p, 추가 KE


def interp(x, xs, ys):
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            return ys[i] + (x - xs[i]) / (xs[i + 1] - xs[i]) * (ys[i + 1] - ys[i])
    return ys[0]


def inv_sq(d, D, k):
    if d >= D:
        return 0.0
    g = lambda x: 1 / (1 + k * x) ** 2
    return (g(d) - g(D)) / (1 - g(D))


def Phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def band(a, b, s):
    return max(0.0, Phi(b / s) - Phi(a / s))


# 표적: 지상고, 포탑 지붕, 차체 폭, 계열 차체높이비, 포탑폭비, HP, 차체 KE, 포탑 KE, ERA, 차체 피복, 포탑 피복
TARGETS = {
    "M1A1 HA": (0.48, 2.44, 3.66, .67, .90, 1400, 380, 630, None, 0, 0),
    "M1": (0.48, 2.37, 3.66, .67, .90, 1000, 360, 380, None, 0, 0),
    "Leopard 2A4 C": (0.49, 2.48, 3.70, .60, .76, 1200, 310, 445, None, 0, 0),
    "T-80U (1989)": (0.45, 2.20, 3.60, .60, .87, 1400, 500, 530, "K5", 90, 95),
    "T-72B (1989)": (0.49, 2.20, 3.59, .61, .83, 1200, 465, 500, "K5", 85, 85),
    "T-64B (1984)": (0.50, 2.17, 3.42, .58, .82, 1000, 400, 420, None, 0, 0),
}
# 탄: 2km 0° KE, 기본 피해, 구경 곡선
ROUNDS = {
    "3BM42": (400, 370, "125"), "3BM32": (430, 382, "125"), "3BM26": (375, 372, "125"),
    "M829A1": (555, 380, "120"), "M829": (430, 368, "120"), "DM33A1": (435, 366, "120"),
}
# 차체 하부(띠 구역): 표적별 하부 높이비(SILHOUETTE 측정), 하부 KE(임시값). ERA는 상부에만.
LFP = {
    "M1A1 HA": (.62, 250), "M1": (.62, 250), "Leopard 2A4 C": (.41, 250),
    "T-80U (1989)": (.45, 200), "T-72B (1989)": (.46, 200), "T-64B (1984)": (.42, 200),
}
USE_LFP = False
MATCHUPS = [
    ("3BM42", "M1A1 HA"), ("M829A1", "T-80U (1989)"), ("3BM32", "Leopard 2A4 C"),
    ("DM33A1", "T-72B (1989)"), ("M829", "T-64B (1984)"), ("3BM26", "M1"),
]
SIGMAS = [0.3, 0.6, 1.0]
AIM_RULE = "max"  # "max": max(포탑링, 보이는 부분 중앙) — 2026-12-10 확정 / "ring": 포탑링 고정 / "visible": 차폐 시 보이는 부분 중앙
COVERS = [("개활지", 0.0), ("반차폐", None), ("차체 차폐", "hull")]  # None=차체 높이 절반


def geometry(t, sigma, cover):
    gc, roof, W, rh, rtw = t[:5]
    ht = gc + (roof - gc) * rh
    tw = W * rtw
    if cover == "hull":
        c = ht
    elif cover is None:
        c = gc + (ht - gc) * 0.5
    else:
        c = 0.0
    vis_c = (max(gc, c) + roof) / 2
    if AIM_RULE == "max":
        aim = max(ht, vis_c)
    else:
        aim = ht if AIM_RULE == "ring" or c == 0.0 else vis_c
    bx = band(-W / 2, W / 2, sigma)
    pt = band(-tw / 2, tw / 2, sigma) * band(max(ht, c) - aim, roof - aim, sigma)
    if not USE_LFP:
        ph = bx * band(max(gc, c) - aim, ht - aim, sigma) if c < ht else 0.0
        return 0.0, ph, pt
    nose = gc + (ht - gc) * LFP_R
    pl = bx * band(max(gc, c) - aim, nose - aim, sigma) if c < nose else 0.0
    pu = bx * band(max(nose, c) - aim, ht - aim, sigma) if c < ht else 0.0
    return pl, pu, pt


def run(rnd, tgt, sigma, cover, trials, rng, cap=60):
    P, base, cal = ROUNDS[rnd]
    t = TARGETS[tgt]
    hp0, Rh, Rt, era, ch, ct = t[5:]
    global LFP_R
    LFP_R, lfp_ke = LFP.get(tgt, (0.0, 0))
    pl, ph, pt = geometry(t, sigma, cover)
    kills = shots_sum = k10 = 0
    pen_hits = hits = strike = lfp_hits = 0
    dmg_total = 0.0
    for _ in range(trials):
        hp, cov = hp0, {"h": ch, "t": ct}
        for n in range(1, cap + 1):
            u = rng.random()
            if u >= pl + ph + pt:
                continue
            hits += 1
            z = "l" if u < pl else ("h" if u < pl + ph else "t")
            R = {"l": lfp_ke, "h": Rh, "t": Rt}[z]
            if z == "l":
                lfp_hits += 1
            if era and z != "l" and rng.random() * 100 < cov[z]:
                loss, add = ERA[era]
                R += add
                cov[z] = max(0, cov[z] - loss)
            if P >= R:
                pen_hits += 1
                dmg = base * interp((P - R) / P, *CURVES[cal])
            else:
                d = (R - P) / P
                if d < NONPEN["D"]:
                    dmg = base * NONPEN["A"] * inv_sq(d, NONPEN["D"], NONPEN["k"]) if rng.random() < NONPEN["p"] else 0.0
                else:
                    dmg = 0.0
                    strike += 1
            dmg_total += dmg
            hp -= dmg
            if hp <= 0:
                kills += 1
                shots_sum += n
                k10 += n <= 10
                break
    return dict(
        hit=pl + ph + pt, hull_share=(pl + ph) / (pl + ph + pt) if pl + ph + pt else 0,
        lfp_share=pl / (pl + ph + pt) if pl + ph + pt else 0,
        pen_per_hit=pen_hits / hits if hits else 0, strike_per_hit=strike / hits if hits else 0,
        k10=k10 / trials, mean_shots=(shots_sum / kills) if kills else float("nan"), kill=kills / trials,
    )


LFP_R = 0.0

if __name__ == "__main__":
    import sys
    if "--lfp" in sys.argv:
        USE_LFP = True
    if "--visible" in sys.argv:
        AIM_RULE = "visible"
    rng = random.Random(1989)
    for rnd, tgt in MATCHUPS:
        print(f"\n## {rnd} → {tgt}")
        print(f"{'σ':>5} {'차폐':<8}{'명중':>6}{'차체비':>7}{'하부비':>7}{'관통/명중':>9}{'강타/명중':>9}{'10발내 격파':>10}{'평균 발사수':>10}")
        for s in SIGMAS:
            for cname, c in COVERS:
                r = run(rnd, tgt, s, c, 6000, rng)
                ms = "  -" if r["mean_shots"] != r["mean_shots"] else f"{r['mean_shots']:.1f}"
                print(f"{s:>5} {cname:<8}{r['hit']*100:5.0f}%{r['hull_share']*100:6.0f}%{r['lfp_share']*100:6.0f}%{r['pen_per_hit']*100:8.0f}%"
                      f"{r['strike_per_hit']*100:8.0f}%{r['k10']*100:9.0f}%{ms:>10}")
