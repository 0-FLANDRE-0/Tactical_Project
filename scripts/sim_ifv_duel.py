#!/usr/bin/env python3
"""IFV 1:1 정면 교전 시험 (게임 설계 검토용, 게임 코드 아님).

정본(값은 사본): IFV 정면 2분할 HULL_FRONT_BANDS.md §3-A, 실루엣 SILHOUETTE.md §C, 기관포 AP 곡선 AUTOCANNON_DAMAGE.md §1-A,
IFV 내부 배치·소화 INTERNAL_DAMAGE_LAYOUT.md §4-H, 경장갑 내부 r 보정(§2), 부상·모듈 점수(sim_internal_damage).

시험용 가정(정본에 없음):
- 점사: 기관포 1회 사격 = 3발(각 발 독립 착탄), 재조준 1.5초, 첫 조준 3초(협동 배율), 주간 관측 시간은 sim_duel 식.
- 기관포 산포 σ = 0.30 + 0.25 × 거리(km) m (2km 0.8m, 전차포 0.5m보다 넓음). 전차포는 0.5m(2km 기준, 거리 비례).
- 관통력은 10m → 2km 0° 값 사이 선형 보간. 정면 0° 교전.
- 스트레스·흔들림·공황은 생략(전차 시험 도구에 있음). 강타 사건은 집계만.
- 포탑 즉용탄 탄약 사건: 발생 중간(.20 × 점화), 치명 중간(.35). IFV 탄약 치명 비율 정본은 미정.
- 승리 조건: HP 0, 탄약 치명 사고. 엔진 기능 상실(기동 불능)과 주포/약실 기능 상실은 따로 집계.
실행: python3 scripts/sim_ifv_duel.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402

# 2026-12-10 2차: 평탄 구간 r 45%까지 연장(사용자), 나머지 기준점은 같은 폭만큼 뒤로
S.CURVES["AC"] = ([0, .08, .45, .60, .75, .90], [.70, 1.0, 1.0, .60, .35, .20])
LIGHT_R = S.CURVES["AC"]  # 경장갑 내부 r 보정(같은 모양)
# 전차포 KE의 경장갑 상대 규칙(2026-12-10 2차 시험값): 과관통 하한 0.70, 경장갑 피해 배율 ×1.4, 내부 r 보정 하한 0.70
TANK_LIGHT_FLOOR, TANK_LIGHT_MULT = .70, 1.4


def thick_mult(R):
    """파편 계수 두께 배율(2026-12-10 2차 시험값): 맞은 장갑 KE 20 이하 0.5 → 80 이상 1.0 선형."""
    return max(.5, min(1.0, .5 + .5 * (R - 20) / 60))


I.CLASS["AC-AP"] = (.60, .15)  # 기본 파편 0.2 → 0.6 (두께 배율과 곱해 경장갑 0.3~0.6)

# 실루엣(지상고, 포탑 지붕, 차체 폭, 차체높이비, 포탑폭비), HP, 차체 띠, 포탑(KE, ERA, 피복)
IFV = {
    "BMP-2": dict(sil=(0.42, 2.07, 2.94, .73, .54), hp=500,
                  hull=[("하부", 0, .76, 50, None, 0, 0), ("경사판", .76, 1, 80, None, 0, .78)], tur=(30, None, 0),
                  crew=["조종수", "전차장", "포수"], pax=7),
    "M2A1": dict(sil=(0.45, 2.65, 3.28, .74, .56), hp=550,
                 hull=[("하부", 0, .35, 20, None, 0, 0), ("상부", .35, 1, 45, None, 0, 0)], tur=(35, None, 0),
                 crew=["조종수", "전차장", "포수"], pax=7),
    "M2A2": dict(sil=(0.45, 2.65, 3.28, .74, .56), hp=650,
                 hull=[("하부", 0, .35, 70, None, 0, 0), ("상부", .35, 1, 80, None, 0, 0)], tur=(80, None, 0),
                 crew=["조종수", "전차장", "포수"], pax=6, liner="완전"),
    "Marder 1A3": dict(sil=(0.45, 2.95, 3.24, .61, .46), hp=600,
                       hull=[("하부", 0, .39, 80, None, 0, 0), ("상부", .39, 1, 100, None, 0, 0)], tur=(40, None, 0),
                       crew=["조종수", "전차장", "포수"], pax=6),
}
for k, v in IFV.items():
    S.TARGETS[k] = v

# 무기: (10m KE, 2km KE, 기본 HP, 곡선, 발/사격, 재조준 s, 탄종 계수 클래스, 탑재 AP 발수)
GUN = {
    "M791": (80, 55, 87, "AC", 3, 1.5, "AC-AP", 70),
    "M919": (100, 75, 78, "AC", 3, 1.5, "AC-AP", 70),
    "3UBR6": (65, 30, 85, "AC", 3, 1.5, "AC-AP", 160),
    "3UBR8": (80, 70, 82, "AC", 3, 1.5, "AC-AP", 160),
    "DM63": (65, 40, 42, "AC", 3, 1.5, "AC-AP", 300),
    "M829A1": (None, 555, 380, "120", 1, 5.98, "APFSDS-DU", 25),
}
CREW_V = {"일반": 23, "전문": 53, "정예": 83}


def pen_at(g, d):
    a, b = GUN[g][0], GUN[g][1]
    if a is None:
        return b
    return a + (b - a) * min(d, 2000) / 2000


def interp(x, xs, ys):
    return S.interp(x, xs, ys)


def ifv_internal(rng, tgt, face, cls, r, st, R=50):
    """IFV 내부 판정(§4-H 엔진 전방형). st: 상태 dict(부상 점수, 모듈 점수, 결과 카운트)."""
    frag, ign = I.CLASS[cls]
    frag *= thick_mult(R)
    rf = interp(r, *LIGHT_R)
    if not cls.startswith("AC"):
        rf = max(rf, TANK_LIGHT_FLOOR)
    L = I.SPALL[IFV[tgt].get("liner")]
    G = I.CREW_G
    if face == "차체 전면":
        crew_w = {"조종수": G["중간"], "전차장": G["낮음"], "포수": G["낮음"]}
        pax_w, mods = G["매우낮음"], {"엔진": "높음", "주행장치": "중간"}
        fuel, ammo = I.AMMO_G["낮음"], 0
    else:  # 포탑 전면
        crew_w = {"조종수": G["매우낮음"], "전차장": G["높음"], "포수": G["높음"]}
        pax_w, mods = 0, {"사격통제": "높음", "주포/약실": "중간", "관측장비": "중간", "선회장치": "낮음"}
        fuel, ammo = 0, I.AMMO_G["중간"]
    for m, p in crew_w.items():
        if rng.random() < p * frag * rf * L["crew"]:
            st["inj"][m] = min(100, st["inj"].get(m, 0) + rng.uniform(*I.INJ_RANGE) * I.inj_mult(frag) * rf * L["inj"])
    for i in range(IFV[tgt]["pax"]):
        if pax_w and rng.random() < pax_w * frag * rf * L["crew"]:
            k = f"보병{i}"
            st["inj"][k] = min(100, st["inj"].get(k, 0) + rng.uniform(*I.INJ_RANGE) * I.inj_mult(frag) * rf * L["inj"])
    for mn, g in mods.items():
        if rng.random() < I.MOD_G[g] * frag * rf * L["mod"]:
            st["mod"][mn] = min(100, st["mod"].get(mn, 0) + I.mod_add(rng, frag, rf))
    if fuel and rng.random() < fuel * ign * rf:
        st["fires"] += 1
    if ammo and rng.random() < ammo * ign * rf:
        if rng.random() < I.FATAL_G["중간"]:
            return "치명"
    return None


class Unit:
    def __init__(self, veh, gun, grade):
        self.veh, self.gun, self.v = veh, gun, CREW_V[grade]
        self.grade = grade
        self.hp = S.TARGETS[veh]["hp"]
        self.ap = GUN[gun][7]
        self.st = dict(inj={}, mod={}, fires=0)
        self.dead = None
        self.ready = 0.0
        self.first = True
        self.fired = 0
        self.hits = self.pens = self.strikes = 0


def obs_time(v, d):
    spd = [.70, .80, .90, 1.0, 1.10, 1.20, 1.40, 1.55]
    pts = [0, 15, 30, 45, 60, 75, 90, 100]
    s = S.interp(v, pts, spd)
    t = 4 * (.5 + 1.5 * (d / 10000) ** 2) + 3 * (.5 + 1.5 * (d / 5000) ** 2) + 4 * (.5 + 1.5 * (d / 3000) ** 2)
    return t / s


def shoot(sh, tg, d, rng):
    g = GUN[sh.gun]
    P = pen_at(sh.gun, d)
    sigma = (0.30 + 0.25 * d / 1000) if g[3] == "AC" else 0.5 * d / 2000 + 0.05
    k_aim, shift = S.skill_params(sh.v)
    key = f"_i{round(k_aim,3)}_{round(shift,3)}"
    S.SKILL[key] = (k_aim, shift)
    Z = S.zones(tg.veh, sigma, 0, key, P)
    for _ in range(min(g[4], sh.ap)):
        sh.ap -= 1
        sh.fired += 1
        u = rng.random()
        acc = 0.0
        hit = None
        for z in Z:
            acc += z[1]
            if u < acc:
                hit = z
                break
        if hit is None:
            continue
        sh.hits += 1
        name, _, R, era, _, ric = hit
        if ric and rng.random() < ric:
            continue
        face = "포탑 전면" if name == "포탑" else "차체 전면"
        if P < R:
            dd = (R - P) / P
            if dd < S.NONPEN["D"] and rng.random() < S.NONPEN["p"]:
                tg.hp -= g[2] * S.NONPEN["A"] * S.inv_sq(dd, S.NONPEN["D"], S.NONPEN["k"])
            else:
                sh.strikes += 1
            continue
        sh.pens += 1
        r = (P - R) / P
        mult = S.interp(r, *S.CURVES[g[3]])
        if g[3] != "AC":
            mult = max(mult, TANK_LIGHT_FLOOR) * TANK_LIGHT_MULT
        tg.hp -= g[2] * mult
        if ifv_internal(rng, tg.veh, face, g[6], r, tg.st, R) == "치명":
            tg.dead = "치명"
            return
        if tg.hp <= 0:
            tg.dead = "HP"
            return


def duel(a, b, d, rng, tmax=240):
    A, B = Unit(*a), Unit(*b)
    A.ready, B.ready = obs_time(A.v, d) + 3.0, obs_time(B.v, d) + 3.0
    t = 0.0
    while t < tmax and not (A.dead or B.dead):
        for sh, tg in ((A, B), (B, A)):
            if sh.dead or tg.dead or sh.ap <= 0 or t < sh.ready:
                continue
            if I.mod_state(sh.st["mod"].get("주포/약실", 0)) == "기능상실":
                continue
            shoot(sh, tg, d, rng)
            g = GUN[sh.gun]
            sh.ready = t + g[5] + (g[4] - 1) * 0.3
        if (A.ap <= 0 or A.dead) and (B.ap <= 0 or B.dead):
            break
        t += 0.1
    return A, B, t


def summary(label, a, b, d, N=2000):
    rng = random.Random(1989)
    wa = wb = 0
    tt = []
    fa = fb = 0
    immo = 0
    crew_inj = pax_inj = 0
    for _ in range(N):
        A, B, t = duel(a, b, d, rng)
        if B.dead and not A.dead:
            wa += 1
            tt.append(t)
            loser = B
        elif A.dead and not B.dead:
            wb += 1
            tt.append(t)
            loser = A
        else:
            loser = None
        fa += A.fired
        fb += B.fired
        if loser:
            immo += I.mod_state(loser.st["mod"].get("엔진", 0)) == "기능상실"
            crew_inj += sum(1 for k, v in loser.st["inj"].items() if not k.startswith("보병") and I.inj_state(v) != "정상")
            pax_inj += sum(1 for k, v in loser.st["inj"].items() if k.startswith("보병") and I.inj_state(v) != "정상")
    n = (wa + wb) or 1
    mt = sum(tt) / len(tt) if tt else float("nan")
    print(f"| {label} | {d}m | {wa/N*100:.0f}% | {wb/N*100:.0f}% | {mt:.0f}s | {fa/N:.0f} / {fb/N:.0f} | "
          f"{crew_inj/n:.1f} / {pax_inj/n:.1f} | {immo/n*100:.0f}% |")


if __name__ == "__main__":
    print("| A vs B (정면, 전문 대 전문) | 거리 | A 승 | B 승 | 결착 | 발사 A / B | 패자 부상 승무원 / 보병 | 패자 엔진 기능상실 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    E = "전문"
    for d in (1000, 2000):
        summary("M2A1(M791) vs BMP-2(3UBR6)", ("M2A1", "M791", E), ("BMP-2", "3UBR6", E), d)
    summary("M2A1(M791) vs BMP-2(3UBR8)", ("M2A1", "M791", E), ("BMP-2", "3UBR8", E), 1000)
    summary("M2A2(M791) vs BMP-2(3UBR6)", ("M2A2", "M791", E), ("BMP-2", "3UBR6", E), 1000)
    summary("Marder 1A3(DM63) vs BMP-2(3UBR6)", ("Marder 1A3", "DM63", E), ("BMP-2", "3UBR6", E), 1000)
    summary("Marder 1A3(DM63) vs BMP-2(3UBR8)", ("Marder 1A3", "DM63", E), ("BMP-2", "3UBR8", E), 1000)
    summary("M2A1(M919) vs BMP-2(3UBR8)", ("M2A1", "M919", E), ("BMP-2", "3UBR8", E), 1000)
    print()
    # 전차포 날탄 vs BMP-2: 몇 발에 끝나나(일방 사격)
    rng = random.Random(7)
    shots = []
    inj = []
    for _ in range(3000):
        T = Unit("BMP-2", "3UBR6", E)
        sh = Unit("M2A1", "M829A1", E)  # 차체 자리는 무관, 무기만 사용
        n = 0
        while not T.dead and n < 30:
            shoot(sh, T, 2000, rng)
            n += 1
        shots.append(n)
        inj.append(sum(1 for k, v in T.st["inj"].items() if I.inj_state(v) != "정상"))
    print(f"M829A1 → BMP-2 (2km 정면): 격파까지 평균 {sum(shots)/len(shots):.2f}발, 격파 시점 부상자(승무원+보병) 평균 {sum(inj)/len(inj):.2f}명")
    # 관통 1발 격파 비율
    rng = random.Random(9)
    one = 0
    for _ in range(4000):
        T = Unit("BMP-2", "3UBR6", E)
        sh = Unit("M2A1", "M829A1", E)
        while not T.dead and sh.pens == 0 and sh.fired < 30:
            shoot(sh, T, 2000, rng)
        if sh.pens == 1 and T.dead:
            one += 1
    print(f"M829A1 → BMP-2: 첫 관통으로 격파되는 비율 {one/4000*100:.0f}%")
