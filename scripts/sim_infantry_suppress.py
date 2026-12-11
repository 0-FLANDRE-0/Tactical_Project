#!/usr/bin/env python3
"""보병 제압(스트레스) 시험 — 2026-12-12. 규칙: archive/library/units/infantry/DESIGN.md §12.
엎드린 9명 분대(5m 간격)에 기관총·소총 사격 → 절반/전원이 동요(60)에 들기까지 시간(중앙값).
실행: python3 scripts/sim_infantry_suppress.py"""
import random, math, statistics as S

NEAR, NEAR_RAD, NEAR_CLOSE, AREA, HIT, SURPRISE = 4.0, 3.0, 1.67, 0.1, 10.0, 2.0


def sim(src, rng_m, N=300, seed=3, T=120):
    rng = random.Random(seed); H = 0.35; res = []
    for _ in range(N):
        xs = [5 * i for i in range(9)]; st = [0.0] * 9; th = ta = None; shots = []
        for rpm, burst, wm in src:
            tt = rng.uniform(0, 2)
            while tt < T:
                shots.append((tt, burst, wm)); tt += 60 / rpm * burst
        shots.sort()
        for tt, burst, wm in shots:
            tgt = rng.randrange(9)
            for b in range(burst):
                s = rng_m / 1000 * math.hypot(wm + 0.2 * b, 1.4)   # 숙련 사수 엎드려 지지
                x = xs[tgt] + rng.gauss(0, s); y = H / 2 + rng.gauss(0, s)
                sp = SURPRISE if tt < 3 else 1.0
                for i, xi in enumerate(xs):
                    st[i] += AREA * sp
                    d = math.hypot(x - xi, max(0, y - H))
                    if abs(x - xi) <= .225 and 0 <= y <= H:
                        st[i] += HIT * sp
                    elif d <= NEAR_RAD:
                        st[i] += NEAR * sp * (NEAR_CLOSE if d <= 1 else 1)
            ss = sorted(st)
            if th is None and ss[4] >= 60: th = tt
            if ta is None and ss[0] >= 60: ta = tt
        res.append((th or T, ta or T))
    return S.median(r[0] for r in res), S.median(r[1] for r in res)


if __name__ == "__main__":
    MG = (100, 6, 1.5); RIF = (20, 1, 1.2)
    for lab, src in (("기관총 1정", [MG]), ("소총수 4명", [RIF] * 4), ("기관총 1 + 소총수 4", [MG] + [RIF] * 4)):
        print(lab, " | ".join(f"{r}m 절반 {a:.0f}s / 전원 {b:.0f}s" for r in (300, 500, 800) for a, b in [sim(src, r)]))
