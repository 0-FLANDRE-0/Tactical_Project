#!/usr/bin/env python3
"""레이더 방공 vs 헬기 — RWR 3단계·재머·채프·ECCM 연결 시험 (게임 설계 검토용, 게임 코드 아님).

기반: sim_ad_heli.py (수색·추적·기관포·지령유도·내부 피해·혼돈·자동 귀환·발사 규율 10%)을 그대로 쓰고,
아래 전자전 초안(2026-12-10)만 더한다.

RWR 3단계
- 탐색 핑: 수색 레이더에 탐지됨 → 지형비행 헬기는 엄폐 우선(노출 구간 짧게).
- 추적 핑: 추적 레이더 락 → 재머 ON, 채프 1발, 지형비행 이동 중이면 즉시 엄폐 시도.
- 사격 경보: 지령유도 신호 감지(AH-64A APR-39 70%, Mi-24 SPO 계열 0%) 또는 눈으로 발사·예광탄 확인
  (미사일 50%, 기관포 80%) → 채프 2발, 3초 회피(유도 ×0.8), 공격 중이면 50% 확률로 공격 중단·이탈.
- 레이더 경보 감지: AH-64A APR-39 락 100%, Mi-24 SPO 계열 80%.
재머 (AH-64A ALQ-136급, 추적 레이더 전용)
- E = 0.55 × min(1, (거리 ÷ 3km)²) × (1 − ECCM)
- 추적 획득 시간 ×(1+2E), 추적 중 0.5초마다 상실 E×0.3, 기관포 명중 ×(1−0.5E), 지령유도 성공 ×(1−0.5E)
채프 (기만체 크기)
- 발당 추적 상실 = 기본(소형 26mm 25%, 중형 1×1×8in 40%) — 2026-12-10 상향 × (1−ECCM) × 운동계수
- 운동계수: 도플러 레이더(게파르트·롤란트·퉁구스카)는 헬기 이동 중 ×0.5, 호버 ×1.0 / 비도플러(쉴카·오사) ×1.0
- 적재: AH-64A M130 30칸 기본 채프 30(2026-12-10 결정), Mi-24V 기본 0(옵션 32).
광학 대체 추적 (주간만): 레이더 추적을 잃으면 게파르트·롤란트·오사·퉁구스카는 1.5초 뒤 광학 추적으로 전환
  (재머·채프 무시, 기관포 ×0.8, 유도 ×0.9). 쉴카는 불가. 야간 조건은 대체 불가.
RWR 세대: 1 구역형(엄폐 효율 0.60, 판단 지연 1.5초), 2 방위형(0.85, 0.5초), 3 방위+거리형(1.0, 0초, 사거리 밖이면 공격 유지).
조종사(관측·조종·정신력 같은 값): 육안 발사 확인 × 관측 발견 속도, 엄폐 성공 × 조종 활용률/0.92,
  회피 중 유도 배율 0.8+(0.92−활용률), 반응 지연 = 조종 반응 지연, 공격 중단 50% × 정신력 스트레스 배율.
ECCM: 쉴카 10%, 오사 30%, 퉁구스카 35%, 게파르트 40%, 롤란트 45%.
지령유도 미사일은 비행 중 (시야선 AND 추적) 이 1초 넘게 끊기면 실패.
실행: python3 scripts/sim_ad_heli_ew.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_ad_heli as S  # noqa: E402

DT = S.DT
ECCM = {"토르": .55, "게파르트": .40, "롤란트 2": .45, "퉁구스카": .35, "쉴카": .10, "오사-AKM": .30}
DOPPLER = {"게파르트", "롤란트 2", "퉁구스카", "토르"}
OPTICAL = {"게파르트", "롤란트 2", "퉁구스카", "오사-AKM", "토르"}
EWK = {
    "AH-64A": dict(jam=.55, chaff_base=.40, chaff=30, rwr_lock=1.0, rwr_launch=.70, gen=2),
    "Mi-24V": dict(jam=0.0, chaff_base=.25, chaff=0, rwr_lock=.80, rwr_launch=0.0, gen=1),
    "Mi-24V+채프": dict(jam=0.0, chaff_base=.25, chaff=32, rwr_lock=.80, rwr_launch=0.0, gen=1),
}
BT = 3000.0

# RWR 세대 (2026-12-10 사용자 방향): 엄폐 반응 효율, 판단 지연(초), 사거리 판단 가능
RWR_GEN = {1: (.60, 1.5, False), 2: (.85, .5, False), 3: (1.0, 0.0, True)}
PTS = [0, 15, 30, 45, 60, 75, 90, 100]
OBS = [.70, .80, .90, 1.0, 1.10, 1.20, 1.40, 1.55]        # 관측: 발견 속도
UTIL = [.80, .84, .88, .92, .95, .97, .99, 1.0]          # 조종: 성능 활용률
DELAY = [1.2, 1.0, .8, .6, .5, .4, .3, .25]              # 조종: 반응 지연
WILL = [1.35, 1.25, 1.12, 1.0, .90, .80, .62, .50]       # 정신력: 스트레스 증가 배율


def pilot(skill):
    """조종사 능력치 하나(관측·조종·정신력 동일)로 반응 계수."""
    o = S.lin(skill, PTS, OBS)
    u = S.lin(skill, PTS, UTIL)
    return dict(obs=o, hide=u / .92, evade=.8 + (.92 - u), delay=S.lin(skill, PTS, DELAY), abort=.5 * S.lin(skill, PTS, WILL))


def run_once(ad, kind, ew, profile, d0, da, attack_t, rng, use_ew=True, night=False, skill=45, gen=None):
    A = S.AD[ad]
    hk = "Mi-24V" if kind.startswith("Mi-24V") else kind
    h = S.Heli(hk, profile, d0, da, attack_t)
    W = EWK[ew]
    G = RWR_GEN[gen or W.get('gen', 2)]
    P = pilot(skill)
    react_ok = lambda: rng.random() < min(1, G[0] * P['hide'])
    pending = []  # (발동 시각, 반응)
    chaff = W["chaff"] if use_ew else 0
    eccm = ECCM[ad]
    detected = tracked = False
    mode = None  # "radar" | "optical"
    acq_t = None
    next_sweep = next_fire = next_chk = 0.0
    hidden_for = 0.0
    missiles = A["msl"][3] if A["msl"] else 0
    flights = []
    evade_until = -1
    warned = False
    lost_at = None
    t = 0.0
    shots = 0
    while t < 400 and not h.dead:
        h.step_vis(rng)
        chaos = t < h.chaos_until
        if not chaos:
            if h.phase == "접근":
                h.d -= 40 * DT
                if h.d <= h.da:
                    h.d, h.phase = h.da, "공격"
            elif h.phase == "공격":
                h.attack_left -= DT
                if h.attack_left <= 0:
                    h.success, h.phase = True, "이탈"
            elif h.phase == "이탈":
                h.d += 40 * DT
                if h.d > d0:
                    break
        vis = h.visible()
        moving = h.phase != "공격"
        E = W["jam"] * min(1, (h.d / BT) ** 2) * (1 - eccm) if (use_ew and mode == "radar") else 0.0
        alt_f = (.25 if h.noe and h.phase != "공격" else 1.0) * (.5 if h.phase == "공격" else 1.0)
        if h.phase == "공격" and not h.noe:
            alt_f = .5
        # 수색
        R, per = A["search"]
        if t >= next_sweep:
            next_sweep = t + per
            if vis and h.d < R and not detected:
                if rng.random() < h.H["tf"] * alt_f * (1 - .9 * (h.d / R) ** 2):
                    detected = True
                    E0 = W["jam"] * min(1, (h.d / BT) ** 2) * (1 - eccm) if use_ew else 0
                    acq_t = t + A["acq"] / h.H["tf"] * (1 + 2 * E0)
                    if use_ew and h.noe and moving and react_ok():  # 탐색 핑 → 엄폐 우선
                        h.vis_t = min(h.vis_t, rng.uniform(.5, 2.0) + G[1] + P['delay'])
        if detected and not tracked and acq_t is not None and t >= acq_t and vis and h.d < A["track"]:
            tracked, mode = True, "radar"
            if use_ew and rng.random() < W["rwr_lock"]:  # 추적 핑
                if chaff > 0:
                    chaff -= 1
                    if rng.random() < W["chaff_base"] * (1 - eccm) * (.5 if (ad in DOPPLER and moving) else 1.0):
                        tracked, lost_at = False, t
                if h.noe and moving and react_ok():
                    h.vis_t = min(h.vis_t, rng.uniform(.3, 1.0) + G[1] + P['delay'])
        # 재머에 의한 추적 상실 (0.5초마다)
        if tracked and mode == "radar" and t >= next_chk:
            next_chk = t + .5
            if E > 0 and rng.random() < E * .3:
                tracked, lost_at = False, t
        # 광학 대체 (주간)
        if not tracked and lost_at is not None and not night and ad in OPTICAL and vis and t >= lost_at + 1.5:
            tracked, mode, lost_at = True, "optical", None
        if not tracked and lost_at is not None and (night or ad not in OPTICAL) and t >= lost_at + A["acq"] / h.H["tf"] * (1 + 2 * E) and vis:
            tracked, mode, lost_at = True, "radar", None
        if not vis:
            hidden_for += DT
            if tracked and hidden_for > 2:
                tracked, detected, mode = False, False, None
        else:
            hidden_for = 0
        evading = t < evade_until or h.phase == "이탈" or chaos
        # 미사일 비행
        for f in list(flights):
            f["t"] -= DT
            if not (vis and tracked):
                f["blind"] += DT
            if f["t"] <= 0:
                flights.remove(f)
                if f["blind"] > 1.0:
                    continue
                gs = S.MSL[A["msl"][0]]
                p_g = gs[0][0] + (gs[0][1] - gs[0][0]) * min(1, f["d"] / A["msl"][1])
                if evading:
                    p_g *= P['evade'] if t < evade_until else .8
                if f["mode"] == "radar":
                    p_g *= 1 - .5 * f["E"]
                else:
                    p_g *= .9
                if rng.random() < p_g:
                    if rng.random() < gs[1]:
                        h.take_hit(rng, gs[3], .8, t)
                    else:
                        fz = gs[5] if (gs[5] and h.agl < 50) else gs[2]
                        if rng.random() < fz:
                            h.take_hit(rng, rng.uniform(*gs[4]), .8, t)
                if h.dead:
                    break
        # 사격
        fired = None
        if tracked and vis and t >= next_fire and not h.dead:
            if A["gun"] and h.d <= A["gun"][1]:
                key, rmax, n, dmg = A["gun"]
                p = S.lin(h.d, *S.GUNTAB[key])
                if h.phase == "공격":
                    p *= 1.5
                if chaos:
                    p *= 1.5
                p *= (1 - .5 * E) if mode == "radar" else .8
                q = rng.uniform(.5, 1.5)
                for _ in range(n):
                    if rng.random() < min(.95, p * q):
                        h.take_hit(rng, dmg, .6, t)
                        if h.dead:
                            break
                next_fire = t + 2.0
                fired = "gun"
            elif A["msl"] and missiles > 0 and h.d <= A["msl"][1] and S.expect_ok(A, h):
                missiles -= 1
                shots += 1
                flights.append(dict(t=h.d / A["msl"][2], d=h.d, blind=0.0, mode=mode, E=E))
                next_fire = t + 3.0
                fired = "msl"
        # 사격 경보 → 반응
        if use_ew and fired and not h.dead:
            seen = (rng.random() < W["rwr_launch"]) if (fired == "msl" and mode == "radar") else False
            seen = seen or rng.random() < min(.95, (.80 if fired == "gun" else .50) * P['obs'])
            if seen:
                evade_until = t + 3 + G[1] + P['delay']
                for _ in range(2):
                    if chaff > 0 and tracked and mode == "radar":
                        chaff -= 1
                        if rng.random() < W["chaff_base"] * (1 - eccm) * (.5 if (ad in DOPPLER and moving) else 1.0):
                            tracked, lost_at = False, t
                out_of_range = G[2] and h.d > .8 * (A["msl"][1] if A["msl"] else A["gun"][1])
                if h.phase == "공격" and not warned and not out_of_range and rng.random() < P['abort']:
                    h.phase = "이탈"
                warned = True
        t += DT
    return h, shots


ADS = ["게파르트", "쉴카", "퉁구스카", "롤란트 2", "오사-AKM", "토르"]


def table(kind, profile, d0, da, attack_t, night=False, N=2000):
    tag = " (야간: 광학 대체 불가)" if night else " (주간)"
    print(f"\n### {kind} {profile}, {da/1000:.1f}km에서 {attack_t:.0f}초 공격{tag}")
    print("| 방공 | 격추 (전자전 없음 → 있음) | 임무 성공 (없음 → 있음) |")
    print("|---|---:|---:|")
    for ad in ADS:
        res = []
        for ew in (False, True):
            rng = random.Random(1989)
            dead = ok = 0
            for _ in range(N):
                h, _ = run_once(ad, kind, kind, profile, d0, da, attack_t, rng, use_ew=ew, night=night)
                dead += h.dead
                ok += h.success and not h.dead
            res.append((dead / N * 100, ok / N * 100))
        print(f"| {ad} | {res[0][0]:.0f}% → **{res[1][0]:.0f}%** | {res[0][1]:.0f}% → {res[1][1]:.0f}% |")


def skill_table(kind, profile, d0, da, attack_t, N=1500):
    print(f"\n### {kind} {profile}, {da/1000:.1f}km 공격 — 조종사 능력치·RWR 세대별 (격추 / 임무 성공)")
    cols = [(30, None), (45, None), (75, None), (45, 1), (45, 2), (45, 3)]
    print("| 방공 | " + " | ".join(f"능력 {sk}" + (f" RWR {g}세대" if g else "") for sk, g in cols) + " |")
    print("|---|" + "---:|" * len(cols))
    for ad in ["게파르트", "롤란트 2", "오사-AKM", "퉁구스카"]:
        cells = []
        for sk, g in cols:
            rng = random.Random(1989)
            dead = ok = 0
            for _ in range(N):
                h, _ = run_once(ad, kind, kind, profile, d0, da, attack_t, rng, skill=sk, gen=g)
                dead += h.dead
                ok += h.success and not h.dead
            cells.append(f"{dead/N*100:.0f} / {ok/N*100:.0f}")
        print(f"| {ad} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    if "skill" in sys.argv:
        skill_table("AH-64A", "지형비행", 9000, 5000, 20)
        skill_table("AH-64A", "지형비행", 9000, 2500, 15)
        skill_table("Mi-24V", "지형비행", 9000, 2500, 15)
        sys.exit()
    table("AH-64A", "지형비행", 9000, 5000, 20)
    table("AH-64A", "지형비행", 9000, 5000, 20, night=True)
    table("AH-64A", "지형비행", 9000, 2500, 15)
    table("AH-64A", "고고도", 9000, 5000, 20)
    table("Mi-24V", "지형비행", 9000, 2500, 15)
    table("Mi-24V+채프", "지형비행", 9000, 2500, 15)
