#!/usr/bin/env python3
"""근접 비관통 피해 규칙 시험 도구 (게임 설계 검토용, 게임 코드 아님).

정본: archive/library/systems/combat/NEAR_NONPEN_DAMAGE.md
정면 2km·0°, 차체:포탑 55:45(평지 잠정), ERA 피복·APFSDS 소모 반영.
규칙 적용 전/후의 격파 소요 명중 수를 몬테카를로로 비교한다.
NONPEN·CASES 값은 정본에서 옮겨 적은 사본이며, 정본이 바뀌면 함께 고친다.
실행: python3 scripts/sim_near_nonpen.py
"""
import random

# 관통 시 피해 배율 곡선 (정본 APFSDS_DAMAGE_CURVES)
CURVES = {
    "105": ([0, .06, .12, .65, .80, .90], [.65, 1.02, 1.05, .65, .35, .15]),
    "120": ([0, .071429, .142857, .714286, .857143, .93], [.65, 1.05, 1.08, .65, .35, .20]),
    "125": ([0, .09, .18, .77, .90, .96], [.65, 1.04, 1.07, .65, .35, .25]),
}


def interp(x, xs, ys):
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[0]


def inv_sq(d, D, k):
    if d >= D:
        return 0.0
    g = lambda x: 1 / (1 + k * x) ** 2
    return (g(d) - g(D)) / (1 - g(D))


# 비관통 근접 피해 시험값
NONPEN = {"KE": dict(D=.05, k=30, A=.60, p=.50), "HEAT": dict(D=.03, k=100, A=.40, p=.50)}
HULL_SHARE = 0.55
ERA = {  # 형식: (APFSDS 피복 지점 소모 %p, 추가 KE)
    "K1": (8, 5), "K5": (15, 120),
}

# (라벨, 탄 종류, 구경곡선, 관통력, 기본피해, 표적, HP, 차체R, 포탑R, ERA형식, 차체피복, 포탑피복)
CASES = [
    ("M829 → T-72B(1985)", "KE", "120", 430, 368, 1100, 450, 500, "K1", 90, 90),
    ("DM33A1 → T-72B(1985)", "KE", "120", 435, 366, 1100, 450, 500, "K1", 90, 90),
    ("M833 → T-72A(1983)", "KE", "105", 375, 347, 1000, 385, 420, None, 0, 0),
    ("3BM26 → M1", "KE", "125", 375, 372, 1000, 360, 380, None, 0, 0),
    ("3BM32 → Leopard 2A4 C", "KE", "125", 430, 382, 1200, 310, 445, None, 0, 0),
    ("3BM32 → Challenger 1*", "KE", "125", 430, 382, 1250, 275, 450, None, 0, 0),
    ("M900 → T-72B(1989)", "KE", "105", 490, 359, 1200, 465, 500, "K5", 85, 85),
    ("DM43 → T-80U(1985)", "KE", "120", 505, 374, 1400, 485, 515, "K5", 85, 90),
    ("9M113 → Leopard 2A4 C", "HEAT", None, 600, 598, 1200, 610, 835, None, 0, 0),
    ("3BK18M → Leopard 2A3", "HEAT", None, 550, 438, 1000, 580, 770, None, 0, 0),
]

CAP = 40


def run(case, nonpen_on, trials, rng):
    _, kind, cal, P, base, hp0, Rh, Rt, era, ch, ct = case
    kills, tot_hits, within5, np_share_num, dmg_total = 0, 0, 0, 0.0, 0.0
    for _ in range(trials):
        hp, cov = hp0, {"h": ch, "t": ct}
        for n in range(1, CAP + 1):
            z = "h" if rng.random() < HULL_SHARE else "t"
            R = Rh if z == "h" else Rt
            if era and rng.random() * 100 < cov[z]:
                loss, add = ERA[era]
                R += add
                cov[z] = max(0, cov[z] - loss)
            if P >= R:
                dmg = base * (interp((P - R) / P, *CURVES[cal]) if kind == "KE" else 1.0)
            else:
                dmg = 0.0
                if nonpen_on:
                    c = NONPEN[kind]
                    if rng.random() < c["p"]:
                        dmg = base * c["A"] * inv_sq((R - P) / P, c["D"], c["k"])
                        np_share_num += dmg
            dmg_total += dmg
            hp -= dmg
            if hp <= 0:
                kills += 1
                tot_hits += n
                within5 += n <= 5
                break
    return dict(
        kill=kills / trials,
        mean=(tot_hits / kills) if kills else float("nan"),
        k5=within5 / trials,
        np=(np_share_num / dmg_total) if dmg_total else 0.0,
    )


rng = random.Random(1989)
print(f"{'대결':<26}{'d 차체/포탑':>14}  {'5발 내 격파 전→후':>18}  {'40발 내 격파 전→후':>20}  {'평균 명중수 전→후':>18}  비관통 피해 비중")
for c in CASES:
    P, Rh, Rt = c[3], c[6], c[7]
    dh = "관통" if P >= Rh else f"{(Rh - P) / P * 100:.1f}%"
    dt = "관통" if P >= Rt else f"{(Rt - P) / P * 100:.1f}%"
    a = run(c, False, 20000, rng)
    b = run(c, True, 20000, rng)
    fm = lambda x: "  -" if x != x else f"{x:4.1f}"
    print(f"{c[0]:<26}{dh + '/' + dt:>14}  {a['k5']*100:6.1f}%→{b['k5']*100:5.1f}%   "
          f"{a['kill']*100:6.1f}%→{b['kill']*100:5.1f}%   {fm(a['mean'])}→{fm(b['mean'])}   {b['np']*100:5.1f}%")
