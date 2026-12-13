"""탄약 도입 단계 가격 검산 (AMMO_AVAILABILITY_1989.md). 정면 1.5km·0°, 명중률 0.7 가정.
격파당 탄약 단위 = (표적 HP ÷ 명중 1발 기대 피해) ÷ 0.7 × 탄 무게 단위 × 단계 배율."""
import sys
sys.path.insert(0, "scripts")
from infantry_params import AP_CURVE, interp

D, P_HIT = 1500, 0.7
TIERS = {"A(옛 안)": {"구형": .7, "표준": 1.0, "보급중": 1.5, "초도": 2.5, "희귀": 4.0},
         "B(확정)": {"구형": .7, "표준": 1.0, "보급중": 1.3, "초도": 1.8, "희귀": 2.5}}
# 탄: (10m KE, 2km KE, 기본 피해, 무게 단위, 단계)
ROUNDS = {
    "M833(105)": (400, 375, 347, 1.7, "표준"), "M900(105)": (525, 490, 359, 1.8, "희귀"),
    "M829": (455, 430, 368, 1.9, "표준"), "M829A1": (600, 555, 380, 2.0, "초도"),
    "DM33": (450, 425, 365, 1.9, "보급중"), "DM43": (535, 505, 375, 2.0, "희귀"),
    "3BM22": (425, 380, 365, 2.0, "구형"), "3BM26": (435, 375, 372, 2.0, "표준"),
    "3BM29": (435, 380, 376, 2.0, "보급중"), "3BM32": (475, 430, 382, 2.0, "초도"), "3BM42": (455, 400, 370, 2.0, "보급중"),   # 2026-12-13 사용자 확정
}
# 표적: HP, 차체 전면 KE, 포탑 전면 KE, (ERA KE 추가, 차체 피복, 포탑 피복)
TGT = {
    "M1": (1000, 360, 380, None), "M1A1": (1200, 360, 430, None), "M1A1 HA": (1400, 380, 630, None),
    "T-72A(83)": (1000, 385, 420, None), "T-80B(84)": (1100, 420, 425, None), "T-72B(89)": (1100, 465, 500, None),
    "T-80U": (1200, 485, 515, (120, .85, .90)),
}
ZONE = (.55, .45)

def pen(r):
    p10, p2k = r[0], r[1]
    return p10 + (p2k - p10) * D / 2000

def dmg_vs(pn, arm, hp):
    if pn < arm:
        return 0.0
    return hp * interp(AP_CURVE["KE"], (pn - arm) / pn)

def exp_dmg(rd, tg):
    pn, hp = pen(rd), rd[2]
    era = tg[3]
    tot = 0.0
    for w, arm, cov in ((ZONE[0], tg[1], era[1] if era else 0), (ZONE[1], tg[2], era[2] if era else 0)):
        add = era[0] if era else 0
        tot += w * (cov * dmg_vs(pn, arm + add, hp) + (1 - cov) * dmg_vs(pn, arm, hp))
    return tot

west = ["M833(105)", "M900(105)", "M829", "M829A1", "DM33", "DM43"]
east = ["3BM22", "3BM26", "3BM29", "3BM32", "3BM42"]
for tname, rds, tgs in (("서방 탄 → 소련 전차", west, ["T-72A(83)", "T-80B(84)", "T-72B(89)", "T-80U"]),
                        ("소련 탄 → 서방 전차", east, ["M1", "M1A1", "M1A1 HA"])):
    print(f"\n### {tname} — 1.5km 정면, 격파당 탄약 단위 (배율 A / B), '—'는 정면 관통 불가")
    print("| 탄 | 단계 | 1.5km KE | " + " | ".join(tgs) + " |")
    print("|---|---|---:|" + "---:|" * len(tgs))
    for r in rds:
        R = ROUNDS[r]
        cells = []
        for t in tgs:
            e = exp_dmg(R, TGT[t])
            if e <= 0:
                cells.append("—")
                continue
            shots = TGT[t][0] / e / P_HIT
            a = shots * R[3] * TIERS["A(옛 안)"][R[4]]
            b = shots * R[3] * TIERS["B(확정)"][R[4]]
            cells.append(f"{a:.0f} / {b:.0f}")
        print(f"| {r} | {R[4]} | {pen(R):.0f} | " + " | ".join(cells) + " |")
