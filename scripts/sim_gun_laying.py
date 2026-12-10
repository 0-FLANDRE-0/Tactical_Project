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

GEN = {1: (.40, 1.6, 4.0, 2.5), 2: (.28, 1.3, 2.5, 1.5), 3: (.22, 1.1, 1.5, .8)}
STAB = {"없음": 3.0, "2축": 1.8, "독립": 1.25}
TANKS = [  # 이름, 사통, 안정화, 수평 선회 °/s
    ("M1A1", 3, "독립", 40), ("Leopard 2A4", 3, "독립", 40), ("Challenger Mk.3", 3, "2축", 31),
    ("T-80U", 3, "독립", 24), ("Leopard 1A5", 2, "독립", 24), ("T-64B / T-80B", 2, "독립", 24),
    ("T-72B", 2, "2축", 24), ("T-72M1", 2, "2축", 20), ("M60A3 TTS", 2, "2축", 22.5),
    ("Chieftain Mk.10", 2, "2축", 22.5), ("T-55AM2", 2, "2축", 15), ("T-64A", 1, "2축", 20),
    ("Leopard 1A1A1", 1, "2축", 24), ("M48A2GA2", 1, "없음", 24), ("T-55A", 1, "2축", 15),
]
TGT = F.TARGETS["T-72B (1989)"]


def p_hit(sig):
    pl, pg, pt = F.geometry(TGT, sig, 0.0)
    return pl + pg + pt


if __name__ == "__main__":
    d = 2.0
    print("| 형식 | 사통 / 안정화 / 선회 | 정지 | 이동 사격 | 이동 표적 | 이동 대 이동 | 짧은 정지 정착 | 90° 측면 위협 첫 발 |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for name, g, st, tr in TANKS:
        base, lead, settle, halt = GEN[g]
        s0 = d * base
        cells = [p_hit(s0), p_hit(s0 * STAB[st]), p_hit(s0 * lead), p_hit(s0 * STAB[st] * lead)]
        t90 = 90 / tr + settle + .5
        print(f"| {name} | {g}세대 / {st} / {tr:g}°/s | " + " | ".join(f"{c*100:.0f}%" for c in cells)
              + f" | {halt:g}초 | {t90:.1f}초 |")
