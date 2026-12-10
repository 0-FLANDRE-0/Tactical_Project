#!/usr/bin/env python3
"""APFSDS vs HEAT — HP + 내부 피해를 합친 격파 확률 (게임 설계 검토용, 게임 코드 아님) — 2026-12-10.

명중탄만 센다(빗나감 제외). 표적이 정지한 채 같은 면으로 계속 맞는다고 보고 1~3발째까지의 누적 확률을 낸다.
- 격파(K): HP 0 이하, 탄약고 치명, 연료 화재 치명(FUEL_FATAL 등급을 즉시 판정 — 시간 경과 생략).
- 전투력 상실(F): K 또는 승무원 2명 이상 중상.
- 구역·관통 판정은 sim_ammo_ev(σ = 2km 사수별), 내부는 sim_internal_damage(구간형 포함).
- APFSDS 피해 곡선 변형:
  base  = 현재 (전차 하한 0.65)
  opt2  = 하한 0.75
  opt3  = 감쇄 시작점 늦추기: 곡선 정점 이후 구간을 r' = 정점 + (r − 정점) × 0.6 으로 눌러 읽기 (하한 0.65)
실행: python3 scripts/sim_round_kill.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_ammo_ev as A  # noqa: E402
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402

CLS = {"M829A1": "APFSDS-DU", "DM33A1": "APFSDS-W", "3BM42": "APFSDS-W", "M830": "HEAT", "DM12A1": "HEAT", "3BK29": "HEAT"}
PEAK = {"120": .142857, "125": .18, "105": .12}


def ke_mult(r, cal, mode):
    if mode == "opt3" and r > PEAK[cal]:
        r = PEAK[cal] + (r - PEAK[cal]) * .6
    floor = .75 if mode == "opt2" else .65
    return max(floor, S.interp(r, *S.CURVES[cal]))


def zone_table(rnd, tgt, aspect, sigma):
    """(확률, 관통 여부 판정 함수용 R, era 피복, 도탄, 면, 구간, CE 키) 목록."""
    out = []
    for z in A.zones_of(tgt, aspect, sigma):
        name, p, R, era, cov, ric, face = z[:7]
        if face is None:
            face = "포탑 전면" if name == "포탑" else "차체 전면"
        seg = name.split(":")[-1] if ":" in name and not face.endswith("전면") else None
        out.append((name, p, R, era, cov, ric, face, seg))
    tot = sum(z[1] for z in out)
    return [(z[0], z[1] / tot) + z[2:] for z in out]


def one_hit(rng, rnd, tgt, aspect, Z, st, mode):
    kind, P, base, cal = A.ROUNDS[rnd]
    u, acc = rng.random(), 0.0
    for z in Z:
        acc += z[1]
        if u < acc:
            break
    name, _, R, era, cov, ric, face, seg = z
    if kind == "KE":
        if ric and rng.random() < ric:
            return
        if era == "K5" and rng.random() * 100 < cov:
            R += 120
        if P <= R:
            return
        r = (P - R) / P
        st["hp"] -= base * ke_mult(r, cal, mode)
    else:
        ce, key = A.ce_of(tgt, name)
        if aspect not in (0, 180):
            th = 90 - abs(aspect) if ("측" in key) else abs(aspect)
            ce = ce / A.SH.lin(th, *A.SH.ANG)
        if key == "경사판" and rng.random() < A.GLACIS_HEAT.get(tgt, 0):
            return
        if rng.random() < A.K5.get(tgt, {}).get(key, 0):
            ce += 460
        if P <= ce:
            return
        r = (P - ce) / P
        st["hp"] -= base * A.heat_mult(r)
    fam = I.TGT_FAMILY[tgt]
    if seg and (seg[:2] in ("앞쪽", "중앙", "뒤쪽", "버슬") or seg in ("중앙앞", "중앙뒤")) and seg != "앞부분":
        side = "우측" if "우측" in face else "좌측"
        _, _, _, am, fuel = I.internal_roll_seg(rng, fam, seg, CLS[rnd], r, st["inj"], st["mods"], side)
        if fuel and rng.random() < I.FATAL_G[I.FUEL_FATAL[fam]]:
            st["dead"] = True
    else:
        ov = I.band_ammo(fam, name.split(":")[-1]) if face == "차체 전면" else None
        _, _, _, am = I.internal_roll(rng, fam, face, CLS[rnd], r, ov, st["inj"], None, st["mods"])
    if am == "치명" or st["hp"] <= 0:
        st["dead"] = True


def run(who, rnd, tgt, aspect, mode="base", N=20000, shots=3):
    rng = random.Random(1989)
    Z = zone_table(rnd, tgt, aspect, A.sigma_for(who, rnd))
    K = [0] * shots
    F = [0] * shots
    for _ in range(N):
        st = dict(hp=S.TARGETS[tgt]["hp"], inj={}, mods={}, dead=False)
        for i in range(shots):
            one_hit(rng, rnd, tgt, aspect, Z, st, mode)
            if st["dead"]:
                for j in range(i, shots):
                    K[j] += 1
                    F[j] += 1
                break
            if sum(I.inj_state(v) == "중상" for v in st["inj"].values()) >= 2:
                F[i] += 1
    return [k / N for k in K], [f / N for f in F]


if __name__ == "__main__":
    pairs = [("M1A1 HA 사수", "M829A1", "M830", ["T-72B (1989)", "T-80U (1989)"]),
             ("레오2A4C 사수", "DM33A1", "DM12A1", ["T-72B (1989)"]),
             ("T-72B 사수", "3BM42", "3BK29", ["M1A1 HA", "Leopard 2A4 C"])]
    print("명중탄 기준 격파 확률 1발/2발/3발 — 괄호는 1발 전투력 상실(격파 + 승무원 2명 중상)\n")
    print("| 사수 → 표적 · 면 | APFSDS 현재 | APFSDS 2안(하한 .75) | APFSDS 3안(감쇄 지연) | HEAT |")
    print("|---|---|---|---|---|")
    for who, ke, he, foes in pairs:
        for tgt in foes:
            for asp, lab in ((0, "정면"), (90, "측면"), (180, "후면")):
                cells = []
                for rnd, mode in ((ke, "base"), (ke, "opt2"), (ke, "opt3"), (he, "base")):
                    k, f = run(who, rnd, tgt, asp, mode)
                    cells.append(f"{k[0]*100:.0f}/{k[1]*100:.0f}/{k[2]*100:.0f} ({f[0]*100:.0f})")
                print(f"| {who.split()[0]} → {tgt} {lab} | " + " | ".join(cells) + " |")
