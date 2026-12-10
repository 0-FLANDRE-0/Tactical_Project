#!/usr/bin/env python3
"""탄종 선택용 기대 피해 표 (게임 설계 검토용, 게임 코드 아님) — 2026-12-10 초안.

명중했을 때 1발 기대 HP 피해(내부 피해 제외)를 탄종별로 비교한다. 2km, σ 0.5, 개활지.
- 전차 표적: 구역 분포는 sim_side_hits(정면·측면 90°·후면 180°). APFSDS = 기본 피해 × 곡선(전차 하한 0.65),
  HEAT = 관통 시 기본 피해(과관통 감쇄 없음 가정), 경사판 고유 도탄(HEAT +7%p 값), K5는 HEAT에 CE +460(비탠덤).
- IFV 표적(BMP-2, M2A2): 정면·측면 각각 단일 구역 근사. APFSDS 하한 0.70×1.4, 폭발형(HEAT·HE) 유효타 ×1.30.
  HE-FRAG(3OF26 CE 40)은 관통 못 하면 0(비관통 외부 피해는 아직 없음 — 과소평가).
가정: 각도 관통 배율 APFSDS·HEAT 공통 0/30/60° 1.0/0.84/0.59 근사.
실행: python3 scripts/sim_ammo_ev.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_bands as S  # noqa: E402
import sim_side_hits as SH  # noqa: E402

# 구역 이름 → CE (HEAT 판정용), K5 HEAT 보너스 피복
CE = {
    "M1A1 HA": {"하부": 780, "경사판": 350, "포탑": 1050, "포탑 전면": 1050, "측앞": 270, "측뒤": 115, "포탑측": 380, "차체 후면": 40, "포탑 후면": 55},
    "Leopard 2A4 C": {"하부": 235, "상부": 610, "경사판": 255, "포탑": 835, "포탑 전면": 835, "측앞": 240, "측뒤": 115, "포탑측": 400, "차체 후면": 35, "포탑 후면": 55},
    "T-72B (1989)": {"하부": 215, "상부": 620, "포탑": 690, "포탑 전면": 690, "측": 180, "포탑측": 250, "차체 후면": 40, "포탑 후면": 65},
    "T-80U (1989)": {"하부": 245, "상부": 690, "포탑": 730, "포탑 전면": 730, "측": 185, "포탑측": 270, "차체 후면": 40, "포탑 후면": 70},
}
GLACIS_HEAT = {"M1A1 HA": .81, "Leopard 2A4 C": .73}
K5 = {"T-72B (1989)": {"상부": .85, "포탑": .85, "포탑 전면": .85, "포탑측": .40},
      "T-80U (1989)": {"상부": .90, "포탑": .95, "포탑 전면": .95, "포탑측": .45}}
ROUNDS = {  # 이름: (종류, 관통, 기본 피해, 구경 곡선)
    "M829A1": ("KE", 555, 380, "120"), "M830": ("HEAT", 480, 435, None),
    "DM33A1": ("KE", 435, 366, "120"), "DM12A1": ("HEAT", 480, 435, None),
    "3BM42": ("KE", 400, 370, "125"), "3BK29": ("HEAT", 650, 435, None), "3OF26": ("HE", 40, 612, None),
}
IFV = {"BMP-2": {"정면": (45, 45, 0), "측면": (20, 20, 0)}, "M2A2": {"정면": (80, 85, 0), "측면": (60, 65, 0)}}


def ce_of(tgt, name):
    c = CE[tgt]
    if name.startswith("차체 전면:"):
        return c[name.split(":")[1]], name.split(":")[1]
    if name.startswith("차체 우측") or name.startswith("차체 좌측"):
        if "측" in c:
            return c["측"], "측"
        seg = name.split(":")[1]
        front = seg in ("앞쪽", "중앙앞") or (tgt == "Leopard 2A4 C" and seg == "앞쪽앞")
        return (c["측앞"] if front else c["측뒤"]), "측"
    if name.startswith("포탑 우측") or name.startswith("포탑 좌측"):
        return c["포탑측"], "포탑측"
    if name == "포탑":
        return c["포탑"], "포탑"
    return c[name], name


def heat_mult(r):
    """확정(2026-12-10): HEAT 전차 상대 관통 후 배율 0.50 → r 30% 이상 0.75, 과관통 감쇄 없음."""
    return .5 + .25 * min(1, r / .3)


# 2026-12-10 사용자: "HEAT가 APFSDS보다 탄속이 느리고 탄 분산이 약간 더 심한 느낌" — 초안 값
VEL = {"M829A1": 1575, "M830": 1140, "DM33A1": 1650, "DM12A1": 1140, "3BM42": 1700, "3BK29": 915, "3OF26": 850}
DISP = {"KE": 1.00, "HEAT": 1.10, "HE": 1.15}   # 탄 고유 분산 배율(σ)
# 사수 전차: (FCS 단계 기본 σ m/km, 이동 표적 배율, 같은 전차의 APFSDS)
SHOOTER = {"M1A1 HA 사수": (.22, 1.05, "M829A1"), "레오2A4C 사수": (.22, 1.05, "DM33A1"), "T-72B 사수": (.28, 1.30, "3BM42")}


def sigma_for(who, rnd, km=2.0, moving=False):
    """σ = km × FCS 기본 × 탄 분산 배율 × (이동 표적이면 1 + 리드 페널티 × 비행시간 비).
    비행시간 비 = 같은 전차 APFSDS 탄속 / 이 탄 탄속 (리드 오차·표적 기동은 비행시간에 비례)."""
    base, mv, ke = SHOOTER[who]
    s = km * base * DISP[ROUNDS[rnd][0]]
    if moving:
        s *= 1 + (mv - 1) * VEL[ke] / VEL[rnd]
    return s


def zones_of(tgt, aspect, sigma):
    if aspect == 0:
        Z = [(f"차체 전면:{z[0]}" if z[0] != "포탑" else "포탑", z[1], z[2], z[3], z[4], z[5]) for z in S.zones(tgt, sigma, 0, next(iter(S.SKILL)), 400)]
        return [(n, p, R, era, cov, ric, None) for n, p, R, era, cov, ric in Z]
    return SH.side_zones(tgt, sigma, aspect, aspect)


def p_hit(tgt, aspect, sigma):
    return sum(z[1] for z in zones_of(tgt, aspect, sigma))


def ev_mbt(rnd, tgt, aspect, want="dmg", sigma=.5):
    kind, P, base, cal = ROUNDS[rnd]
    Z = zones_of(tgt, aspect, sigma)
    tot = sum(z[1] for z in Z)
    ev = pen = 0.0
    for z in Z:
        name, p, Rke, era, cov, ric = z[:6]
        w = p / tot
        if kind == "KE":
            for frac, R in (((1 - cov / 100), Rke), (cov / 100, Rke + 120)) if era == "K5" else ((1.0, Rke),):
                if P > R:
                    r = (P - R) / P
                    pen += w * (1 - ric) * frac
                    ev += w * (1 - ric) * frac * base * max(.65, S.interp(r, *S.CURVES[cal]))
        else:
            ce, key = ce_of(tgt, name)
            ang = Rke / max(1e-6, (Rke if aspect == 0 else Rke))  # 각도는 KE 쪽 배율과 같다고 근사
            if aspect not in (0, 180):
                th = 90 - abs(aspect) if ("측" in key) else abs(aspect)
                ce = ce / SH.lin(th, *SH.ANG)
            elif aspect == 180:
                ce = ce
            dud = GLACIS_HEAT.get(tgt, 0) if key == "경사판" else 0
            k5 = K5.get(tgt, {}).get(key, 0)
            for frac, c in ((1 - k5, ce), (k5, ce + 460)):
                if P > c:
                    pen += w * (1 - dud) * frac
                    ev += w * (1 - dud) * frac * base * heat_mult((P - c) / P)
    return pen if want == "pen" else ev


def ev_ifv(rnd, tgt, aspect):
    kind, P, base, cal = ROUNDS[rnd]
    ke, ce, _ = IFV[tgt][aspect]
    if kind == "KE":
        if P <= ke:
            return 0
        r = (P - ke) / P
        return base * max(.70, S.interp(r, *S.CURVES[cal])) * 1.4
    if P <= ce:
        return 0
    return base * 1.30


def choose(vals):
    """사용자 방향(2026-12-10): 1순위 관통 확률, 피해는 부수. 관통 확률이 최고값의 90% 안이면 피해가 큰 쪽."""
    top = max(v[0] for v in vals.values())
    cands = {k: v for k, v in vals.items() if v[0] >= .9 * top and top > 0}
    return max(cands, key=lambda k: cands[k][1]) if cands else max(vals, key=lambda k: vals[k][1])


if __name__ == "__main__":
    if sys.argv[1:] == ["hit"]:
        pairs = [("M1A1 HA 사수", ["M829A1", "M830"]), ("레오2A4C 사수", ["DM33A1", "DM12A1"]), ("T-72B 사수", ["3BM42", "3BK29"])]
        for mv in (False, True):
            print(f"\n### 2km, 표적 {'이동' if mv else '정지'} — 명중 × 관통 = 점수 (피해)")
            print("| 사수 | 표적 · 방향 | 탄별 명중/관통/점수 | 고를 탄 |\n|---|---|---|---|")
            for who, rs in pairs:
                foes = ["T-72B (1989)", "T-80U (1989)"] if who != "T-72B 사수" else ["M1A1 HA", "Leopard 2A4 C"]
                for tgt in foes:
                    for asp, lab in ((0, "정면"), (90, "측면"), (180, "후면")):
                        vals, txt = {}, []
                        for r in rs:
                            sg = sigma_for(who, r, moving=mv)
                            ph, pp = p_hit(tgt, asp, sg), ev_mbt(r, tgt, asp, "pen", sg)
                            vals[r] = (ph * pp, ph * ev_mbt(r, tgt, asp, "dmg", sg))
                            txt.append(f"{r} {ph*100:.0f}/{pp*100:.0f}/**{ph*pp*100:.0f}** ({vals[r][1]:.0f})")
                        print(f"| {who} | {tgt} {lab} | " + " · ".join(txt) + f" | {choose(vals)} |")
        sys.exit()
    pairs = [("M1A1 HA 사수", ["M829A1", "M830"]), ("레오2A4C 사수", ["DM33A1", "DM12A1"]), ("T-72B 사수", ["3BM42", "3BK29", "3OF26"])]
    for who, rs in pairs:
        print(f"\n### {who} — 명중 1발 관통 확률 (피해)")
        print("| 표적 · 방향 | " + " | ".join(rs) + " | 고를 탄 |")
        print("|---|" + "---:|" * len(rs) + "---|")
        foes = ["T-72B (1989)", "T-80U (1989)"] if who != "T-72B 사수" else ["M1A1 HA", "Leopard 2A4 C"]
        for tgt in foes:
            for asp, lab in ((0, "정면"), (90, "측면"), (180, "후면")):
                vals = {r: ((ev_mbt(r, tgt, asp, "pen"), ev_mbt(r, tgt, asp)) if ROUNDS[r][0] != "HE" else (0, 0)) for r in rs}
                print(f"| {tgt} {lab} | " + " | ".join(f"{vals[r][0]*100:.0f}% ({vals[r][1]:.0f})" for r in rs) + f" | {choose(vals)} |")
        for tgt in IFV:
            for asp in ("정면", "측면"):
                vals = {r: (1.0 if ev_ifv(r, tgt, asp) > 0 else 0.0, ev_ifv(r, tgt, asp)) for r in rs}
                print(f"| {tgt} {asp} | " + " | ".join(f"{vals[r][0]*100:.0f}% ({vals[r][1]:.0f})" for r in rs) + f" | {choose(vals)} |")
