#!/usr/bin/env python3
"""전차포 조준 시험 — 사통 세대·안정화·포탑 선회 (게임 설계 검토용, 게임 코드 아님).

정본: systems/combat/GUN_LAYING_FCS.md (2026-12-10 초안). 산포 기하는 sim_frontal_engagement.py 재사용.
표적: T-72B (1989) 정면 실루엣(개활지), 조준점 규칙 동일. 포수 능력 45(배율 1.0).
측정: 2km 첫 발 명중률 — 정지 / 짧은 정지(정착 후 = 정지와 같음, 정착 시간만 표시) / 이동 사격 / 이동 표적 / 이동 대 이동,
      측면 90° 위협에 첫 발까지 걸리는 시간 = 90° ÷ 선회 속도 + 조준 정착 + 발사 0.5초.
실행: python3 scripts/sim_gun_laying.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_engagement as F  # noqa: E402

# 사통 5단계 (2026-12-10 사용자: 서방 고도화 사통은 리드까지 자동) — 기본값 m/km, 표적 이동 배율, 조준 정착, 짧은 정지 정착
GEN = {1: (.40, 1.6, 4.0, 2.5), 2: (.32, 1.4, 3.0, 1.8), 3: (.28, 1.3, 2.5, 1.5), 4: (.25, 1.15, 2.0, 1.2), 5: (.22, 1.05, 1.5, .8)}
STAB = {"없음": 3.5, "2축": 2.3, "독립": 1.6}  # 숙련(45) 기준 이동 사격 배율 (2026-12-10 재조정)
PTS = [0, 15, 30, 45, 60, 75, 90, 100]
MOVE_SKILL = [1.30, 1.20, 1.10, 1.0, .92, .85, .75, .70]  # 포수 능력: 이동 사격·리드 페널티 부분에 곱함


def lin(x, xs, ys):
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]


def pen(mult, skill, weight=1.0):
    """배율의 1 초과분(페널티)만 포수 능력으로 줄이거나 늘림. weight: 자동 리드는 0.5."""
    k = 1 + (lin(skill, PTS, MOVE_SKILL) - 1) * weight
    return 1 + (mult - 1) * k
TANKS = [  # 이름, 사통, 안정화, 수평 선회 °/s
    ("M1A1", 5, "독립", 40), ("Leopard 2A4", 5, "독립", 40), ("Challenger Mk.3", 4, "2축", 31),
    ("T-80U", 4, "독립", 24), ("Leopard 1A5", 4, "독립", 24), ("Chieftain Mk.10", 4, "2축", 22.5),
    ("T-64B / T-80B", 3, "독립", 24), ("T-72B", 3, "2축", 24), ("M60A3 TTS", 3, "2축", 22.5),
    ("T-72M1", 2, "2축", 20), ("T-55AM2", 2, "2축", 15), ("T-64A", 1, "2축", 20),
    ("Leopard 1A1A1", 1, "2축", 24), ("M48A2GA2", 1, "없음", 24), ("T-55A", 1, "2축", 15),
]
TGT = F.TARGETS["T-72B (1989)"]


def p_hit(sig):
    pl, pg, pt = F.geometry(TGT, sig, 0.0)
    return pl + pg + pt


if __name__ == "__main__":
    d = 2.0
    for skill in (30, 45, 75):
        print(f"\n### 포수 능력 {skill} — 2km 첫 발 명중")
        print("| 형식 | 사통 / 안정화 | 정지 | 이동 사격 | 이동 표적 | 이동 대 이동 |")
        print("|---|---|---:|---:|---:|---:|")
        for name, g, st, tr in TANKS:
            base, lead, settle, halt = GEN[g]
            sk_base = lin(skill, PTS, [1.15, 1.10, 1.05, 1.0, .97, .94, .89, .85])
            s0 = d * base * sk_base
            mv = pen(STAB[st], skill)
            ld = pen(lead, skill, .5 if g >= 4 else 1.0)
            cells = [p_hit(s0), p_hit(s0 * mv), p_hit(s0 * ld), p_hit(s0 * mv * ld)]
            print(f"| {name} | {g}세대 / {st} | " + " | ".join(f"{c*100:.0f}%" for c in cells) + " |")
