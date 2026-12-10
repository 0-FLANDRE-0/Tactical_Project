#!/usr/bin/env python3
"""측면·사선 피격 판정 (게임 설계 검토용, 게임 코드 아님) — 2026-12-10 초안.

규칙 초안:
- 방위 φ = 공격자가 보는 표적 차체 방향(0° 정면, +는 표적의 우측면이 보임). 포탑은 따로 φt(포탑을 돌린 만큼).
- 투영 실루엣: 차체 = 전면 W·|cosφ| + 측면 L·|sinφ| 를 가로로 붙인 면, 포탑 = tw·|cosφt| + tl·|sinφt|.
  착탄점 한 번(가로·세로 2D 정규 산포, 조준점 = 보이는 실루엣 가로 중앙 × max(포탑링, 보이는 부분 중앙))으로 면을 고른다.
- 차체 전면 면은 기존 높이 띠(하부·상부·경사판), 측면 면은 한 구역(차체 측면 / 포탑 측면).
- 입사각: 전면 면 θ = |φ|, 측면 면 θ = 90° − |φ|. 관통력 각도 배율(APFSDS, M829A1 2km 비율) 0° 1.0 / 30° 0.84 / 60° 0.59 / 80° 0.20,
  도탄 APFSDS 78/80/81°. 경사판처럼 고유 도탄이 있는 띠는 θ 도탄 대신 고유 도탄.
- 측면 길이 구간(기록용): 앞쪽 35% / 중앙 35% / 뒤쪽 30%.
"""
import math

from sim_frontal_bands import TARGETS, Phi  # noqa: F401

LENGTH = {"M1A1 HA": 7.92, "Leopard 2A4 C": 7.72, "T-72B (1989)": 6.95, "T-80U (1989)": 7.01}
TUR_LEN = {"M1A1 HA": .66, "Leopard 2A4 C": .62, "T-72B (1989)": .39, "T-80U (1989)": .40}
SIDE = {  # 차체 측면 KE, 포탑 측면 KE, ERA 형식, 차체 측면 피복, 포탑 측면 피복
    "M1A1 HA": (90, 200, None, 0, 0),
    "Leopard 2A4 C": (75, 200, None, 0, 0),
    "T-72B (1989)": (75, 185, "K5", 45, 40),
    "T-80U (1989)": (75, 200, "K5", 50, 45),
}
# 후면 KE (정본): 차체 후면, 포탑 후면
REAR = {"M1A1 HA": (40, 55), "Leopard 2A4 C": (35, 55), "T-72B (1989)": (40, 65), "T-80U (1989)": (40, 70)}
# 2026-12-10 사용자 확정: 차체 측면 길이 방향 장갑 경계(차체 길이 앞에서 비율) → (앞 KE, 뒤 KE)
HULL_SIDE_SPLIT = {"M1A1 HA": (.47, 90, 35), "Leopard 2A4 C": (.246, 80, 40)}
# 소련 측면 ERA 피복 앞쪽 위주 (앞 / 중앙 / 뒤, 평균 보존)
ERA_SEG = {"T-72B (1989)": (100, 50, 0), "T-80U (1989)": (100, 66, 0)}
_UNUSED = {
}
# 측면 길이 구간 (모델 측정, 2026-12-10): 앞쪽 / 중앙(포탑링 2.2m) / 뒤쪽 비율, 포탑 버슬 비율(포탑 길이 대비)
SEG = {"M1A1 HA": (.33, .28, .39, .29), "Leopard 2A4 C": (.30, .29, .41, .25),
       "T-72B (1989)": (.29, .32, .39, 0.0), "T-80U (1989)": (.29, .32, .39, 0.0)}
# 구간별 덮어쓰기 (KE, 피복) — 없으면 측면 기본값. 시험용 예시: T-72B(89)·T-80U(89) 측면 K5를 앞쪽 위주로 (평균 보존)
SEG_OVR = {}
ANG = ([0, 30, 60, 80, 90], [1.0, .84, .59, .20, .05])
RIC = ([0, 78, 80, 81, 90], [0, 0, .5, 1.0, 1.0])


def lin(x, xs, ys):
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]


def band(a, b, s):
    return max(0.0, Phi(b / s) - Phi(a / s))


def side_zones(tgt, sigma, phi, phit, sv=None):
    """반환: (이름, 확률, 유효 R(KE/각도배율), ERA, 피복, 도탄확률, 내부피해 면)."""
    t = TARGETS[tgt]
    gc, roof, W, rh, rtw = t["sil"]
    ht = gc + (roof - gc) * rh
    tw = W * rtw
    L = LENGTH[tgt]
    tl = L * TUR_LEN[tgt]
    sv = sv or sigma
    side_name = "우측" if phi >= 0 else "좌측"
    tside = "우측" if phit >= 0 else "좌측"
    a, at = abs(phi), abs(phit)
    if a > 90 or at > 90:
        return rear_zones(tgt, sigma, phi, phit, sv)
    hf, hs = W * math.cos(math.radians(a)), L * math.sin(math.radians(a))
    tf, ts = tw * math.cos(math.radians(at)), tl * math.sin(math.radians(at))
    cx = (hf + hs) / 2  # 차체 투영 가로 중앙 = 조준 가로
    aim_y = ht
    out = []
    # 차체 전면 면 [0, hf] : 기존 띠
    th_f = a
    for name, lo_r, hi_r, ke, era, cov, ric in t["hull"]:
        lo, hi = gc + (ht - gc) * lo_r, gc + (ht - gc) * hi_r
        p = band(0 - cx, hf - cx, sigma) * band(lo - aim_y, hi - aim_y, sv)
        rr = ric if ric > 0 else lin(th_f, *RIC)
        out.append((f"차체 전면:{name}", p, ke / lin(th_f, *ANG), era, cov, rr, "차체 전면"))
    # 차체 측면 면 [hf, hf+hs] — 앞쪽/중앙/뒤쪽 구간
    hke, tke, era, hcov, tcov = SIDE[tgt]
    th_s = 90 - a
    fr, ce, re, bus = SEG[tgt]
    bounds = [0, fr, fr + ce, 1.0]
    split = HULL_SIDE_SPLIT.get(tgt)
    pieces = []
    for k, seg in enumerate(("앞쪽", "중앙", "뒤쪽")):
        a0, a1 = bounds[k], bounds[k + 1]
        cuts = [a0, a1]
        if split and a0 < split[0] < a1:
            cuts = [a0, split[0], a1]
        for i in range(len(cuts) - 1):
            mid = (cuts[i] + cuts[i + 1]) / 2
            ke = (split[1] if mid < split[0] else split[2]) if split else hke
            cov = ERA_SEG[tgt][k] if tgt in ERA_SEG else hcov
            sub = seg if len(cuts) == 2 else seg + ("앞" if i == 0 else "뒤")
            pieces.append((sub, cuts[i], cuts[i + 1], ke, cov))
    for seg, c0, c1, ke, cov in pieces:
        p = band(hf + hs * c0 - cx, hf + hs * c1 - cx, sigma) * band(gc - aim_y, ht - aim_y, sv)
        out.append((f"차체 {side_name}:{seg}", p, ke / lin(th_s, *ANG), era, cov, lin(th_s, *RIC), f"차체 {side_name}"))
    # 포탑: 포탑링 중심(차체 앞에서 fr + ce/2)에 올리고, 버슬만큼 뒤로 늘어남
    ring = hf + hs * (fr + ce / 2)
    t_front_part = tl * (1 - bus)
    tz0 = ring - (t_front_part / 2) * math.sin(math.radians(at))
    t0 = tz0 - tf if at < 90 else tz0
    p = band(t0 - cx, t0 + tf - cx, sigma) * band(ht - aim_y, roof - aim_y, sv)
    out.append(("포탑 전면", p, t["tur"][0] / lin(at, *ANG), t["tur"][1], t["tur"][2], lin(at, *RIC), "포탑 전면"))
    xs = t0 + tf
    for seg, r in (("앞부분", 1 - bus), ("버슬", bus)):
        if r <= 0:
            continue
        w = ts * r
        ke, cov = SEG_OVR.get((tgt, "포탑", seg), (tke, tcov))
        p = band(xs - cx, xs + w - cx, sigma) * band(ht - aim_y, roof - aim_y, sv)
        out.append((f"포탑 {tside}:{seg}", p, ke / lin(90 - at, *ANG), era, cov, lin(90 - at, *RIC), f"포탑 {tside}"))
        xs += w
    return out


def rear_zones(tgt, sigma, phi, phit, sv=None):
    """방위 90° 초과: 측면(앞→뒤) + 후면. 포탑도 φt가 90° 넘으면 측면 + 후면(버슬 쪽)."""
    t = TARGETS[tgt]
    gc, roof, W, rh, rtw = t["sil"]
    ht = gc + (roof - gc) * rh
    tw = W * rtw
    L = LENGTH[tgt]
    tl = L * TUR_LEN[tgt]
    sv = sv or sigma
    side_name = "우측" if phi >= 0 else "좌측"
    tside = "우측" if phit >= 0 else "좌측"
    a, at = abs(phi), abs(phit)
    hs, hr = L * math.sin(math.radians(a)), W * abs(math.cos(math.radians(a)))
    cx = (hs + hr) / 2
    aim_y = ht
    hke, tke, era, hcov, tcov = SIDE[tgt]
    rke, rtke = REAR[tgt]
    th_s, th_r = abs(90 - a), 180 - a
    fr, ce, re, bus = SEG[tgt]
    split = HULL_SIDE_SPLIT.get(tgt)
    out = []
    x = 0.0
    bounds = [0, fr, fr + ce, 1.0]
    for k, seg in enumerate(("앞쪽", "중앙", "뒤쪽")):
        a0, a1 = bounds[k], bounds[k + 1]
        cuts = [a0, split[0], a1] if split and a0 < split[0] < a1 else [a0, a1]
        for i in range(len(cuts) - 1):
            mid = (cuts[i] + cuts[i + 1]) / 2
            ke = (split[1] if mid < split[0] else split[2]) if split else hke
            cov = ERA_SEG[tgt][k] if tgt in ERA_SEG else hcov
            sub = seg if len(cuts) == 2 else seg + ("앞" if i == 0 else "뒤")
            p = band(hs * cuts[i] - cx, hs * cuts[i + 1] - cx, sigma) * band(gc - aim_y, ht - aim_y, sv)
            out.append((f"차체 {side_name}:{sub}", p, ke / lin(th_s, *ANG), era, cov, lin(th_s, *RIC), f"차체 {side_name}"))
    p = band(hs - cx, hs + hr - cx, sigma) * band(gc - aim_y, ht - aim_y, sv)
    out.append(("차체 후면", p, rke / lin(th_r, *ANG), None, 0, lin(th_r, *RIC), "차체 후면"))
    # 포탑: 포탑링 중심에서, φt>90이면 측면(앞부분→버슬) + 후면
    ring = hs * (fr + ce / 2)
    if at > 90:
        ts, tr = tl * math.sin(math.radians(at)), tw * abs(math.cos(math.radians(at)))
        t0 = ring - ts * (1 - bus) / 2 - ts * bus / 2
        xs = t0
        for seg, r in (("앞부분", 1 - bus), ("버슬", bus)):
            if r <= 0:
                continue
            w = ts * r
            p = band(xs - cx, xs + w - cx, sigma) * band(ht - aim_y, roof - aim_y, sv)
            out.append((f"포탑 {tside}:{seg}", p, tke / lin(abs(90 - at), *ANG), era, tcov, lin(abs(90 - at), *RIC), f"포탑 {tside}"))
            xs += w
        p = band(xs - cx, xs + tr - cx, sigma) * band(ht - aim_y, roof - aim_y, sv)
        out.append(("포탑 후면", p, rtke / lin(180 - at, *ANG), None, 0, lin(180 - at, *RIC), "포탑 후면"))
    else:  # 포탑을 이미 공격자 쪽으로 돌림 (정면이 보임)
        tf = tw * math.cos(math.radians(at))
        p = band(ring - tf / 2 - cx, ring + tf / 2 - cx, sigma) * band(ht - aim_y, roof - aim_y, sv)
        out.append(("포탑 전면", p, t["tur"][0] / lin(at, *ANG), t["tur"][1], t["tur"][2], lin(at, *RIC), "포탑 전면"))
    return out


if __name__ == "__main__":
    for tgt in LENGTH:
        print(f"\n### {tgt} 후방 — σ 0.5, 포탑은 차체와 같은 방향")
        print("| 방위 | 명중 | 차체 측면 | 차체 후면 | 포탑 측면 | 포탑 후면 |")
        print("|---|---:|---:|---:|---:|---:|")
        for phi in (120, 135, 150, 180):
            Z = side_zones(tgt, .5, phi, phi)
            tot = sum(z[1] for z in Z)
            g = lambda f: sum(z[1] for z in Z if f(z[0])) / tot * 100
            print(f"| {phi}° | {tot*100:.0f}% | {g(lambda n: n.startswith('차체 우') or n.startswith('차체 좌')):.0f}% | {g(lambda n: n == '차체 후면'):.0f}% | {g(lambda n: n.startswith('포탑 우') or n.startswith('포탑 좌')):.0f}% | {g(lambda n: n == '포탑 후면'):.0f}% |")
    for tgt in LENGTH:
        print(f"\n### {tgt} — σ 0.5, 포탑은 차체와 같은 방향")
        print("| 방위 | 명중 | 차체 전면 | 차체 측면 (앞/중/뒤) | 포탑 전면 | 포탑 측면 |")
        print("|---|---:|---:|---:|---:|---:|")
        for phi in (0, 30, 45, 60, 90):
            Z = side_zones(tgt, .5, phi, phi)
            tot = sum(z[1] for z in Z)
            hf = sum(z[1] for z in Z if z[0].startswith("차체 전면"))
            hs = sum(z[1] for z in Z if z[0].startswith("차체 우") or z[0].startswith("차체 좌"))
            segs = {k: sum(z[1] for z in Z if z[0].endswith(":" + k)) for k in ("앞쪽", "중앙", "뒤쪽", "버슬")}
            tf = sum(z[1] for z in Z if z[0] == "포탑 전면")
            ts = tot - hf - hs - tf
            print(f"| {phi}° | {tot*100:.0f}% | {hf/tot*100:.0f}% | {hs/tot*100:.0f}% ({segs['앞쪽']/tot*100:.0f}/{segs['중앙']/tot*100:.0f}/{segs['뒤쪽']/tot*100:.0f}) | {tf/tot*100:.0f}% | {ts/tot*100:.0f}% (버슬 {segs['버슬']/tot*100:.0f}) |")
