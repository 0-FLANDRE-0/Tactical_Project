#!/usr/bin/env python3
"""보병 부상 단계 시험 (게임 설계 검토용) — 2026-12-11. 규칙: archive/library/units/infantry/DESIGN.md §10, ARMOR_AMMO.md §5~7.
명중 수: 중상(전투 불능)까지 / 사망까지. 실행: python3 scripts/sim_infantry_wound.py"""
import os,random,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from infantry_params import DAMAGE_BASE as B, ZONE_MUL, NONPEN_MUL, margin_mul  # 공용 수치
POSTURE={"선 자세":{"머리":.10,"몸통":.40,"팔":.20,"다리":.30},"엎드림":{"머리":.30,"몸통":.30,"팔":.35,"다리":.05}}
AMMO={"M855":(1.0,{10:13.8,100:11.8,300:8.3,500:5.6}),"7N6":(.94,{10:9.2,100:7.8,300:5.7,500:3.9}),"M80":(1.5,{10:13,100:12,300:9,500:7}),"M61":(1.35,{10:21,100:19.4,300:14.5,500:11.3})}
# (몸통 덮는 비율, 앞 방탄값, 헬멧 덮는 비율, 헬멧 방탄값, 헬멧 도탄)
ARM={"없음+강철헬멧":(0,0,.55,1.0,.25),"PASGT":(.85,1.5,.7,1.5,0),"6B2+SSh-68":(.45,2.5,.55,1.0,.25),"6B3TM-01+SSh-68":(.45,12,.55,1.0,.25)}
def hit(rng,ammo,rng_m,arm,post):
    rel,pen=AMMO[ammo]; P=pen[rng_m]; cov,R,hc,hR,ric=ARM[arm]
    z=rng.choices(list(POSTURE[post]),weights=POSTURE[post].values())[0]
    dmg=B*rel*ZONE_MUL[z]; torso_pen=False
    if z=="몸통" and rng.random()<cov:
        if P>R: dmg*=margin_mul(P,R); torso_pen=True
        else: dmg*=NONPEN_MUL
    elif z=="몸통": torso_pen=True
    if z=="머리" and rng.random()<hc:
        if rng.random()<ric: dmg*=NONPEN_MUL
        elif P>hR: dmg*=margin_mul(P,hR)
        else: dmg*=NONPEN_MUL
    return dmg,torso_pen
def run(ammo,rng_m,arm,post,N=20000):
    rng=random.Random(1); s=d=0
    for _ in range(N):
        hp=0;k=0;ser=None
        while hp<100:
            k+=1; dm,tp=hit(rng,ammo,rng_m,arm,post); hp+=dm
            if ser is None and (hp>=60 or tp): ser=k
        s+=ser; d+=k
    return s/N,d/N
print("명중 수: 중상(전투 불능)까지 / 사망까지 — 선 자세")
for arm in ARM:
    for ammo in ("M855","M80","M61","7N6"):
        print(arm,ammo," | ".join(f"{r}m {a:.1f}/{b:.1f}" for r in (100,300,500) for a,b in [run(ammo,r,arm,"선 자세",6000)]))
