#!/usr/bin/env python3
"""관통 후 내부 피해 시험 도구 (게임 설계 검토용, 게임 코드 아님).

정본: archive/library/systems/combat/INTERNAL_DAMAGE_LAYOUT.md (방향·등급),
      archive/library/systems/combat/MODULE_CREW_AMMO_INCIDENTS.md (세 계통 독립 판정).
정면 교전 부분은 scripts/sim_frontal_bands.py 의 명중·띠·관통 판정을 그대로 가져다 쓴다.

여기 숫자는 전부 시험값이다(정본 미정): 등급→확률, 탄종 계수, r 보정, 경상/중상 비율, 모듈 심각도.
누적 O/X 보정, 잔탄 비율, 스트레스, 화재 지속 효과는 생략한다.
실행: python3 scripts/sim_internal_damage.py
"""
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_bands as S  # noqa: E402

# ── 시험값: 등급 → 확률 ─────────────────────────────────────────
# 2026-12-10 3차: 1차(.45/.30/.25/.15/.10/.04)의 0.85배. (2차 0.5배는 부상 점수 도입 전 '사건 수' 기준으로 과대평가해 낮춘 값)
CREW_G = {"높음": .38, "중간이상": .26, "중간": .21, "중간이하": .13, "낮음": .085, "매우낮음": .034, "낮음~매우낮음": .06, "없음": 0}
MOD_G = {"높음": .40, "중간": .20, "낮음": .08, "매우낮음": .03}
AMMO_G = {"없음": 0, "아주낮음": .03, "낮음": .08, "낮음~중간": .14, "중간": .20, "중간~높음": .28, "높음": .35, "확정": 1.0}
FATAL_G = {"낮음": .15, "중간": .35, "중간~높음": .50, "높음": .60, "매우높음": .90}
# 승무원 부상 점수 (2026-12-10 사용자 채택 구조, 수치는 시험값): 0~100, 겉으로는 단계
INJ_LIGHT, INJ_SERIOUS, INJ_CAP = 25, 60, 100
INJ_RANGE = (10, 75)   # 한 번 맞을 때 점수 = U(10,75) × 부상 세기 × r 보정


def inj_mult(frag):
    """부상 세기 = 0.7 + 0.4 × 파편 계수. 파편 계수는 '맞을 확률'에 주로 쓰고, 세기 차이는 완만하게."""
    return .7 + .4 * frag
EFF = {"정상": 1.0, "경상": .85, "중상": .65}  # 능력 배율(단계별)


# 모듈 손상 점수 (2026-12-10): 0~100, 단계 경계. 새로 맞으면 단계 분포 경미40/중간30/심각20/상실10에 맞춘 양을 더한다.
MOD_STAGES = [(85, "기능상실"), (60, "심각"), (35, "중간"), (15, "경미"), (0, "정상")]
MOD_ADD = [(.40, 15, 35), (.30, 35, 60), (.20, 60, 85), (.10, 85, 100)]


def mod_state(pt):
    for lo, name in MOD_STAGES:
        if pt >= lo:
            return name


def mod_add(rng, frag, rf):
    u = rng.random()
    for p, a, b in MOD_ADD:
        if u < p:
            return rng.uniform(a, b) * inj_mult(frag) / inj_mult(.8) * min(1.0, rf / 1.0)
        u -= p
    return 100


def inj_state(pts):
    return "중상" if pts >= INJ_SERIOUS else "경상" if pts >= INJ_LIGHT else "정상"
FIRE_SHARE = .50       # 치명 아닌 탄약 사건 중 화재(나머지는 소실)

# ── 시험값: 탄종 계수 (파편, 점화) ─────────────────────────────
CLASS = {
    "APFSDS-W": (.80, .50), "APFSDS-DU": (.80, .65), "APDS": (.70, .40),
    "HEAT": (.50, .80), "ATGM": (.60, .90), "HEP": (.90, .30),
    "AC-AP": (.20, .15), "AC-HEI": (.15, .30),
}
ROUND_CLASS = {"3BM42": "APFSDS-W", "3BM26": "APFSDS-W", "3BM32": "APFSDS-DU",
               "M829A1": "APFSDS-DU", "M829": "APFSDS-DU", "DM33A1": "APFSDS-W"}


def r_factor(r):
    """관통 여유 r → 내부 피해 보정 (MBT 기준 시험값): 동률 0.6 → r 15% 1.0 유지 → r 70% 이후 r 90% 0.8."""
    if r < .15:
        return .6 + .4 * r / .15
    if r <= .70:
        return 1.0
    return max(.8, 1.0 - .2 * (r - .70) / .20)


# ── 승무원 구성과 면별 가중 (정본 §4-A) ─────────────────────────
CREWS = {"서방": ["조종수", "전차장", "포수", "탄약수"], "소련": ["조종수", "전차장", "포수"],
         "T-55": ["조종수", "전차장", "포수", "탄약수"]}
TUR = ("전차장", "포수", "탄약수")


def crew_weights(sys_, face):
    crew = CREWS[sys_]
    w = {}
    for m in crew:
        if face == "차체 전면":
            g = "높음" if m == "조종수" else "중간이상"
        elif face == "포탑 전면":
            g = "낮음~매우낮음" if m == "조종수" else "높음"
        elif face == "차체 후면":
            g = "중간이하"
        elif face == "포탑 후면":
            g = "없음" if m == "조종수" else "높음"
        else:  # 측면
            right = "우" in face
            if m == "조종수":
                g = "없음"
            elif sys_ == "서방":
                hi = ("전차장", "포수") if right else ("탄약수",)
                g = "높음" if m in hi else "중간이상"
            elif sys_ == "소련":
                hi = "전차장" if right else "포수"
                g = "높음" if m == hi else "중간이상"
            else:  # T-55
                hi = ("탄약수",) if right else ("전차장", "포수")
                g = "높음" if m in hi else "중간이상"
        w[m] = CREW_G[g]
    return w


# ── 모듈 면별 가중 (정본 §4-B) ───────────────────────────────────
MODS = {
    "차체 전면": {"주행장치": "중간", "관측장비": "낮음"},
    "포탑 전면": {"주포/약실": "중간", "사격통제": "높음", "관측장비": "중간", "선회장치": "낮음"},  # 주포/약실 높음→중간 (2026-12-10)
    "차체 측면": {"주행장치": "높음", "엔진": "중간", "선회장치": "낮음"},
    "포탑 측면": {"선회장치": "중간", "사격통제": "중간", "관측장비": "중간", "주포/약실": "낮음"},
    "차체 후면": {"엔진": "높음", "주행장치": "중간"},
    "포탑 후면": {"선회장치": "중간", "사격통제": "낮음"},
}


def mod_face(face):
    if "측" in face:
        return "차체 측면" if face.startswith("차체") else "포탑 측면"
    return face


# ── 계열: 승무원 체계 + 면별 탄약고 (발생 등급, 치명 등급) (정본 §4) ──
# 정본에 없는 칸은 시험 가정(† 표시)으로 채운다.
FAMILY = {
    "에이브럼스": dict(crew="서방", ammo={
        "차체 전면": ("아주낮음", "낮음"), "포탑 전면": ("아주낮음", "낮음"),
        "차체 우측": ("낮음~중간", "낮음"), "차체 좌측": ("아주낮음", "낮음"),
        "포탑 우측": ("아주낮음", "낮음"), "포탑 좌측": ("아주낮음", "낮음"),
        "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("확정", "매우높음")}),
    "레오파르트 2": dict(crew="서방", ammo={
        "차체 전면": ("중간", "중간~높음"),  # 상부 정면 기준(하부는 띠 별도)
        "포탑 전면": ("낮음", "중간"),  # †
        "차체 우측": ("중간", "중간~높음"), "차체 좌측": ("중간", "중간~높음"),
        "포탑 우측": ("낮음", "중간"), "포탑 좌측": ("낮음", "중간"),  # †
        "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("높음", "중간~높음")}),  # 후부 치명 †
    "소련 자동장전": dict(crew="소련", ammo={
        "차체 전면": ("높음", "매우높음"),  # 하부 정면 기준(상부 띠는 † 낮음). 2026-12-10 2차: 치명 높음→매우높음
        "포탑 전면": ("낮음~중간", "높음"),
        "차체 우측": ("높음", "매우높음"), "차체 좌측": ("높음", "매우높음"),  # 측면 하단·상단 평균 근사
        "포탑 우측": ("낮음~중간", "높음"), "포탑 좌측": ("낮음~중간", "높음"),
        "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("낮음~중간", "높음")}),
    "치프틴·챌린저": dict(crew="서방", ammo={
        "차체 전면": ("중간", "낮음"), "포탑 전면": ("없음", "낮음"),
        "차체 우측": ("중간", "낮음"), "차체 좌측": ("중간", "낮음"),
        "포탑 우측": ("없음", "낮음"), "포탑 좌측": ("없음", "낮음"),
        "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("없음", "낮음")}),
    "T-55": dict(crew="T-55", ammo={
        "차체 전면": ("중간~높음", "높음"), "포탑 전면": ("중간~높음", "높음"),
        "차체 우측": ("중간", "높음"), "차체 좌측": ("중간", "높음"),
        "포탑 우측": ("중간~높음", "높음"), "포탑 좌측": ("중간~높음", "높음"),
        "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("중간~높음", "높음")}),
}
FACES = ["차체 전면", "포탑 전면", "차체 우측", "포탑 우측", "차체 좌측", "포탑 좌측", "차체 후면", "포탑 후면"]


# 스폴라이너 (2026-12-10 방향, 수치 시험값): 승무원 맞을 확률·부상 세기·모듈 확률을 낮춘다. 탄약 점화에는 영향 없음.
SPALL = {None: dict(crew=1.0, inj=1.0, mod=1.0),
         "완전": dict(crew=.60, inj=.85, mod=.80),   # 현대 아라미드 등 (예: 2A8)
         "부분": dict(crew=.80, inj=.95, mod=.90)}   # 부분 내장재


def internal_roll(rng, fam, face, cls, r, ammo_override=None, pts=None, liner=None, mpts=None):
    """한 번의 관통에 대한 세 계통 독립 판정.
    pts: 승무원별 부상 점수 dict(누적, 갱신됨). None이면 이번 피격만 본다.
    반환: (이번에 경상 이상이 된 수, 이번에 중상이 된 수, 모듈 피해 수, 탄약 결과)"""
    frag, ign = CLASS[cls]
    rf = r_factor(r)
    F = FAMILY[fam]
    L = SPALL[liner]
    if pts is None:
        pts = {}
    light = serious = 0
    for m, p in crew_weights(F["crew"], face).items():
        if rng.random() < p * frag * rf * L["crew"]:
            before = inj_state(pts.get(m, 0))
            pts[m] = min(INJ_CAP, pts.get(m, 0) + rng.uniform(*INJ_RANGE) * inj_mult(frag) * rf * L["inj"])
            after = inj_state(pts[m])
            if after != before:
                if after == "중상":
                    serious += 1
                else:
                    light += 1
    mods = 0
    for name, g in MODS[mod_face(face)].items():
        if rng.random() < MOD_G[g] * frag * rf * L["mod"]:
            mods += 1
            if mpts is not None:
                mpts[name] = min(100, mpts.get(name, 0) + mod_add(rng, frag, rf))
    occ, fat = ammo_override or F["ammo"][face]
    p = 1.0 if occ == "확정" else AMMO_G[occ] * ign * rf
    ammo = None
    if rng.random() < p:
        if rng.random() < FATAL_G[fat]:
            ammo = "치명"
        else:
            ammo = "화재" if rng.random() < FIRE_SHARE else "소실"
    return light, serious, mods, ammo


def part_a(rng, N=20000):
    print("## A. 관통 1발당 내부 피해 (APFSDS-W, r=20%)  — 승무원 1명 이상 / 중상 1명 이상 / 모듈 1개 이상 / 탄약 사건 / 치명")
    for fam in FAMILY:
        print(f"\n### {fam}")
        print("| 면 | 승무원 | 중상 | 모듈 | 탄약 사건 | 치명 |")
        print("|---|---:|---:|---:|---:|---:|")
        for face in FACES:
            c = s = m = a = f = 0
            for _ in range(N):
                lt, se, mo, am = internal_roll(rng, fam, face, "APFSDS-W", .20)
                c += (lt + se) > 0
                s += se > 0
                m += mo > 0
                a += am is not None
                f += am == "치명"
            print(f"| {face} | {c/N*100:.0f}% | {s/N*100:.0f}% | {m/N*100:.0f}% | {a/N*100:.0f}% | {f/N*100:.0f}% |")
    print("\n## A-2. 탄종별 비교 (r=20%) — 승무원 1명 이상 / 치명")
    print("| 탄종 | 소련 차체 전면(하부) 승무원 | 치명 | 레오2 차체 전면(상부) 승무원 | 치명 | 서방 포탑 우측 승무원 |")
    print("|---|---:|---:|---:|---:|---:|")
    for cls in ("APFSDS-W", "APFSDS-DU", "APDS", "HEAT", "ATGM", "HEP", "AC-AP"):
        out = []
        for fam, face in (("소련 자동장전", "차체 전면"), ("레오파르트 2", "차체 전면"), ("에이브럼스", "포탑 우측")):
            c = f = 0
            for _ in range(N):
                lt, se, mo, am = internal_roll(rng, fam, face, cls, .20)
                c += (lt + se) > 0
                f += am == "치명"
            out.append((c / N, f / N))
        print(f"| {cls} | {out[0][0]*100:.0f}% | {out[0][1]*100:.1f}% | {out[1][0]*100:.0f}% | {out[1][1]*100:.1f}% | {out[2][0]*100:.0f}% |")


def part_a3(rng, N=40000):
    print("\n## A-3. 부상 점수 — 승무원 1명이 맞았을 때 한 번에 경상/중상이 될 확률 (r=20%), 경상 두 번 맞으면 중상 비율")
    print("| 탄종 | 한 번에 경상 이상 | 한 번에 중상 | 두 번 맞은 뒤 중상 |")
    print("|---|---:|---:|---:|")
    for cls in ("APFSDS-W", "APDS", "HEAT", "ATGM", "HEP", "AC-AP", "AC-HEI"):
        frag = CLASS[cls][0]
        one_l = one_s = two_s = 0
        for _ in range(N):
            a = rng.uniform(*INJ_RANGE) * inj_mult(frag) * r_factor(.2)
            b = rng.uniform(*INJ_RANGE) * inj_mult(frag) * r_factor(.2)
            one_l += a >= INJ_LIGHT
            one_s += a >= INJ_SERIOUS
            two_s += min(INJ_CAP, a + b) >= INJ_SERIOUS
        print(f"| {cls} | {one_l/N*100:.0f}% | {one_s/N*100:.0f}% | {two_s/N*100:.0f}% |")


# ── B. 정면 교전에 붙이기 ───────────────────────────────────────
TGT_FAMILY = {"M1A1 HA": "에이브럼스", "M1": "에이브럼스", "Leopard 2A4 C": "레오파르트 2",
              "T-80U (1989)": "소련 자동장전", "T-72B (1989)": "소련 자동장전", "T-64B (1984)": "소련 자동장전",
              "Chieftain Mk.10": "치프틴·챌린저"}


def band_ammo(fam, band):
    """정면 띠별 탄약 등급 (차체 전면 표의 띠 세분, † 시험 가정)."""
    if fam == "레오파르트 2":
        return {"하부": ("아주낮음", "낮음"), "상부": ("중간", "중간~높음"), "경사판": ("낮음", "중간~높음")}.get(band)
    if fam == "소련 자동장전":
        return {"하부": ("높음", "매우높음"), "상부": ("낮음", "높음")}.get(band)
    return None  # 계열 차체 전면 값 사용


def duel(rnd, tgt, skill, trials, rng, cap=60, liner=None):
    P, base, cal = S.ROUNDS[rnd]
    cls = ROUND_CLASS[rnd]
    fam = TGT_FAMILY[tgt]
    Z = S.zones(tgt, .5, 0, skill, P)
    hp0 = S.TARGETS[tgt]["hp"]
    res = dict(kill=0, fatal=0, shots=0, pens=0, crew_l=0, crew_s=0, mods=0, fires=0, losses=0, shots_hp=0, kill_hp=0)
    for _ in range(trials):
        hp = hp0
        pts = {}
        mpts = {}
        cov = {z[0]: z[4] for z in Z}
        dead_by = None
        hp_dead_at = None
        for n in range(1, cap + 1):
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
            name, _, R, era, _, ric = hit
            if ric and rng.random() < ric:
                continue
            if era and rng.random() * 100 < cov[name]:
                if era == "SB":
                    R += S.ADDON_TUR["SB"]
                else:
                    loss, add = S.ERA[era]
                    R += add
                    cov[name] = max(0, cov[name] - loss)
            if P < R:
                d = (R - P) / P
                if d < S.NONPEN["D"] and rng.random() < S.NONPEN["p"]:
                    hp -= base * S.NONPEN["A"] * S.inv_sq(d, S.NONPEN["D"], S.NONPEN["k"])
            else:
                r = (P - R) / P
                hp -= base * S.interp(r, *S.CURVES[cal])
                face = "포탑 전면" if name == "포탑" else "차체 전면"
                ov = band_ammo(fam, name) if face == "차체 전면" else None
                if dead_by is None:
                    res["pens"] += 1
                    lt, se, mo, am = internal_roll(rng, fam, face, cls, r, ov, pts, liner, mpts)
                    res["crew_l"] += lt
                    res["crew_s"] += se
                    res["mods"] += mo
                    res["fires"] += am == "화재"
                    res["losses"] += am == "소실"
                    if am == "치명":
                        dead_by = ("치명", n)
            if hp <= 0 and hp_dead_at is None:
                hp_dead_at = n
                if dead_by is None:
                    dead_by = ("HP", n)
            if dead_by and hp_dead_at:
                break
        for mn, v in mpts.items():
            res["m_" + mod_state(v)] = res.get("m_" + mod_state(v), 0) + 1
        res["gun_out"] = res.get("gun_out", 0) + (mod_state(mpts.get("주포/약실", 0)) == "기능상실")
        for m in CREWS[FAMILY[fam]["crew"]]:
            res["st_" + inj_state(pts.get(m, 0))] = res.get("st_" + inj_state(pts.get(m, 0)), 0) + 1
        if hp_dead_at:
            res["kill_hp"] += 1
            res["shots_hp"] += hp_dead_at
        if dead_by:
            res["kill"] += 1
            res["shots"] += dead_by[1]
            res["fatal"] += dead_by[0] == "치명"
    return res


def part_b(rng, T=4000):
    print("\n## B. 정면 2km 교전 (개활지, 포수 전문) — 내부 피해 포함")
    print("| 사수 → 표적 | HP만 격파 발수 | 내부 포함 격파 발수 | 치명 사고로 끝난 비율 | 격파 전 관통 수 | 격파 시점 승무원 정상/경상/중상(명) | 관통당 모듈 | 화재·소실(관통당) |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for rnd, tgt in S.MATCHUPS:
        x = duel(rnd, tgt, "전문", T, rng)
        k = x["kill"] or 1
        p = x["pens"] or 1
        hp_ms = x["shots_hp"] / x["kill_hp"] if x["kill_hp"] else float("nan")
        print(f"| {rnd} → {tgt} | {hp_ms:.1f} | {x['shots']/k:.1f} | {x['fatal']/k*100:.0f}% | {x['pens']/k:.1f} | "
              f"{x.get('st_정상',0)/T:.1f}/{x.get('st_경상',0)/T:.1f}/{x.get('st_중상',0)/T:.1f} | {x['mods']/p:.2f} | {x['fires']/p:.2f}/{x['losses']/p:.2f} |")


def part_c(rng, T=4000):
    print("\n격파 시점 모듈 상태(대당 평균 개수: 경미/중간/심각/기능상실), 주포/약실 기능상실 비율:")
    rng2 = random.Random(7)
    for rnd, tgt in S.MATCHUPS:
        x = duel(rnd, tgt, "전문", T, rng2)
        print(f"  {rnd} → {tgt}: " + "/".join(f"{x.get('m_'+k,0)/T:.2f}" for k in ("경미", "중간", "심각", "기능상실")) + f"  주포/약실 상실 {x.get('gun_out',0)/T*100:.1f}%")
    print("\n## C. 스폴라이너 비교 — 3BM32 → Leopard 2A4 C 정면(전문), 라이너만 바꿈")
    print("| 라이너 | 격파 시점 부상자(경상+중상) | 중상 | 관통당 모듈 | 치명 종료 |")
    print("|---|---:|---:|---:|---:|")
    for ln in (None, "부분", "완전"):
        x = duel("3BM32", "Leopard 2A4 C", "전문", T, rng, liner=ln)
        k = x["kill"] or 1
        print(f"| {ln or '없음'} | {(x.get('st_경상',0)+x.get('st_중상',0))/T:.1f} | {x.get('st_중상',0)/T:.1f} | {x['mods']/(x['pens'] or 1):.2f} | {x['fatal']/k*100:.0f}% |")
    print("\n관통 1발당(레오2 포탑 전면, r 20%) 1명 이상 부상 / 중상:")
    for cls in ("APFSDS-W", "HEAT", "HEP"):
        row = []
        for ln in (None, "부분", "완전"):
            N = 20000
            c = sv = 0
            for _ in range(N):
                lt, se, mo, am = internal_roll(rng, "레오파르트 2", "포탑 전면", cls, .2, liner=ln)
                c += (lt + se) > 0
                sv += se > 0
            row.append(f"{c/N*100:.0f}%/{sv/N*100:.0f}%")
        print(f"  {cls}: 없음 {row[0]}  부분 {row[1]}  완전 {row[2]}")


if __name__ == "__main__":
    rng = random.Random(1989)
    part_a(rng)
    part_a3(rng)
    part_b(rng)
    part_c(rng)


# ── 측면 구간별 내부 피해 (2026-12-10 초안) + 관통 경로형 계통 ─────────────
# 사용자 방향: 과관통은 HP 피해를 줄이되, 관통 경로에 있는 큰 계통(엔진·주행장치·자동장전기·연료·탄약)은
# 과관통 영향을 거의 받지 않고 손상된다. 승무원·관측장비·사격통제·선회장치(파편형)만 기존 r 보정.
PATH_MODS = {"엔진", "주행장치", "자동장전기"}
FUEL_FIRE_SPREAD = {"에이브럼스": .03, "레오파르트 2": .10, "소련 자동장전": .25}
FUEL_FATAL = {"에이브럼스": "중간", "레오파르트 2": "중간~높음", "소련 자동장전": "매우높음"}
SEG_INT = {
    "에이브럼스": {
        "앞쪽": dict(crew={"조종수": "높음"}, mods={"주행장치": "중간"}, ammo=("낮음", "중간"), fuel="중간"),
        "중앙": dict(crew={"전차장": "중간", "포수": "중간", "탄약수": "중간"}, mods={"선회장치": "중간", "주행장치": "낮음"}, ammo=("낮음", "중간"), fuel="낮음"),
        "뒤쪽": dict(crew={}, mods={"엔진": "높음", "주행장치": "중간"}, ammo=("없음", "낮음"), fuel="중간"),
        "버슬": dict(crew={"탄약수": "낮음"}, mods={}, ammo=("높음", "중간"), fuel="없음"),
    },
    "레오파르트 2": {
        "앞쪽": dict(crew={"조종수": "높음"}, mods={"주행장치": "중간"}, ammo=("중간", "중간~높음"), fuel="낮음~중간"),
        "중앙": dict(crew={"전차장": "중간", "포수": "중간", "탄약수": "중간"}, mods={"선회장치": "중간", "주행장치": "낮음"}, ammo=("낮음", "중간"), fuel="낮음"),
        "뒤쪽": dict(crew={}, mods={"엔진": "높음", "주행장치": "중간"}, ammo=("없음", "낮음"), fuel="중간"),
        "버슬": dict(crew={"탄약수": "낮음"}, mods={}, ammo=("중간", "중간~높음"), fuel="없음"),
    },
    "소련 자동장전": {
        "앞쪽": dict(crew={"조종수": "높음"}, mods={"주행장치": "중간"}, ammo=("중간", "높음"), fuel="중간~높음"),
        "중앙": dict(crew={"전차장": "중간이상", "포수": "중간이상"}, mods={"자동장전기": "높음", "선회장치": "중간"}, ammo=("높음", "매우높음"), fuel="중간"),
        "뒤쪽": dict(crew={}, mods={"엔진": "높음", "주행장치": "중간"}, ammo=("없음", "낮음"), fuel="중간~높음"),
    },
}


def rf_path(r):
    """경로형: 한계 근처에서만 약하고 과관통 감쇄 없음."""
    return .6 + .4 * r / .15 if r < .15 else 1.0


# 한쪽 면만 다른 탄약 (2026-12-10 사용자): 에이브럼스 우측 중앙 뒤쪽 절반(격벽 — 치명 낮음), 레오2 좌측 앞쪽(2026-12-10 수정: 전차 기준 좌측 — 조종수 왼쪽 차체 탄 랙)
SIDE_AMMO = {("에이브럼스", "우측", "중앙뒤"): ("중간", "낮음"), ("에이브럼스", "좌측", "중앙뒤"): ("없음", "낮음"),
             ("에이브럼스", "우측", "중앙앞"): ("없음", "낮음"), ("에이브럼스", "좌측", "중앙앞"): ("없음", "낮음"),
             ("레오파르트 2", "좌측", "앞쪽"): ("중간~높음", "중간~높음"), ("레오파르트 2", "우측", "앞쪽"): ("낮음", "중간"),
             ("소련 자동장전", "좌측", "앞쪽"): ("낮음", "높음")}
# 연료·탄약 결합 사건 (2026-12-10 사용자): 소련 우측 차체 앞쪽 = 연료탱크 겸용 탄 랙 → 한 번의 판정
# (등급, 치명 등급): 발생 = 등급 × 점화 × 경로 r 보정(KE는 연료 점화 0.5 대신 탄약 점화 그대로), 치명 아니면 연료 화재로 이어짐
COMBINED = {("소련 자동장전", "우측", "앞쪽"): ("높음", "높음")}


def internal_roll_seg(rng, fam, seg, cls, r, pts=None, mpts=None, side=None):
    """측면 구간 관통 1회. seg는 '앞쪽'·'중앙'·'중앙앞'·'중앙뒤'·'뒤쪽'·'버슬'. 반환: (경상, 중상, 모듈 수, 탄약 결과, 연료 화재 여부)"""
    frag, ign = CLASS[cls]
    rf, rp = r_factor(r), rf_path(r)
    base = seg[:2] if seg.startswith(("앞쪽", "중앙", "뒤쪽")) else seg
    base = {"앞쪽": "앞쪽", "중앙": "중앙", "뒤쪽": "뒤쪽"}.get(base, seg)
    T = dict(SEG_INT[fam][base])
    if (fam, side, seg) in SIDE_AMMO:
        T["ammo"] = SIDE_AMMO[(fam, side, seg)]
    comb = COMBINED.get((fam, side, seg))
    pts = {} if pts is None else pts
    light = serious = 0
    for m, g in T["crew"].items():
        if rng.random() < CREW_G[g] * frag * rf:
            before = inj_state(pts.get(m, 0))
            pts[m] = min(INJ_CAP, pts.get(m, 0) + rng.uniform(*INJ_RANGE) * inj_mult(frag) * rf)
            after = inj_state(pts[m])
            if after != before:
                serious += after == "중상"
                light += after == "경상"
    mods = 0
    for name, g in T["mods"].items():
        k = rp if name in PATH_MODS else rf
        if rng.random() < MOD_G[g] * frag * k:
            mods += 1
            if mpts is not None:
                mpts[name] = min(100, mpts.get(name, 0) + mod_add(rng, frag, k))
    if comb:
        ammo, fuel = None, False
        if rng.random() < AMMO_G[comb[0]] * ign * rp:
            if rng.random() < FATAL_G[comb[1]]:
                ammo = "치명"
            else:
                fuel = True
        return light, serious, mods, ammo, fuel
    occ, fat = T["ammo"]
    ammo = None
    if rng.random() < AMMO_G[occ] * ign * rp:
        ammo = "치명" if rng.random() < FATAL_G[fat] else ("화재" if rng.random() < FIRE_SHARE else "소실")
    kef = .5 if cls.startswith("APFSDS") or cls == "APDS" else 1.0  # 디젤·JP-8은 KE에 잘 안 붙음
    fuel = T["fuel"] != "없음" and rng.random() < AMMO_G[T["fuel"]] * ign * kef * rp
    return light, serious, mods, ammo, fuel
