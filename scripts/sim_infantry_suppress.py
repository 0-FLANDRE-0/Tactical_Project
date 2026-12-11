#!/usr/bin/env python3
"""보병 제압(스트레스) 시험 — 2026-12-12. 규칙: archive/library/units/infantry/DESIGN.md §12.
엎드린 9명 분대(5m 간격)에 기관총·소총 사격 → 절반/전원이 동요(60)에 들기까지 시간(중앙값).
v2(사용자): 5m 안 스침부터 증가, 3m 부근 더 높게, 거리가 멀면 줄되 여전히 높게, 기관총은 일정 거리 넘으면 산포가 커지고 훑어 쏨.
실행: python3 scripts/sim_infantry_suppress.py"""
import random, math, statistics as S

ZONES = ((1.0, 8.0), (3.0, 6.0), (5.0, 2.0))   # 지나간 거리 이내 → 증가
AREA, HIT, SURPRISE = 0.2, 15.0, 2.0
MG_SWEEP_FROM = 400.0                          # 이 거리 넘으면 기관총은 훑어 쏘기 + 산포 증가


def range_factor(r):
    """총탄 스침 증가량 거리 배율: 300m까지 1.0 → 800m 0.7 → 1,000m 이상 0.6."""
    if r <= 300: return 1.0
    if r <= 800: return 1.0 - 0.3 * (r - 300) / 500
    return max(0.6, 0.7 - 0.1 * (r - 800) / 200)


def near_add(d):
    for lim, add in ZONES:
        if d <= lim: return add
    return 0.0


def sim(src, rng_m, N=300, seed=3, T=120, sweep=True):
    rng = random.Random(seed); H = 0.35; res = []; rf = range_factor(rng_m)
    for _ in range(N):
        xs = [5 * i for i in range(9)]; st = [0.0] * 9; th = ta = None; shots = []
        for rpm, burst, wm, is_mg in src:
            tt = rng.uniform(0, 2)
            while tt < T:
                shots.append((tt, burst, wm, is_mg)); tt += 60 / rpm * burst
        shots.sort()
        for tt, burst, wm, is_mg in shots:
            long_mg = is_mg and sweep and rng_m > MG_SWEEP_FROM
            ax = rng.uniform(-5, 45) if long_mg else xs[rng.randrange(9)]
            w = wm * (1 + (rng_m - MG_SWEEP_FROM) / 400) if long_mg else wm
            for b in range(burst):
                s = rng_m / 1000 * math.hypot(w + 0.2 * b, 1.4)   # 숙련 사수 엎드려 지지
                x = ax + (2.0 * (b - burst / 2) if long_mg else 0) + rng.gauss(0, s)
                y = H / 2 + rng.gauss(0, s)
                sp = SURPRISE if tt < 3 else 1.0
                for i, xi in enumerate(xs):
                    st[i] += AREA * sp
                    d = math.hypot(x - xi, max(0, y - H))
                    if abs(x - xi) <= .225 and 0 <= y <= H:
                        st[i] += HIT * sp
                    else:
                        st[i] += near_add(d) * rf * sp
            ss = sorted(st)
            if th is None and ss[4] >= 60: th = tt
            if ta is None and ss[0] >= 60: ta = tt
        res.append((th or T, ta or T))
    return S.median(r[0] for r in res), S.median(r[1] for r in res)


if __name__ == "__main__":
    MG = (100, 6, 1.5, True); RIF = (20, 1, 1.2, False)
    for lab, src in (("기관총 1정", [MG]), ("소총수 4명", [RIF] * 4), ("기관총 1 + 소총수 4", [MG] + [RIF] * 4)):
        print(lab, " | ".join(f"{r}m 절반 {a:.0f}s / 전원 {b:.0f}s" for r in (300, 500, 800, 1000) for a, b in [sim(src, r)]))
