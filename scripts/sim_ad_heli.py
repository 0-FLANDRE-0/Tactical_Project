#!/usr/bin/env python3
"""방공 차량 1대 vs 공격헬기 1기 시험 (게임 설계 검토용, 게임 코드 아님).

정본(값 사본): 수색·추적 RADAR_SEARCH_TRACKING.md §4-D, 미사일 판정 §4-E, 기관포 발당 명중률 AA_GUN_HIT_PROBABILITY.md §3-A,
헬기 내부 피해·혼돈·자동 귀환 AIR_DAMAGE_AND_STATES.md, 헬기 HP·방향별 확률 장갑 AH64A.md / MI24_D_V_P.md, 미사일 피해 각 탄약 정본.

시험용 가정(정본에 없음):
- 헬기는 출발 거리에서 방공 쪽으로 40m/s 접근 → 공격 거리에서 공격 노출(호버링) → 진입 경로 역순 이탈. 공격 노출 시간을 다 채우면 '임무 성공'.
- 지형 비행(AGL 30m): 이동 중 시야선이 보였다(평균 4초) 가렸다(평균 6초) 반복, 공격 중에는 팝업으로 계속 노출. 고고도(AGL 150m): 항상 노출.
- 광학 탐지: 지상 관측식 탐지 단계 + 분류(사격 가능) 시간, 하늘 배경 ×1.5 / 지형 배경 ×0.7. 획득 후 2초 뒤 추적.
- 탄 1발 피해(헬기 장갑 비교 후 평균): 게파르트 DM21 150, 퉁구스카 HEF 130, 쉴카 3:1 탄띠 평균 90, M163 3:1 평균 60 HP.
- 점사: 1초 사격 + 1초 재조준. 점사 조준 품질 U(0.5,1.5)를 점사 전체가 공유.
- 미사일 발사: 예상 명중률 20% 이상일 때만(지령유도는 지형비행 이동 표적에 시야선 유지 확률 exp(−비행시간/4초) 반영).
- 미사일 비행 속도: 롤란트 500m/s, 9M311 600m/s, 9M37M·MIM-72 400m/s. 발사 간격 3초. 적외선 미사일은 기만(플레어·IRCM) 성공 30% 가정.
- 내부 피해: 전면 피격(접근·공격), 후면 피격(이탈). 모듈 점수·부상 점수는 sim_internal_damage 함수 재사용. 혼돈 중 고도 3m/s 하강.
실행: python3 scripts/sim_ad_heli.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_internal_damage as I  # noqa: E402

DT = 0.25

HELI = {
    "AH-64A": dict(hp=325, tf=0.7, armor={"전면": [(25, .50), (12, .25), (8, .25)], "후면": [(12, .78), (8, .22)]}, copilot=True),
    "Mi-24V": dict(hp=400, tf=0.9, armor={"전면": [(25, .50), (18, .30), (10, .20)], "후면": [(18, .70), (10, .30)]}, copilot=True),
}

AD = {
    #           수색(km,주기s), 추적km, 획득s배수, 광학형, 기관포(표, 최대m, 발/점사, 피해), 미사일
    "게파르트": dict(search=(15000, 1.0), track=12000, acq=2.0, gun=("G", 4000, 18, 150), msl=None),
    "롤란트 2": dict(search=(16000, 1.0), track=13000, acq=2.0, gun=None, msl=("Roland", 6300, 500, 10, True)),
    "퉁구스카": dict(search=(18000, 1.0), track=13000, acq=2.0, gun=("T", 4000, 40, 130), msl=("9M311", 8000, 600, 4, True)),
    "쉴카": dict(search=(12000, 2.0), track=8000, acq=3.0, gun=("S", 3000, 60, 90), msl=None),
    "M163": dict(search=None, track=None, acq=None, gun=("M", 1500, 50, 60), msl=None),
    "스트렐라-10M2": dict(search=None, track=None, acq=None, gun=None, msl=("9M37M", 5000, 400, 8, False)),
    "오사-AKM": dict(search=(20000, 2.0), track=14000, acq=2.0, gun=None, msl=("9M33M3", 10000, 500, 6, True)),
    "토르": dict(search=(25000, 1.0), track=15000, acq=1.4, gun=None, msl=("9M330", 12000, 650, 8, True)),
    "채퍼럴": dict(search=None, track=None, acq=None, gun=None, msl=("MIM-72G", 5000, 400, 8, False)),
}
GUNTAB = {  # 거리(m) → 발당 명중률
    "G": ([500, 1000, 2000, 3000, 3500, 4000], [.30, .22, .12, .065, .04, .015]),
    "T": ([500, 1000, 2000, 3000, 4000], [.25, .18, .09, .04, .015]),
    "S": ([500, 1000, 1500, 2000, 3000], [.18, .12, .07, .04, .01]),
    "M": ([300, 500, 1000, 1500], [.20, .15, .07, .015]),
}
MSL = {  # 유도 성공(근, 원), 직격 비율, 신관, 직격 HP, 근접 HP 범위, 저고도 신관
    "Roland": ((.75, .55), .40, .85, 395, (155, 295), None),
    "9M311": ((.65, .50), .35, .70, 415, (185, 285), .50),
    "9M330": ((.80, .60), .40, .85, 440, (190, 330), .80),
    "9M33M3": ((.70, .50), .35, .80, 450, (200, 340), .70),
    "9M37M": ((.60, .60), .50, .80, 375, (140, 245), None),
    "MIM-72G": ((.65, .65), .50, .80, 360, (130, 245), None),
}
AIR_MOD = {"높음": .60, "중간": .35, "낮음": .15}
AIR_CREW = {"높음": .50, "중간": .30, "낮음": .12}


def lin(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1] if x <= xs[-1] else 0.0
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


class Heli:
    def __init__(self, kind, profile, d0, da, attack_t):
        self.k, self.H = kind, HELI[kind]
        self.hp = self.H["hp"]
        self.d, self.da, self.attack_left = d0, da, attack_t
        self.phase = "접근"
        self.agl = 30 if profile == "지형비행" else 150
        self.noe = profile == "지형비행"
        self.vis = not self.noe
        self.vis_t = 0.0
        self.inj, self.mod = {}, {}
        self.chaos_until = -1
        self.chaos_count = 0
        self.dead = False
        self.rtb = False
        self.success = False

    def visible(self):
        return self.vis or self.phase == "공격"

    def step_vis(self, rng):
        if not self.noe or self.phase == "공격":
            return
        self.vis_t -= DT
        if self.vis_t <= 0:
            self.vis = not self.vis
            self.vis_t = rng.expovariate(1 / (4 if self.vis else 6))

    def face(self):
        return "후면" if self.phase == "이탈" else "전면"

    def take_hit(self, rng, dmg, frag, t):
        """피해 + 내부 판정 + 혼돈."""
        face = self.face()
        R = 0
        u = rng.random()
        for ke, p in self.H["armor"][face]:
            u -= p
            if u <= 0:
                R = ke
                break
        self.hp -= dmg
        before = {m: I.inj_state(self.inj.get(m, 0)) for m in ("조종사", "사수")}
        if face == "전면":
            crew = {"조종사": "높음", "사수": "높음"}
            mods = {"센서": "높음", "기관포": "중간", "엔진": "낮음"}
        else:
            crew = {"조종사": "낮음", "사수": "낮음"}
            mods = {"꼬리로터": "높음", "엔진": "중간"}
        for m, g in crew.items():
            if rng.random() < AIR_CREW[g] * frag:
                self.inj[m] = min(100, self.inj.get(m, 0) + rng.uniform(*I.INJ_RANGE) * I.inj_mult(frag))
        for m, g in mods.items():
            if rng.random() < AIR_MOD[g] * frag:
                self.mod[m] = min(100, self.mod.get(m, 0) + I.mod_add(rng, frag, 1.0))
        chaos = 0
        a = I.inj_state(self.inj.get("조종사", 0))
        if a != before["조종사"]:
            if rng.random() < (.80 if a == "중상" else .40):
                chaos = rng.uniform(5, 10)
        if dmg > .25 * self.H["hp"] and rng.random() < .20:
            chaos = max(chaos, rng.uniform(3, 6))
        tr = I.mod_state(self.mod.get("꼬리로터", 0))
        if tr == "기능상실":
            self.dead = True
            return
        if tr == "심각":
            chaos = max(chaos, rng.uniform(5, 10))
        if self.hp <= 0:
            self.dead = True
            return
        if chaos > 0:
            if self.H["copilot"] and I.inj_state(self.inj.get("사수", 0)) != "중상":
                chaos *= .5
            if self.agl < 15 or self.agl - 3 * chaos <= 0:
                self.dead = True
                return
            self.chaos_until = t + chaos
            self.chaos_count += 1
        # 자동 귀환
        if (self.hp < .3 * self.H["hp"] or I.mod_state(self.mod.get("엔진", 0)) == "기능상실"
                or I.inj_state(self.inj.get("조종사", 0)) == "중상"):
            if self.phase != "이탈":
                self.rtb = True
                self.phase = "이탈"


def expect_ok(A, h):
    """발사 전 예상 명중률(2026-12-10 사용자 결정, SAM 공통) ≥ 10%일 때만 발사(§4-G 기본 태세).
    지령유도: 비행시간 동안 시야선 유지 확률 = 공격 중(팝업 고정) 1.0, 지형비행 이동 중 exp(−비행시간/4초)."""
    key, rmax, spd, n, cmd = A["msl"]
    gs = MSL[key]
    frac = min(1, h.d / rmax)
    p = gs[0][0] + (gs[0][1] - gs[0][0]) * frac
    if cmd and h.noe and h.phase != "공격":
        p *= math.exp(-(h.d / spd) / 4)
    fz = gs[5] if (gs[5] and h.agl < 50) else gs[2]
    return p * (gs[1] + (1 - gs[1]) * fz) >= 0.10


def run_once(ad_name, kind, profile, d0, da, attack_t, rng):
    A = AD[ad_name]
    h = Heli(kind, profile, d0, da, attack_t)
    detected = tracked = False
    acq_t = None
    opt_prog = 0.0
    next_sweep = 0.0
    hidden_for = 0.0
    next_fire = 0.0
    missiles = A["msl"][3] if A["msl"] else 0
    flights = []
    t = 0.0
    ever_det = ever_trk = False
    while t < 400 and not h.dead:
        h.step_vis(rng)
        chaos = t < h.chaos_until
        # 이동
        if not chaos:
            if h.phase == "접근":
                h.d -= 40 * DT
                if h.d <= h.da:
                    h.d = h.da
                    h.phase = "공격"
            elif h.phase == "공격":
                h.attack_left -= DT
                if h.attack_left <= 0:
                    h.success = True
                    h.phase = "이탈"
            elif h.phase == "이탈":
                h.d += 40 * DT
                if h.d > d0:
                    break
        vis = h.visible()
        alt_f = (.25 if h.noe and h.phase != "공격" else 1.0) * (.5 if h.phase == "공격" else 1.0)
        if h.phase == "공격" and not h.noe:
            alt_f = .5
        # 탐지
        if A["search"]:
            R, per = A["search"]
            if t >= next_sweep:
                next_sweep = t + per
                if vis and h.d < R and not detected:
                    p = h.H["tf"] * alt_f * (1 - .9 * (h.d / R) ** 2)
                    if rng.random() < p:
                        detected = ever_det = True
                        acq_t = t + A["acq"] / h.H["tf"]
            if detected and not tracked and acq_t is not None and t >= acq_t and vis and h.d < A["track"]:
                tracked = ever_trk = True
        else:
            if vis and not tracked:
                bg = 1.5 if not h.noe or h.phase == "공격" else .7
                det_r = min(10000, 10000 * bg)
                cls_r = 5000 * bg
                if h.d < cls_r:
                    need = 4 * (.5 + 1.5 * (h.d / det_r) ** 2) + 3 * (.5 + 1.5 * (h.d / cls_r) ** 2) + 2
                    opt_prog += DT / need
                    if opt_prog >= 1:
                        tracked = ever_trk = detected = ever_det = True
        if not vis:
            hidden_for += DT
            if tracked and hidden_for > 2:
                tracked = False
                detected = A["search"] is None and False
                opt_prog = 0.5 if A["search"] is None else opt_prog
        else:
            hidden_for = 0
        # 미사일 비행
        for f in list(flights):
            f["t"] -= DT
            if A["msl"][4] and not vis:
                f["blind"] += DT
            if f["t"] <= 0:
                flights.remove(f)
                if f["blind"] > 1.0:
                    continue
                gs = MSL[A["msl"][0]]
                rng_frac = min(1, f["d"] / A["msl"][1])
                p_g = gs[0][0] + (gs[0][1] - gs[0][0]) * rng_frac
                if h.phase == "이탈" or chaos:
                    p_g *= .8
                if not A["msl"][4] and rng.random() < .30:
                    continue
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
        if tracked and vis and t >= next_fire and not h.dead:
            if A["gun"] and h.d <= A["gun"][1]:
                key, rmax, n, dmg = A["gun"]
                p = lin(h.d, *GUNTAB[key])
                if h.phase == "공격":
                    p *= 1.5
                if chaos:
                    p *= 1.5
                q = rng.uniform(.5, 1.5)
                for _ in range(n):
                    if rng.random() < min(.95, p * q):
                        h.take_hit(rng, dmg, .6, t)
                        if h.dead:
                            break
                next_fire = t + 2.0
            elif A["msl"] and missiles > 0 and h.d <= A["msl"][1] and expect_ok(A, h):
                missiles -= 1
                flights.append(dict(t=h.d / A["msl"][2], d=h.d, blind=0.0))
                next_fire = t + 3.0
        if h.success and h.phase == "이탈" and h.d > d0:
            break
        t += DT
    return h, ever_det, ever_trk


def table(kind, profile, d0, da, attack_t, N=3000):
    print(f"\n### {kind} {profile}, {d0/1000:.0f}km에서 접근 → {da/1000:.1f}km에서 {attack_t:.0f}초 공격 노출 → 이탈")
    print("| 방공 | 탐지 | 추적 | **격추** | 혼돈 1회 이상 | 자동 귀환(임무 포기) | **임무 성공** |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for ad in AD:
        rng = random.Random(1989)
        c = dict(det=0, trk=0, dead=0, chaos=0, rtb=0, ok=0)
        for _ in range(N):
            h, d, tr = run_once(ad, kind, profile, d0, da, attack_t, rng)
            c["det"] += d
            c["trk"] += tr
            c["dead"] += h.dead
            c["chaos"] += h.chaos_count > 0
            c["rtb"] += h.rtb and not h.dead
            c["ok"] += h.success and not h.dead
        print(f"| {ad} | {c['det']/N*100:.0f}% | {c['trk']/N*100:.0f}% | {c['dead']/N*100:.0f}% | {c['chaos']/N*100:.0f}% | {c['rtb']/N*100:.0f}% | {c['ok']/N*100:.0f}% |")


if __name__ == "__main__":
    table("AH-64A", "지형비행", 9000, 5000, 20)
    table("AH-64A", "고고도", 9000, 5000, 20)
    table("AH-64A", "지형비행", 9000, 2500, 15)
    table("Mi-24V", "지형비행", 9000, 2500, 15)
