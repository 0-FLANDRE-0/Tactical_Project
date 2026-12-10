#!/usr/bin/env python3
"""열추적·광학 SAM 1발 판정 시험 (게임 설계 검토용, 게임 코드 아님).

정본(값 사본):
- 기체 방향 IR: AH64A.md (20/38.5/62), MI24_D_V_P.md (V 28/52/80, D 33/57/83)
- IR_min_lock: IR_SIGNATURE_LOCKON.md §5 (9M37 55, 9M37M 45, MIM-72A 60, C/E 15, G 12)
- 거리별 수신 IR: COUNTERMEASURES_FLARE_IRCCM_ECCM.md (받는 IR = IR × min(1, 2km/거리), 플레어 × (1+0.5×(1−받는/실효)))
- 램프형 IRCM: P = 0.98 × min(1, J/S) × (1−감쇄), J/S = 출력×0.85(시험값)/표적 IR. ALQ-144 98, Lipa 92
- 플레어: 기본 IR 18.5%(Mi-24) 34.6%(AH-64), 광학 0.5/0.8%, M_aspect_IR, 저항성(9M37 15~35, 9M37M 68.5, A 22.5, C 55, E 60, G 80.5)
- 명중률: 9M37 75~100, 9M37M 85~100, A 65~98, C 75~100, E 80~100, G 85~100
- 사거리: 9M37/M 0.8~5km, MIM-72 0.5~6km (2026-12-10 확정)
- CS(광학 명암비, 2026-12-10 초안): 100 × 조명 × (1 − 0.5×거리/시정) × 배경 × 노출

시험용 가정(정본에 없음):
- 노출면 가중 식이 미정이라 전면/측면/후면 IR 값을 그대로 사용. 날씨에 따른 IR 환경 보정 없음.
- 9M37 플레어 저항성은 범위 중간 25%. 명중률은 1km에서 상한 → 최대 사거리에서 하한으로 선형.
- 헬기는 발사를 알아채면 표준 전체 사출(Mi-24 8발, AH-64 3발). 연기 있는 모터(9M37/M, MIM-72A/C) 발견 70%, 저연(E/G) 40%.
  플레어는 최고 효율 근처로 보고 시간효율 평균 0.9, 판정 시점 미사일–표적 거리 = 발사 거리 × 0.6.
- 모드 선택(2026-12-10 사용자 결정): 가능한 모드별 예상 명중률(식별 표적의 IRCM·플레어 포함)을 계산해 높은 쪽. 예상 10% 미만이면 발사 안 함(§4-G 기본 태세). 야간은 IR만.
- 광학 명중률 곡선(정본 기준점 사이 보간): CS 100→95, 85→90, 75→85, 65→75, 55→45, 45→22, 35→10, 25→4, 0→0.
실행: python3 scripts/sim_ir_optical_sam.py
"""
import random

HELI = {
    "AH-64A": dict(ir={"전면": 20, "측면": 38.5, "후면": 62}, flare_ir=.346, flare_opt=.008, salvo=3, ircm=98),
    "Mi-24V": dict(ir={"전면": 28, "측면": 52, "후면": 80}, flare_ir=.185, flare_opt=.005, salvo=8, ircm=92),
    "Mi-24D": dict(ir={"전면": 33, "측면": 57, "후면": 83}, flare_ir=.185, flare_opt=.005, salvo=8, ircm=None),
}
#            min_lock, 플레어 저항, IRCCM 감쇄, 명중(상,하), 최대 사거리, 연기, 광학 가능
MSL = {
    "9M37": (55, .25, 0.0, (1.00, .75), 5.0, True, True),
    "9M37M": (45, .685, 0.0, (1.00, .85), 5.0, True, True),
    "MIM-72A": (60, .225, 0.0, (.98, .65), 6.0, True, False),
    "MIM-72C": (15, .55, .35, (1.00, .75), 6.0, True, False),
    "MIM-72E": (15, .60, .35, (1.00, .80), 6.0, False, False),
    "MIM-72G": (12, .805, 1.0, (1.00, .85), 6.0, False, False),
}
WEATHER_V = {"맑음": 10.0, "연무": 6.0, "비": 3.0}
BG = {"하늘": 1.0, "숲띠 300m": 0.60, "능선 1.5km": 0.70, "먼 지형 4km": 0.90}
OPT = ([0, 25, 35, 45, 55, 65, 75, 85, 100], [0, .04, .10, .22, .45, .75, .85, .90, .95])


def lin(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]


def cs(d, weather, bg, light=1.0, expo=1.0):
    V = WEATHER_V[weather]
    if d >= V:
        return 0.0
    return 100 * light * (1 - 0.5 * d / V) * BG[bg] * expo


def m_aspect(ir):
    return max(.28, min(1.25, 1.25 - (ir - 10) * (.97 / 90)))


MIN_EXPECT = 0.10


def expect(msl, H, face, d, mode, c):
    """조작수·AI가 발사 전에 계산하는 예상 명중률 (난수 없이 같은 규칙의 기댓값)."""
    lock, res, att, (hmax, hmin), rmax, smoky, opt_ok = MSL[msl]
    ir = H["ir"][face]
    if mode == "IR":
        ph = hmax + (hmin - hmax) * max(0, min(1, (d - 1) / (rmax - 1)))
        p_ircm = .98 * min(1, H["ircm"] * .85 / ir) * (1 - att) if H["ircm"] else 0
        dj = d * .6
        pf = H["flare_ir"] * .9 * (1 - res) * m_aspect(ir) * (1 + .5 * (1 - ir * min(1, 2 / dj) / ir))
    else:
        ph = lin(c, *OPT)
        p_ircm = 0
        pf = H["flare_opt"] * .9
    notice = .70 if smoky else .40
    p_flare = notice * (1 - (1 - min(1, pf)) ** H["salvo"])
    return (1 - p_ircm) * (1 - p_flare) * ph


def one_shot(rng, msl, heli, face, d, weather, bg, night):
    """→ ('발사불가'|'IRCM'|'플레어'|'빗나감'|'명중', 모드)"""
    lock, res, att, (hmax, hmin), rmax, smoky, opt_ok = MSL[msl]
    H = heli
    if d > rmax:
        return "발사불가", "-"
    ir = H["ir"][face]
    recv = ir * min(1.0, 2.0 / d)
    ir_ok = recv >= lock
    # 모드 선택: 모드별 예상 명중률(식별된 표적의 IRCM·플레어 포함)이 높은 쪽, 최소 기대치 MIN_EXPECT
    c = cs(d, weather, bg) if (opt_ok and not night) else 0.0
    cand = {}
    if ir_ok:
        cand["IR"] = expect(msl, H, face, d, "IR", c)
    if opt_ok and not night and c > 0:
        cand["광학"] = expect(msl, H, face, d, "광학", c)
    mode = max(cand, key=cand.get) if cand else None
    if mode is not None and cand[mode] < MIN_EXPECT:
        mode = None
    if mode is None:
        return "발사불가", "-"
    # IRCM
    if mode == "IR" and H["ircm"]:
        js = H["ircm"] * .85 / ir
        if rng.random() < .98 * min(1, js) * (1 - att):
            return "IRCM", mode
    # 플레어
    if rng.random() < (.70 if smoky else .40):
        dj = d * .6
        if mode == "IR":
            recv_j = ir * min(1.0, 2.0 / dj)
            p = H["flare_ir"] * .9 * (1 - res) * m_aspect(ir) * (1 + .5 * (1 - recv_j / ir))
        else:
            p = H["flare_opt"] * .9
        for _ in range(H["salvo"]):
            if rng.random() < min(1, p):
                return "플레어", mode
    # 명중
    if mode == "IR":
        ph = hmax + (hmin - hmax) * max(0, min(1, (d - 1) / (rmax - 1)))
    else:
        ph = lin(c, *OPT)
    return ("명중" if rng.random() < ph else "빗나감"), mode


def run(msl, heli, face, d, weather="맑음", bg="하늘", night=False, N=20000):
    rng = random.Random(1989)
    cnt = {}
    modes = {}
    for _ in range(N):
        r, m = one_shot(rng, msl, HELI[heli], face, d, weather, bg, night)
        cnt[r] = cnt.get(r, 0) + 1
        modes[m] = modes.get(m, 0) + 1
    mode = max(modes, key=modes.get)
    return cnt.get("명중", 0) / N, cnt, mode


def cell(msl, heli, face, d, **kw):
    if d > MSL[msl][4]:
        return "—"
    p, cnt, mode = run(msl, heli, face, d, **kw)
    if mode == "-":
        return "락 불가"
    tag = "광" if mode == "광학" else "IR"
    return f"{p*100:.0f}% ({tag})"


DISTS = [1.5, 2.5, 3.5, 4.5, 5.5]


def table(title, msl_list, heli, conds):
    print(f"\n### {title}")
    print("| 미사일 | 조건 | 방향 | " + " | ".join(f"{d}km" for d in DISTS) + " |")
    print("|---|---|---|" + "---:|" * len(DISTS))
    for msl in msl_list:
        for name, kw in conds:
            for face in ("전면", "측면", "후면"):
                print(f"| {msl} | {name} | {face} | " + " | ".join(cell(msl, heli, face, d, **kw) for d in DISTS) + " |")


def cs_table():
    print("\n### CS 값 (주간)")
    print("| 날씨 | 배경 | " + " | ".join(f"{d}km" for d in DISTS) + " |")
    print("|---|---|" + "---:|" * len(DISTS))
    for w in ("맑음", "연무", "비"):
        for b in BG:
            print(f"| {w} | {b} | " + " | ".join(f"{cs(d, w, b):.0f}" for d in DISTS) + " |")


def breakdown(msl, heli, face, d, **kw):
    p, cnt, mode = run(msl, heli, face, d, **kw)
    N = sum(cnt.values())
    s = ", ".join(f"{k} {v/N*100:.0f}%" for k, v in sorted(cnt.items(), key=lambda x: -x[1]))
    print(f"- {msl} → {heli} {face} {d}km {kw}: [{mode}] {s}")


if __name__ == "__main__":
    cs_table()
    strela_conds = [
        ("맑은 낮·하늘", dict()),
        ("맑은 낮·숲띠 300m", dict(bg="숲띠 300m")),
        ("맑은 낮·능선 1.5km", dict(bg="능선 1.5km")),
        ("연무 낮·하늘", dict(weather="연무")),
        ("연무 낮·숲띠", dict(weather="연무", bg="숲띠 300m")),
        ("야간(IR)", dict(night=True)),
    ]
    table("스트렐라-10M2 9M37M → AH-64A", ["9M37M"], "AH-64A", strela_conds)
    table("스트렐라-10 9M37 → AH-64A (맑은 낮·하늘 / 야간)", ["9M37"], "AH-64A", [strela_conds[0], strela_conds[-1]])
    table("채퍼럴 → Mi-24V (Lipa 장착)", ["MIM-72A", "MIM-72C", "MIM-72E", "MIM-72G"], "Mi-24V", [("주야 동일", dict())])
    table("채퍼럴 → Mi-24D (Lipa 없음)", ["MIM-72C", "MIM-72G"], "Mi-24D", [("주야 동일", dict())])
    print("\n### 내역 예시")
    breakdown("9M37M", "AH-64A", "후면", 2.5, night=True)
    breakdown("9M37M", "AH-64A", "전면", 3.5)
    breakdown("9M37M", "AH-64A", "전면", 3.5, bg="숲띠 300m")
    breakdown("MIM-72C", "Mi-24V", "전면", 3.5)
    breakdown("MIM-72C", "Mi-24V", "측면", 4.5)
    breakdown("MIM-72G", "Mi-24V", "측면", 4.5)
    breakdown("MIM-72A", "Mi-24V", "후면", 2.5)
