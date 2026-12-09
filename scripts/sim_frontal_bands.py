#!/usr/bin/env python3
"""정면 교전 통합 시험 도구 — 차체 전면 띠 구역 버전 (게임 설계 검토용, 게임 코드 아님).

정본(값은 사본 — 정본이 바뀌면 함께 고친다):
- 명중·조준점·띠 판정 원칙: archive/library/systems/combat/TWO_STAGE_HIT.md
- 띠 구성·값·고유 도탄·ERA 띠 배치: archive/library/systems/armor/HULL_FRONT_BANDS.md
- 실루엣 치수: archive/library/vehicles/tanks/SILHOUETTE.md
- 관통 피해 곡선 / 근접 비관통 / 강타 사건: APFSDS_DAMAGE_CURVES.md / NEAR_NONPEN_DAMAGE.md / MODULE_CREW_AMMO_INCIDENTS.md §8-A

시험용 가정(정본 아님, 미정 항목):
- 탄착 산포 σ(사격 품질) + 승무원 조준 흔들림 σ_aim = k_aim × 보이는 실루엣 높이, 둘은 상하 방향으로 합성.
- 약점 조준: 식별된 표적에서 숙련도에 따라 조준점을 "내 탄으로 뚫을 수 있는, 보이는 가장 얇은 띠" 중심 쪽으로 이동.
- 조준점 기본 = max(포탑링, 보이는 부분 중앙) (2026-12-10 확정).
- 경사판 명중 시 θ 도탄 무시, 고유 도탄 확률로 대체(KE 기준, HEAT +7%p). 도탄 = 피해 없음, 강타 사건으로 집계하지 않음.
정면 2km·0°, 증가장갑 독립 HP 소모는 생략(스틸브루 띠는 항상 온전한 것으로 가정).
실행: python3 scripts/sim_frontal_bands.py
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

# 포수 사격 능력치 곡선 (승무원 §5-A.1): (능력치, 약점 이동, k_aim)
CURVE_PTS = [(0, 0, .42), (15, 0, .38), (30, .08, .34), (45, .18, .30), (60, .30, .26), (75, .45, .20), (90, .70, .13), (100, .88, .10)]


def skill_params(v):
    for (x0, s0, k0), (x1, s1, k1) in zip(CURVE_PTS, CURVE_PTS[1:]):
        if x0 <= v <= x1:
            t = (v - x0) / (x1 - x0)
            return k0 + t * (k1 - k0), s0 + t * (s1 - s0)
    return CURVE_PTS[-1][2], CURVE_PTS[-1][1]


# 등급 대표값(각 등급 구간 중간쯤)
GRADES = {"일반": 23, "전문": 53, "베테랑": 68, "정예": 83, "최정예": 95}
SKILL = {g: skill_params(v) for g, v in GRADES.items()}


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


# 표적: 실루엣(지상고, 포탑 지붕, 차체 폭, 차체높이비, 포탑폭비), HP,
#   hull_bands: [(이름, 하단 높이비, 상단 높이비, KE, ERA형식, 피복%, 고유도탄KE)] 아래→위 (높이비는 차체 높이 대비)
#   turret: (KE, ERA형식, 피복%) — Stillbrew 포탑은 ERA 대신 추가장갑으로 처리(+KE, 피복%)
TARGETS = {
    "M1A1 HA": dict(sil=(0.48, 2.44, 3.66, .67, .90), hp=1400,
                    hull=[("하부", 0, .62, 380, None, 0, 0), ("경사판", .62, 1, 200, None, 0, .74)],
                    tur=(630, None, 0)),
    "M1": dict(sil=(0.48, 2.37, 3.66, .67, .90), hp=1000,
               hull=[("하부", 0, .62, 360, None, 0, 0), ("경사판", .62, 1, 200, None, 0, .74)],
               tur=(380, None, 0)),
    "Leopard 2A4 C": dict(sil=(0.49, 2.48, 3.70, .60, .76), hp=1200,
                          hull=[("하부", 0, .41, 115, None, 0, 0), ("상부", .41, .78, 310, None, 0, 0), ("경사판", .78, 1, 185, None, 0, .66)],
                          tur=(445, None, 0)),
    "T-80U (1989)": dict(sil=(0.45, 2.20, 3.60, .60, .87), hp=1400,
                         hull=[("하부", 0, .45, 195, None, 0, 0), ("상부", .45, 1, 500, "K5", 90, 0)],
                         tur=(530, "K5", 95)),
    "T-72B (1989)": dict(sil=(0.49, 2.20, 3.59, .61, .83), hp=1200,
                         hull=[("하부", 0, .46, 185, None, 0, 0), ("상부", .46, 1, 465, "K5", 85, 0)],
                         tur=(500, "K5", 85)),
    "T-64B (1984)": dict(sil=(0.50, 2.17, 3.42, .58, .82), hp=1000,
                         hull=[("하부", 0, .42, 175, None, 0, 0), ("상부", .42, 1, 400, None, 0, 0)],
                         tur=(420, None, 0)),
    "Chieftain Mk.10": dict(sil=(0.51, 2.50, 3.50, .61, .71), hp=950,
                            hull=[("하부", 0, .13, 100, None, 0, 0), ("상부", .13, .856, 215, None, 0, 0), ("스틸브루 띠", .856, 1, 415, None, 0, 0)],
                            tur=(285, "SB", 88)),
}
ADDON_TUR = {"SB": 200}  # 스틸브루 포탑 전면 +200 KE (피복 88%, HP 소모 생략)

ROUNDS = {
    "3BM42": (400, 370, "125"), "3BM32": (430, 382, "125"), "3BM26": (375, 372, "125"),
    "M829A1": (555, 380, "120"), "M829": (430, 368, "120"), "DM33A1": (435, 366, "120"),
}
MATCHUPS = [
    ("3BM42", "M1A1 HA"), ("3BM26", "M1"), ("3BM32", "Leopard 2A4 C"),
    ("M829A1", "T-80U (1989)"), ("DM33A1", "T-72B (1989)"), ("M829", "T-64B (1984)"),
    ("3BM42", "Chieftain Mk.10"),
]


WEAK_SKIP = 0.70  # 시험값


def center_pen_ratio(t, gc, ht, roof, W, tw, c, aim, sigma, k_aim, vis_lo, P):
    """중앙 조준 시 명중탄 중 관통 기대 비율(기본 KE, ERA 초기 피복·고유 도탄 반영)."""
    sv = math.sqrt(sigma ** 2 + (k_aim * (roof - vis_lo)) ** 2)
    bx = band(-W / 2, W / 2, sigma)
    tot = pen = 0.0
    for name, a, b, ke, era, cov, ric in t["hull"]:
        lo, hi = max(gc + (ht - gc) * a, c), gc + (ht - gc) * b
        if hi <= lo:
            continue
        p = bx * band(lo - aim, hi - aim, sv)
        add = ERA[era][1] if era in ERA else 0
        pp = (1 - ric) * ((1 - cov / 100) * (P >= ke) + cov / 100 * (P >= ke + add))
        tot += p
        pen += p * pp
    ke, era, cov = t["tur"]
    p = band(-tw / 2, tw / 2, sigma) * band(max(ht, c) - aim, roof - aim, sv)
    add = ERA[era][1] if era in ERA else ADDON_TUR.get(era, 0)
    tot += p
    pen += p * ((1 - cov / 100) * (P >= ke) + cov / 100 * (P >= ke + add))
    return pen / tot if tot else 0.0


def zones(tgt, sigma, cover, skill, P):
    """각 띠·포탑의 착탄 확률. cover: 0=개활지, 'half'=차체 절반, 'hull'=차체 차폐."""
    t = TARGETS[tgt]
    gc, roof, W, rh, rtw = t["sil"]
    ht = gc + (roof - gc) * rh
    tw = W * rtw
    c = {0: 0.0, "half": gc + (ht - gc) * 0.5, "hull": ht}[cover]
    vis_lo = max(gc, c)
    aim = max(ht, (vis_lo + roof) / 2)
    k_aim, shift = SKILL[skill]
    # 약점 조준: 보이는 띠 중 내 탄으로 뚫을 수 있는(기본 KE 기준) 띠 가운데 유효성 최고(도탄 낮음, KE 낮음)
    cands = []
    for name, a, b, ke, era, cov, ric in t["hull"]:
        lo, hi = gc + (ht - gc) * a, gc + (ht - gc) * b
        if hi <= c:
            continue
        if P >= ke:
            cands.append(((1 - ric), -ke, (max(lo, c) + hi) / 2))
    if P >= t["tur"][0]:
        cands.append((1.0, -t["tur"][0], (max(ht, c) + roof) / 2))
    # 약점 조준 발동 조건(2026-12-10 확정): 중앙 조준 시 명중탄의 관통 비율이 WEAK_SKIP 이상이면 이동하지 않음
    if cands and shift > 0 and center_pen_ratio(t, gc, ht, roof, W, tw, c, aim, sigma, k_aim, vis_lo, P) < WEAK_SKIP:
        best = max(cands)
        aim = aim + shift * (best[2] - aim)
    sv = math.sqrt(sigma ** 2 + (k_aim * (roof - vis_lo)) ** 2)
    bx = band(-W / 2, W / 2, sigma)
    out = []
    for name, a, b, ke, era, cov, ric in t["hull"]:
        lo, hi = gc + (ht - gc) * a, gc + (ht - gc) * b
        lo = max(lo, c)
        p = bx * band(lo - aim, hi - aim, sv) if hi > lo else 0.0
        out.append((name, p, ke, era, cov, ric))
    pt = band(-tw / 2, tw / 2, sigma) * band(max(ht, c) - aim, roof - aim, sv)
    out.append(("포탑", pt, t["tur"][0], t["tur"][1], t["tur"][2], 0))
    return out


def run(rnd, tgt, sigma, cover, skill, trials, rng, cap=60):
    P, base, cal = ROUNDS[rnd]
    Z = zones(tgt, sigma, cover, skill, P)
    hp0 = TARGETS[tgt]["hp"]
    phit = sum(z[1] for z in Z)
    share = {z[0]: z[1] / phit if phit else 0 for z in Z}
    kills = shots_sum = 0
    hits = pens = rics = strikes = 0
    for _ in range(trials):
        hp = hp0
        cov = {z[0]: z[4] for z in Z}
        for n in range(1, cap + 1):
            u = rng.random()
            acc = 0.0
            hit = None
            for z in Z:
                acc += z[1]
                if u < acc:
                    hit = z
                    break
            if hit is None:
                continue
            hits += 1
            name, _, R, era, _, ric = hit
            if ric and rng.random() < ric:
                rics += 1
                continue
            if era and rng.random() * 100 < cov[name]:
                if era == "SB":
                    R += ADDON_TUR["SB"]
                else:
                    loss, add = ERA[era]
                    R += add
                    cov[name] = max(0, cov[name] - loss)
            if P >= R:
                pens += 1
                dmg = base * interp((P - R) / P, *CURVES[cal])
            else:
                d = (R - P) / P
                if d < NONPEN["D"]:
                    dmg = base * NONPEN["A"] * inv_sq(d, NONPEN["D"], NONPEN["k"]) if rng.random() < NONPEN["p"] else 0.0
                else:
                    dmg = 0.0
                    strikes += 1
            hp -= dmg
            if hp <= 0:
                kills += 1
                shots_sum += n
                break
    return dict(hit=phit, share=share, pen=pens / hits if hits else 0, ric=rics / hits if hits else 0,
                kill=kills / trials, mean=(shots_sum / kills) if kills else float("nan"))


if __name__ == "__main__":
    rng = random.Random(1989)
    SIG = 0.5
    for rnd, tgt in MATCHUPS:
        print(f"\n## {rnd} → {tgt}  (σ {SIG}m, 2km 정면)")
        for cover, cname in ((0, "개활지"), ("half", "반차폐")):
            for sk in GRADES:
                r = run(rnd, tgt, SIG, cover, sk, 4000, rng)
                sh = " ".join(f"{k} {v*100:.0f}%" for k, v in r["share"].items())
                ms = "-" if r["mean"] != r["mean"] else f"{r['mean']:.1f}"
                print(f"  {cname:<4} 숙련 {sk}: 명중 {r['hit']*100:3.0f}% | {sh} | 관통/명중 {r['pen']*100:3.0f}% 도탄 {r['ric']*100:3.0f}% | 60발내 격파 {r['kill']*100:3.0f}% 평균 {ms}발")
