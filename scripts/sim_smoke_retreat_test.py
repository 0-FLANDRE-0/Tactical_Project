#!/usr/bin/env python3
"""이탈 후진 + 자동 연막 시험 (SMOKE_OBSCURANTS §6). 실행: python3 scripts/sim_smoke_retreat_test.py"""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_duel as D
D.RETREAT_SIM=True
g="전문"
sc=[("정면 M1A1 vs T-80U","M1A1 HA","T-80U (1989)",{}),
    ("정면 Leo2 vs T-72B","Leopard 2A4 C","T-72B (1989)",{}),
    ("매복 T-72B vs 이동 Leo2","T-72B (1989)","Leopard 2A4 C",dict(ambush_a=True,moving_b=True))]
print("| 시나리오 | A 승 | B 승 | 무 | A 선제 | 결착 | 발사 A/B | 보류 | 공황 | 결과 세부 |\n|---|---|---|---|---|---|---|---|---|---|")
for ct in (10.0,20.0):
  D.COVER_T=ct
  for sm in (False,True):
    D.SMOKE_ON=sm
    for lab,a,b,kw in sc:
        D.run(f"후진 {ct:.0f}s {'연막' if sm else '연막없음'} {lab}",a,g,b,g,N=800,**kw)
