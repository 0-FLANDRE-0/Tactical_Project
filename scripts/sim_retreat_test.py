#!/usr/bin/env python3
"""교전 이탈 후진·응사 시험 (MODULE_CREW_AMMO_INCIDENTS 교전 이탈, 2026-12-10). 실행: python3 scripts/sim_retreat_test.py"""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_duel as D
sc=[("정면 M1A1 vs T-80U","M1A1 HA","T-80U (1989)",{}),
    ("정면 Leo2 vs T-72B","Leopard 2A4 C","T-72B (1989)",{}),
    ("매복 T-72B vs 이동 Leo2","T-72B (1989)","Leopard 2A4 C",dict(ambush_a=True,moving_b=True))]
print("| 시나리오 | A 승 | B 승 | 무 | A 선제 | 결착 | 발사 A/B | 보류 | 공황 | 결과 세부 |\n|---|---|---|---|---|---|---|---|---|---|")
for g in ("신병","전문","정예"):
    for rs in (False,True):
        D.RETREAT_SIM=rs
        for lab,a,b,kw in sc:
            D.run(f"{g} {'후진·응사' if rs else '이탈=패배'} {lab}",a,g,b,g,N=600,**kw)
