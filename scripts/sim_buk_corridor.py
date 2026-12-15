#!/usr/bin/env python3
"""부크-M1 포대 vs 2기 편대 CAS·공격헬기 — 대응 수단 시험 (2026-12-15, 게임 설계 검토용, 게임 코드 아님).

정본·초안 수치:
- 부크: archive/library/vehicles/1989/air_defense/BUK_9K37M1.md (발사차 2, 각 즉응 4발, 채널 1, 기본 2발 일제,
  발사 12km·최소 2km·최저 30m, 클러터 30~200m, 반응 15초, ECCM 55%, 9M38M1 850m/s, 직격 950/근접 410~715,
  유도 85%·직격 30%·근접신관 90%(AGL 50m 미만 80%), 시야선 1초 넘게 끊기면 실패, 광학 대체 유도 불가).
- 전자전: RADAR_EW_RWR_JAMMER_CHAFF.md (재머 E = 상한 × min(1,(d/번스루)²) × (1−ECCM), 획득 ×(1+2E),
  0.5초마다 상실 E×0.3, 유도 ×(1−0.5E) / 채프 발당 기본 × (1−ECCM) × 운동계수 / RWR 3단계 반응 / 조종사 능력치 45).
- 수색: 9S18 30km, 4초 회전. 탐지 = 0.95 × 고도 계수 × (1 − 0.9(d/R)²), 시야선 있을 때만.
단순화: 기체 내부 모듈 피해는 생략(HP만). 피격 후 생존하면 자동 귀환(임무 실패). 표적은 부크 앞 6km.
실행: python3 scripts/sim_buk_corridor.py [N] [burn=번스루m]
"""
import random
import sys

DT = 0.1
N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1000
BURN = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("burn=")), 12000.0)  # 중방공 확정값

ECCM = 0.55
GUIDE, DIRECT, FUZE, FUZE_LOW = 0.85, 0.30, 0.90, 0.80
DMG_D, DMG_P = 950, (410, 715)
VM, RMAX, RMIN, ALT_MIN, CL_TOP = 850.0, 12000.0, 2000.0, 30.0, 200.0
SEARCH_R, SWEEP, REACT, ACQ = 30000.0, 4.0, 15.0, 3.0
# 조종사 45: 엄폐 ×0.96(hide), 회피 유도 배율 0.83, 반응 지연 0.6초, 공격 중단 50%
EVADE, ABORT, DELAY = 0.83, 0.50, 0.6

AC = {
    # hp, 속도, 순항 고도, 공격 고도, 공격 시간, 시야(평균 보임/숨음 초, None=항상), 재머 상한, 채프 칸, 채프 기본, RWR(락, 발사경보), 탐지 고도계수
    "A-10A": dict(hp=625, v=180, att_t=60),
    "Mi-24V": dict(hp=400, v=60, att_t=40),
    "AH-64A": dict(hp=325, v=60, att_t=40),
}
PROF = {
    "중고도 3,000m": dict(alt=3000, att_alt=3000, vis=None, det=1.0),
    "저고도 150m 지형 비행": dict(alt=150, att_alt=600, vis=(6, 6), det=0.6),   # 공격 때 600m로 팝업
    "저고도 150m + 팝업 공격": dict(alt=150, att_alt=600, vis=(6, 6), det=0.6, att_vis=(10, 10)),  # 공격 때 10초 노출·10초 숨음 반복
    "헬기 지형 비행 30m": dict(alt=30, att_alt=60, vis=(3, 10), det=0.4, att_vis=(8, 12)),  # 공격 때 60m 팝업(평균 8초 노출, 12초 숨음)
}
EW = {
    "없음": dict(jam=0.0, chaff=0, cb=0.40),
    "채프": dict(jam=0.0, chaff=60, cb=0.40),
    "채프+재머": dict(jam=0.55, chaff=60, cb=0.40),
}
RWR = {"A-10A": (1.0, 0.90), "AH-64A": (1.0, 0.70), "Mi-24V": (0.80, 0.0)}


def clutter(alt):
    if alt < ALT_MIN:
        return 0.0
    return 1.0 if alt >= CL_TOP else 0.4 + 0.6 * (alt - ALT_MIN) / (CL_TOP - ALT_MIN)


class Plane:
    def __init__(self, k, prof, ew, rng, off):
        self.k, self.A, self.P, self.W = k, AC[k], PROF[prof], EW[ew]
        self.hp = self.A["hp"]
        self.d = 20000.0 + off
        self.phase = "접근"
        self.att_left = self.A["att_t"]
        self.chaff = self.W["chaff"]
        self.vis = self.P["vis"] is None
        self.vis_t = rng.expovariate(1 / 4)
        self.dead = self.rtb = self.success = False
        self.evade_until = -1.0

    @property
    def alt(self):
        return self.P["att_alt"] if self.phase == "공격" else self.P["alt"]

    def visible(self):
        return self.vis or (self.phase == "공격" and "att_vis" not in self.P)

    def step(self, rng):
        pat = self.P.get("att_vis") if self.phase == "공격" else self.P["vis"]
        if pat and not (self.phase == "공격" and "att_vis" not in self.P):
            self.vis_t -= DT
            if self.vis_t <= 0:
                self.vis = not self.vis
                a, b = pat
                self.vis_t = rng.expovariate(1 / (a if self.vis else b))
        v = self.A["v"] * DT
        if self.phase == "접근":
            self.d -= v
            if self.d <= 6000:
                self.d, self.phase = 6000.0, "공격"
        elif self.phase == "공격":
            self.att_left -= DT
            if self.att_left <= 0:
                self.success, self.phase = True, "이탈"
        else:
            self.d += v

    def gone(self):
        return self.dead or (self.phase == "이탈" and self.d > 20000)


def run(kind, prof, ew, rng):
    planes = [Plane(kind, prof, ew, rng, off) for off in (0.0, 800.0)]
    tel = [dict(tgt=planes[i], msl=4, det=False, trk=False, acq_t=None, ready=None, nfire=0.0, nchk=0.0, hid=0.0) for i in range(2)]
    flights, t, shots, next_sweep = [], 0.0, 0, 0.0
    while t < 600 and not all(p.gone() for p in planes):
        for p in planes:
            if not p.gone():
                p.step(rng)
        sweep = t >= next_sweep
        if sweep:
            next_sweep = t + SWEEP
        for T in tel:
            p = T["tgt"]
            if p.gone():
                continue
            f = clutter(p.alt)
            vis = p.visible() and f > 0
            E = p.W["jam"] * min(1, (p.d / BURN) ** 2) * (1 - ECCM)
            if sweep and vis and not T["det"] and p.d < SEARCH_R:
                if rng.random() < 0.95 * p.P["det"] * (1 - 0.9 * (p.d / SEARCH_R) ** 2):
                    T["det"] = True
                    T["acq_t"] = t + ACQ / max(f, .1) * (1 + 2 * E)
                    T["ready"] = t + REACT
            if T["det"] and not T["trk"] and T["acq_t"] is not None and t >= T["acq_t"] and vis and p.d < 15000:
                T["trk"] = True
                if rng.random() < RWR[p.k][0] and p.chaff > 0:      # 추적 핑 → 채프 1
                    p.chaff -= 1
                    if rng.random() < p.W["cb"] * (1 - ECCM) * 0.5:
                        T["trk"], T["acq_t"] = False, t + ACQ / max(f, .1) * (1 + 2 * E)
            if T["trk"] and t >= T["nchk"]:
                T["nchk"] = t + 0.5
                if E > 0 and rng.random() < E * 0.3:
                    T["trk"], T["acq_t"] = False, t + ACQ / max(f, .1) * (1 + 2 * E)
            if not vis:
                T["hid"] += DT
                if T["hid"] > 2:
                    T.update(det=False, trk=False, acq_t=None)
            else:
                T["hid"] = 0.0
            if T["trk"] and vis and T["msl"] > 0 and t >= max(T["ready"], T["nfire"]) and RMIN <= p.d <= RMAX \
                    and not any(fl["T"] is T for fl in flights):
                n = min(2, T["msl"])
                T["msl"] -= n
                shots += n
                for i in range(n):
                    flights.append(dict(T=T, p=p, t=p.d / VM + i * 1.0, blind=0.0, E=E))
                T["nfire"] = t + 3.0
                # 발사 경보 → 채프 2, 3초 회피, 공격 중 50% 이탈
                if rng.random() < RWR[p.k][1] or rng.random() < 0.5:
                    p.evade_until = t + DELAY + 3.0
                    for _ in range(2):
                        if p.chaff > 0:
                            p.chaff -= 1
                            if rng.random() < p.W["cb"] * (1 - ECCM) * 0.5:
                                T["trk"], T["acq_t"] = False, t + ACQ / max(f, .1) * (1 + 2 * E)
                    if p.phase == "공격" and rng.random() < ABORT:
                        p.phase = "이탈"
        for fl in list(flights):
            T, p = fl["T"], fl["p"]
            fl["t"] -= DT
            if not (p.visible() and T["trk"]):
                fl["blind"] += DT
            if fl["t"] > 0:
                continue
            flights.remove(fl)
            if p.dead or fl["blind"] > 1.0:
                continue
            f = clutter(p.alt)
            pg = GUIDE * f * (1 - 0.5 * fl["E"]) * (EVADE if t < p.evade_until else 1.0)
            if rng.random() >= pg:
                continue
            if rng.random() < DIRECT:
                dmg = DMG_D
            elif rng.random() < (FUZE_LOW if p.alt < 50 else FUZE):
                dmg = rng.uniform(*DMG_P)
            else:
                continue
            p.hp -= dmg
            if p.hp <= 0:
                p.dead = True
            elif p.phase != "이탈":
                p.rtb, p.phase = True, "이탈"
        t += DT
    return planes, shots


if __name__ == "__main__":
    print(f"번스루 {BURN / 1000:.0f}km, 각 {N}회, 2기 편대, 표적은 부크 앞 6km\n")
    print("| 기체 | 비행 | 대응 수단 | 임무 성공(기당) | 격추(기당) | 피격 귀환 | 발사 수 | 발당 격추 |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    cases = [("A-10A", "중고도 3,000m", "없음"), ("A-10A", "중고도 3,000m", "채프"), ("A-10A", "중고도 3,000m", "채프+재머"),
             ("A-10A", "저고도 150m 지형 비행", "없음"), ("A-10A", "저고도 150m 지형 비행", "채프+재머"),
             ("A-10A", "저고도 150m + 팝업 공격", "없음"), ("A-10A", "저고도 150m + 팝업 공격", "채프+재머"),
             ("Mi-24V", "헬기 지형 비행 30m", "없음"), ("AH-64A", "헬기 지형 비행 30m", "채프+재머")]
    for k, pr, ew in cases:
        rng = random.Random(1989)
        succ = dead = rtb = shots = 0
        for _ in range(N):
            ps, s = run(k, pr, ew, rng)
            shots += s
            succ += sum(p.success and not p.dead for p in ps)
            dead += sum(p.dead for p in ps)
            rtb += sum(p.rtb and not p.dead for p in ps)
        n2 = 2 * N
        print(f"| {k} | {pr} | {ew} | {succ / n2 * 100:.0f}% | {dead / n2 * 100:.0f}% | {rtb / n2 * 100:.0f}% | {shots / N:.1f} | {dead / max(shots, 1) * 100:.0f}% |", flush=True)
