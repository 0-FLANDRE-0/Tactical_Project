"""드론 상부 공격 관통 확률 (DRONES_EW.md). 상부 판정 순서: 철망 → (ERA 피복 시 ERA) → 증가장갑 피복 → 기본 상부.
탠덤은 ERA를 무력화(PG-7VR 규칙). 전차 상부 값은 현대 전차 정본."""
TANKS = {  # 기본 CE, (증가장갑 합계 CE, 피복), (ERA 추가 CE, 피복)
    "M1A2C": (40, None, None),
    "Leo 2A8": (45, (285, .65), None),
    "T-90M": (45, None, (560, .64)),
    "T-14M": (40, (275, .75), (630, .45)),
    "(1989) T-80B": (45, None, None),
    # 서방 상부 키트(2026-12-13 사용자 확정 3단계, 수치 제안) — 철망은 run의 cage로 따로
    "M1A2C+K2a": (40, None, (380, .60)),        # 철망 + 지붕 콘탁트-1(우크라이나 현장식, +5/+380 정본값)
    "M1A2C+K2b": (40, None, (380, .60, 2)),     # 철망 + 지붕 이중 콘탁트-1 스크린(겹마다 +380·피복 60% 독립)
    "M1A2C+K3": (40, (440, .85), None),          # 정식 상부 장갑(TAPS급 수동층 +400) — 상부 능동방호는 소대 시뮬에서
    "Leo 2A8+K2b": (45, (285, .65), (380, .60, 2)),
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
    e_add = era[0] if era else 0
    if era and len(era) > 2:                     # 이중층: 겹마다 독립 피복 → 0·1·2겹
        c1 = era[1]; layers = ((2, c1 * c1), (1, 2 * c1 * (1 - c1)), (0, (1 - c1) ** 2))
    else:
        e_cov = era[1] if era else 0; layers = ((1, e_cov), (0, 1 - e_cov))
    for in_add, wa in ((True, a_cov), (False, 1 - a_cov)):
        arm = a_val if in_add else base
        for n, we in layers:
            c = ce_era if (tandem and n) else ce
            prot = arm + (0 if tandem else e_add * n)
            p += wa * we * (1.0 if c > prot else 0.0)
    return p * ((1 - cage_k) if cage else 1.0)

if __name__ == "__main__":
    print("| 탄두 \\ 전차 | " + " | ".join(TANKS) + " |")
    print("|---|" + "---:|" * len(TANKS))
    for h in HEADS:
        print(f"| {h} | " + " | ".join(f"{p_pen(t, h, False):.0%} / {p_pen(t, h, True):.0%}" for t in TANKS) + " |")

# ---------- 운용팀 능력·스트레스 (2026-12-13 사용자 방향, 시험값) ----------
def interp(pts, x):
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if x <= b:
            return u + (v - u) * (x - a) / (b - a)
    return pts[-1][1]
SKILL_HIT = [(0, .45), (15, .55), (30, .70), (45, .82), (60, .90), (75, .95), (90, 1.0), (100, 1.03)]
SKILL_TOP = [(0, .20), (15, .25), (30, .38), (45, .50), (60, .60), (75, .70), (90, .78), (100, .82)]
STRESS_HIT = {0: 1.0, 1: .95, 2: .85, 3: .65}          # 4단계는 조종 불가
BASE_HIT = .85

def fpv_hit(skill, stress=0, moving=False, ew=False):
    p = BASE_HIT * interp(SKILL_HIT, skill) * STRESS_HIT[stress] * (.8 if moving else 1.0) * (.6 if ew else 1.0)
    return min(.95, p)

if __name__ == "__main__":
    print("\n### FPV(PG-7VL) 1발당 — 차량 명중 · 그중 상부 · 상부 관통(철망 없음): 표적 정지")
    print("| 운용팀 | 차량 명중 | 상부 비율 | M1A2C 상부 관통 | T-90M 상부 관통 | 이동 표적 명중 | 재머 영향 명중 | 스트레스 3단계 명중 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for nm, sk in (("신병(15)", 15), ("일반(30)", 30), ("숙련(45)", 45), ("베테랑(75)", 75), ("정예(90)", 90)):
        h = fpv_hit(sk); top = interp(SKILL_TOP, sk)
        print(f"| {nm} | {h:.0%} | {top:.0%} | {h*top*p_pen('M1A2C','FPV + PG-7VL(CE 540)',False):.0%} | "
              f"{h*top*p_pen('T-90M','FPV + PG-7VL(CE 540)',False):.0%} | {fpv_hit(sk, moving=True):.0%} | {fpv_hit(sk, ew=True):.0%} | {fpv_hit(sk, stress=3):.0%} |")
