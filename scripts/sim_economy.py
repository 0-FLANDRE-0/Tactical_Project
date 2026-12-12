"""자원 3종(물자·탄약·인력) 판 길이 시뮬 — BASES_SUPPLY_NETWORK.md 인력·증원 절.
1분 단위. 수입·소모·손실률은 모두 가정값(문서에 명시). 용도: 언제 무엇이 먼저 마르는지 상대 비교."""
import sys
CAP_MUL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
LOSS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02   # 맵 위 인력 중 분당 사상 비율(교전 평균)

# 소대: (이름, 인력, 물자, 탄약 휴대, 호출?, 분당 탄약 소모, 분당 연료(물자) 소모)
COSTV = len(sys.argv) > 5 and sys.argv[5] == "v2"
if not COSTV:  # 1차 제안표
    MIX_W = [("보병",34,160,35,True,0.4,0.0),("기계화",39,1000,150,True,1.5,1.2),("전차",16,1400,320,True,2.5,1.8),("보병",34,90,35,False,0.4,0.0)]
    MIX_S = [("보병",30,100,30,True,0.4,0.0),("기계화",30,600,110,True,1.3,1.0),("전차",9,750,200,True,2.0,1.5),("보병",30,60,30,False,0.4,0.0)]
else:  # v2: 보병 1인당 서방 5·소련 4(사용자 제안), 차량은 대당 고정값
    MIX_W = [("보병",34,34*5,35,True,0.4,0.0),("기계화",39,4*70+39*5,150,True,1.5,1.2),("전차",16,4*120+16*5,320,True,2.5,1.8),("보병",34,34*4,35,False,0.4,0.0)]
    MIX_S = [("보병",30,30*4,30,True,0.4,0.0),("기계화",30,3*40+30*4,110,True,1.3,1.0),("전차",9,3*70+9*4,200,True,2.0,1.5),("보병",30,30*3,30,False,0.4,0.0)]
SIDES = {
 "서방": dict(maxp=2500, start=650, cap=12+10, stock_m=5000, stock_a=3000,
              mob_m=60, mob_a=45, wound_ret=0.60, kia=0.30,
              mix=MIX_W),
 "소련": dict(maxp=3500, start=700, cap=15+12, stock_m=6000, stock_a=3600,
              mob_m=42, mob_a=32, wound_ret=0.35, kia=0.35,
              mix=MIX_S),
}
SECTOR_INC = (25, 20)  # 점령률 100%당 분당 물자·탄약 (양쪽 50% 가정 → 절반씩)
T = 150
INC = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0   # 수입 배율
USE = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0   # 탄약·연료 소모 배율

def run(name, d):
    res = d["maxp"]-d["start"]; onmap = d["start"]; m, a = d["stock_m"], d["stock_a"]
    # 시작 병력 구성: 인력 비례로 소대 소모를 근사
    ammo_rate = onmap/35*0.9; fuel_rate = onmap/35*0.6
    pending_wound = []; k = 0; log = {}; first = {}
    for t in range(T):
        m += INC*(d["mob_m"] + SECTOR_INC[0]*0.5); a += INC*(d["mob_a"] + SECTOR_INC[1]*0.5)
        # 소모
        need_a, need_f = ammo_rate*USE, fuel_rate*USE
        eff = min(1, a/need_a if need_a else 1, m/need_f if need_f else 1)
        a = max(0, a-need_a); m = max(0, m-need_f)
        if eff < 0.8 and "보급부족" not in first: first["보급부족"] = t
        # 손실(보급 부족이면 더 맞음)
        loss = onmap*LOSS*(1+0.5*(1-eff)); onmap -= loss
        pending_wound.append((t+10, loss*(1-d["kia"])*d["wound_ret"]))
        back = sum(v for tt, v in pending_wound if tt == t); res += back
        # 증원: 상한 내에서 목록 순환 구매
        cap = d["cap"]*CAP_MUL; drawn = 0
        while True:
            u = d["mix"][k % len(d["mix"])]
            if res < u[1] or drawn+u[1] > cap+u[1]*0.5 or m < u[2] or a < u[3]: break
            res -= u[1]; drawn += u[1]; m -= u[2]; a -= u[3]; onmap += u[1]
            ammo_rate += u[5]; fuel_rate += u[6]; k += 1
        ammo_rate *= 1-LOSS; fuel_rate *= 1-LOSS
        if res < 34 and "인력고갈" not in first: first["인력고갈"] = t
        if t % 15 == 0: log[t] = (round(onmap), round(res), round(m), round(a))
    return first, log

for name, d in SIDES.items():
    first, log = run(name, d)
    print(f"--- {name} (상한×{CAP_MUL}, 손실 {LOSS:.1%}/분, 수입×{INC}, 소모×{USE}) 최초: {first}")
    print("  분: 맵위인력/예비/물자/탄약  " + "  ".join(f"{t}:{v}" for t, v in log.items()))
