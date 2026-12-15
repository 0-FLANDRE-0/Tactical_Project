#!/usr/bin/env python3
"""아군 격파 목격 스트레스 시험 (2026-12-15, 게임 설계 검토용).
sim_platoon(소련 T-72B+BMP-2 공격 vs 미군 M1A1 HA+M2A2 방어)에 스트레스를 켜고
피해 배율·직사 스트레스 배율·목격 배율을 바꿔 비교한다.
실행: python3 scripts/sim_witness.py [N]
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_platoon as P  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200
CONDS = [("이전: 피해 ×1.0 · 스트레스 ×1.0 · 목격 정본", 1.0, 1.0, 1.0),
         ("피해 ×1.85 · 스트레스 ×1.45 · 목격 없음", 1.85, 1.45, 0.0),
         ("피해 ×1.85 · 스트레스 ×1.45 · 목격 정본", 1.85, 1.45, 1.0),
         ("피해 ×1.85 · 스트레스 ×1.45 · 목격 ×2", 1.85, 1.45, 2.0)]
SCEN = [("소대 1:1 · 평지 · 연막 없음", dict(pre_smoke=False, smoke_mode="none", start=1400, n_t=4, n_b=3, terrain=dict(ridges=[], forests=[])), N),
        ("소대 1:1 · 능선 · 연막 판단", dict(pre_smoke=True, smoke_mode="rule", start=1400, n_t=4, n_b=3, terrain=P.RIDGE), N),
        ("중대 3:1 · 능선 · 연막 판단", dict(pre_smoke=True, smoke_mode="rule", start=1400, n_t=10, n_b=9, terrain=P.RIDGE), N // 2)]


def stg(x):
    return 0 if x < 20 else 1 if x < 40 else 2 if x < 60 else 3 if x < 80 else 4


def run(kw, n):
    rng = random.Random(1989)
    res, lw, le, tt, pan = {}, 0, 0, 0, [0, 0]
    dist = {"W": [0] * 5, "E": [0] * 5}
    for _ in range(n):
        r, t, W, E, log = P.battle(rng, **kw)
        res[r] = res.get(r, 0) + 1
        lw += sum(u.dead for u in W)
        le += sum(u.dead for u in E)
        tt += t
        for side, us in (("W", W), ("E", E)):
            for u in us:
                dist[side][stg(getattr(u, "max_st", 0.0))] += 1
        pan[0] += sum(getattr(u, "panics", 0) for u in W)
        pan[1] += sum(getattr(u, "panics", 0) for u in E)
    f = lambda d: "/".join(f"{x / sum(d) * 100:.0f}" for x in d)
    rs = " · ".join(f"{k} {v / n * 100:.0f}%" for k, v in sorted(res.items()))
    return f"{rs} | {lw / n:.2f} / {le / n:.2f} | {tt / n:.0f}s | {f(dist['W'])} | {f(dist['E'])} | {pan[0] / n:.2f} / {pan[1] / n:.2f}"


if __name__ == "__main__":
    P.TMAX = 600
    P.STRESS_ON = True
    P.EXT = True
    for sl, kw, n in SCEN:
        print(f"\n**{sl}** ({n}회)")
        print("| 조건 | 결과 | 격파 서방 / 소련 | 시간 | 서방 최고 단계 안정/긴장/불안/동요/공황 % | 소련 최고 단계 | 공황 발작 서방 / 소련 (회당) |")
        print("|---|---|---|---:|---|---|---|")
        for cl, vd, sk, wk in CONDS:
            P.VDMG, P.STRESS_K, P.WIT_K = vd, sk, wk
            print(f"| {cl} | {run(dict(kw), n)} |", flush=True)
