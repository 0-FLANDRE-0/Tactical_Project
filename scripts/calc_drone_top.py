"""드론 상부 공격 관통 확률 (DRONES_EW.md). 상부 판정 순서: 철망 → (ERA 피복 시 ERA) → 증가장갑 피복 → 기본 상부.
탠덤은 ERA를 무력화(PG-7VR 규칙). 전차 상부 값은 현대 전차 정본."""
TANKS = {  # 기본 CE, (증가장갑 합계 CE, 피복), (ERA 추가 CE, 피복)
    "M1A2C": (40, None, None),
    "Leo 2A8": (45, (285, .65), None),
    "T-90M": (45, None, (560, .64)),
    "T-14M": (40, (275, .75), (630, .45)),
    "(1989) T-80B": (45, None, None),
}
HEADS = {  # CE, 탠덤, 철망 무력화 확률
    "소형 투하탄(CE 100†)": (100, False, .6),
    "FPV + PG-7VL(CE 540)": (540, False, .5),
    "FPV + PG-7VR 탠덤(720/890)": (890, True, .3),
    "란셋-3(CE 400†)": (400, False, .25),
    "스위치블레이드 600(CE 750† 탠덤)": (750, True, .2),
}

def p_pen(t, h, cage):
    base, add, era = TANKS[t]; ce, tandem, cage_k = HEADS[h]
    if tandem and h.startswith("FPV + PG-7VR"):
        ce_era = 720
    else:
        ce_era = ce
    p = 0.0
    a_cov = add[1] if add else 0; a_val = add[0] if add else base
    e_cov = era[1] if era else 0; e_add = era[0] if era else 0
    for in_add, wa in ((True, a_cov), (False, 1 - a_cov)):
        arm = a_val if in_add else base
        for in_era, we in ((True, e_cov), (False, 1 - e_cov)):
            c = ce_era if (tandem and in_era) else ce
            prot = arm + (0 if (tandem or not in_era) else e_add)
            p += wa * we * (1.0 if c > prot else 0.0)
    return p * ((1 - cage_k) if cage else 1.0)

print("| 탄두 \\ 전차 | " + " | ".join(TANKS) + " |")
print("|---|" + "---:|" * len(TANKS))
for h in HEADS:
    print(f"| {h} | " + " | ".join(f"{p_pen(t, h, False):.0%} / {p_pen(t, h, True):.0%}" for t in TANKS) + " |")
