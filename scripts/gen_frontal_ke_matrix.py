#!/usr/bin/env python3
"""1989 복합장갑 MBT 정면 KE 관통 매트릭스 생성기 (파생 색인).

사용법 (레포 루트에서):
    python3 scripts/gen_frontal_ke_matrix.py            # 검증 + md 생성
    python3 scripts/gen_frontal_ke_matrix.py --check    # 검증만

이 스크립트의 수치는 정본 md에서 옮겨 적은 사본이다. 실행할 때마다 각 값이
해당 정본 파일에 그대로 존재하는지 대조하고, 어긋나면 경고를 낸다.
정본을 고친 뒤 경고가 뜨면 아래 표를 정본에 맞게 고치고 다시 돌린다.
매트릭스는 판정 결과가 아니라 '2km·0°·경사 보정 없음' 단순 비교다.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T89 = "archive/library/vehicles/tanks/1989/"
AMMO = "archive/library/ammunition/cannon/"
OUT = "archive/library/indexes/FRONTAL_KE_MATRIX_1989.md"

# (이름, 진영, 정본 파일, 차체전면 KE, CE, 포탑전면 KE, CE)
TANKS = [
    ("M1", "NATO", "US.md", 360, 740, 380, 760),
    ("IPM1", "NATO", "US.md", 360, 740, 430, 820),
    ("M1A1", "NATO", "US.md", 360, 740, 430, 820),
    ("M1A1 HA", "NATO", "US.md", 380, 780, 630, 1050),
    ("Leopard 2A3", "NATO", "WEST_GERMANY.md", 275, 580, 380, 770),
    ("Leopard 2A4 B-Type*", "NATO", "WEST_GERMANY.md", 275, 580, 380, 770),
    ("Leopard 2A4 C-Type", "NATO", "WEST_GERMANY.md", 310, 610, 445, 835),
    ("Leopard 2 KVT", "NATO", "WEST_GERMANY.md", 310, 610, 445, 835),
    ("Challenger 1 Mk.2/3*", "NATO", "UK.md", 275, 550, 450, 770),
    ("T-64A (1969)", "WP", "SOVIET.md", 300, 420, 310, 400),
    ("T-64A (1975)", "WP", "SOVIET.md", 320, 460, 410, 500),
    ("T-64B (1976)", "WP", "SOVIET.md", 320, 460, 410, 500),
    ("T-64B (1984)", "WP", "SOVIET.md", 400, 520, 420, 540),
    ("T-64BV (1985)", "WP", "SOVIET.md", 400, 520, 420, 540),
    ("T-72A (1979)", "WP", "SOVIET.md", 350, 480, 405, 535),
    ("T-72A (1983)", "WP", "SOVIET.md", 385, 520, 420, 555),
    ("T-72B (1985)", "WP", "SOVIET.md", 450, 600, 500, 690),
    ("T-72B (1989)", "WP", "SOVIET.md", 465, 620, 500, 690),
    ("T-80B (1978)", "WP", "SOVIET.md", 370, 480, 425, 575),
    ("T-80B (1984)", "WP", "SOVIET.md", 420, 540, 425, 575),
    ("T-80BV (1985)", "WP", "SOVIET.md", 420, 540, 425, 575),
    ("T-80U (1985)", "WP", "SOVIET.md", 485, 660, 515, 710),
    ("T-80U (1989)", "WP", "SOVIET.md", 500, 690, 530, 730),
    ("T-72 Ural (1973)", "WP", "NVA.md", 295, 415, 365, 365),
    ("T-72M (1981)", "WP", "NVA.md", 310, 435, 380, 380),
    ("T-72M (1986)", "WP", "NVA.md", 350, 480, 380, 380),
    ("T-72M1 (1987)", "WP", "NVA.md", 380, 505, 410, 540),
]

# 추가장갑(피복 지점 적중 시 KE 가산): 이름 -> (형식, 차체 +KE, 포탑 +KE, 차체 피복률, 포탑 피복률)
ADDON = {
    "T-64BV (1985)": ("Kontakt-1", 5, 5, 90, 95),
    "T-80BV (1985)": ("Kontakt-1", 5, 5, 95, 100),
    "T-72B (1985)": ("Kontakt-1", 5, 5, 90, 90),
    "T-72B (1989)": ("Kontakt-5", 120, 120, 85, 85),
    "T-80U (1985)": ("Kontakt-5", 120, 120, 85, 90),
    "T-80U (1989)": ("Kontakt-5", 120, 120, 90, 95),
    "Leopard 2 KVT": ("D-Tech", 130, 160, 75, 80),
}

# (탄, 포/진영 라벨, 정본 파일, 2km 0° KE, 비고)
NATO_ROUNDS = [
    ("M774", "US 105", "US_105.md", 350, ""),
    ("M833", "US 105", "US_105.md", 375, ""),
    ("M900", "US 105", "US_105.md", 490, "희귀"),
    ("DM33(105)", "WG 105", "WEST_GERMANY_105.md", 365, ""),
    ("M829", "US 120", "US_120.md", 430, ""),
    ("M829A1", "US 120", "US_120.md", 555, ""),
    ("DM23", "WG 120", "WEST_GERMANY_120_1989.md", 380, ""),
    ("DM33", "WG 120", "WEST_GERMANY_120_1989.md", 425, ""),
    ("DM33A1", "WG 120", "WEST_GERMANY_120_1989.md", 435, "주력"),
    ("DM43", "WG 120", "WEST_GERMANY_120_1989.md", 505, "희귀"),
    ("L23A1", "UK 120", "UK_120.md", 360, ""),
]
WP_ROUNDS = [
    ("3BM15", "125", "SOVIET_125.md", 400, ""),
    ("3BM22", "125", "SOVIET_125.md", 380, ""),
    ("3BM26", "125", "SOVIET_125.md", 375, ""),
    ("3BM29", "125", "SOVIET_125.md", 380, ""),
    ("3BM32", "125", "SOVIET_125.md", 430, ""),
    ("3BM42", "125", "SOVIET_125.md", 400, ""),
]

EDGE = 10  # |Δ| 이하를 '경계'로 표시


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def verify():
    problems = []
    cache = {}
    for name, _, fn, hk, hc, tk, tc in TANKS:
        txt = cache.setdefault(fn, read(T89 + fn))
        for k, c, part in ((hk, hc, "차체"), (tk, tc, "포탑")):
            if f"{k}({c})" not in txt:
                problems.append(f"{fn}: {name} {part} 전면 {k}({c}) 문자열 없음")
    for rnd, _, fn, ke, _ in NATO_ROUNDS + WP_ROUNDS:
        txt = cache.setdefault(fn, read(AMMO + fn))
        base = rnd.split("(")[0]
        rows = [l for l in txt.splitlines() if l.startswith("|") and base in l]
        if not any(re.search(rf"(?<!\d){ke}(?!\d)", l) for l in rows):
            problems.append(f"{fn}: {rnd} 2km 0° KE {ke} 확인 불가")
    return problems


def cell(pen, hk, tk):
    def f(d):
        return "**=0**" if d == 0 else (f"+{d}" if d > 0 else f"−{-d}")
    return f"{f(pen - hk)} / {f(pen - tk)}"


def table(rounds, targets):
    head = "| 표적 (차체/포탑 KE) | " + " | ".join(
        f"{r[0]}<br>{r[3]}{'·' + r[4] if r[4] else ''}" for r in rounds) + " |"
    sep = "|---|" + "---:|" * len(rounds)
    lines = [head, sep]
    for name, _, _, hk, _, tk, _ in targets:
        lines.append(f"| {name} ({hk}/{tk}) | " + " | ".join(
            cell(r[3], hk, tk) for r in rounds) + " |")
    return "\n".join(lines)


def era_table(rounds, targets):
    rows = [t for t in targets if t[0] in ADDON]
    head = "| 표적 · 추가장갑 (피복 시 차체/포탑 KE, 피복률) | " + " | ".join(r[0] for r in rounds) + " |"
    lines = [head, "|---|" + "---:|" * len(rounds)]
    for name, _, _, hk, _, tk, _ in rows:
        kind, dh, dt, ch, ct = ADDON[name]
        h2, t2 = hk + dh, tk + dt
        lines.append(f"| {name} · {kind} ({h2}/{t2}, {ch}%/{ct}%) | " + " | ".join(
            cell(r[3], h2, t2) for r in rounds) + " |")
    return "\n".join(lines)


def flags(rounds, targets):
    out = []
    for r in rounds:
        for name, _, _, hk, _, tk, _ in targets:
            for part, a in (("차체", hk), ("포탑", tk)):
                d = r[3] - a
                if abs(d) <= EDGE:
                    tag = "동률" if d == 0 else ("경계 관통" if d > 0 else "경계 불관통")
                    out.append(f"- {r[0]} ({r[3]}) → {name} {part} {a}: Δ{d:+d} **{tag}**")
    return out


def summary(rounds, targets, label):
    out = []
    for name, _, _, hk, _, tk, _ in targets:
        ph = [r[0] for r in rounds if r[3] >= hk]
        pt = [r[0] for r in rounds if r[3] >= tk]
        out.append(f"| {name} | {len(ph)}/{len(rounds)} | {len(pt)}/{len(rounds)} | "
                   f"{', '.join(pt) if pt else '—'} |")
    return (f"| 표적 | 차체 관통 가능 {label} 탄 | 포탑 관통 가능 | 포탑을 뚫는 탄 |\n"
            "|---|---:|---:|---|\n" + "\n".join(out))


def build():
    nato = [t for t in TANKS if t[1] == "NATO"]
    wp = [t for t in TANKS if t[1] == "WP"]
    md = f"""# 1989 복합장갑 MBT 정면 KE 관통 매트릭스 — 파생 색인

> **파생 표, 정본 아님.** `scripts/gen_frontal_ke_matrix.py`가 생성한다. 장갑은 [1989 전차 국가별 정본](../vehicles/tanks/1989/README.md), 탄은 [포 탄약 정본](../ammunition/cannon/)이 소유한다. 수치가 다르면 정본이 우선이며, 스크립트를 다시 돌리면 어긋난 항목이 경고로 나온다.
>
> **비교 조건:** 2,000m · 0° KE · 기본장갑(ERA·증가장갑 제외는 1·2절, 포함은 3절) · 경사/LOS 보정 없음 · 거리 보간 없음. 실제 판정(피격 구역 확률, 입사각, 도탄, ERA 피복 추첨)을 대신하지 않는다.
>
> **읽는 법:** 각 칸은 `차체 Δ / 포탑 Δ`, Δ = 탄 관통력 − 장갑. `+`는 관통, `−`는 불관통, **=0**은 동률. `*`는 기존 32종 집계 외 추가 편성. 경계 기준 |Δ| ≤ {EDGE}.

## 1. NATO 탄 → 바르샤바조약 표적 (기본장갑)

{table(NATO_ROUNDS, wp)}

## 2. 소련 125mm 탄 → NATO 표적 (기본장갑)

{table(WP_ROUNDS, nato)}

## 3. 추가장갑 피복 지점 적중 시

피복률 확률로 이 값이 적용되고, 빈 지점이면 1·2절 기본장갑 값이 적용된다.

### 3-A. NATO 탄 → ERA 장착 소련 전차

{era_table(NATO_ROUNDS, wp)}

### 3-B. 소련 125mm 탄 → Leopard 2 KVT (D-Tech)

{era_table(WP_ROUNDS, nato)}

## 4. 요약 — 표적별로 뚫리는 탄 수 (기본장갑)

### 4-A. 바르샤바조약 표적 (NATO 탄 {len(NATO_ROUNDS)}종 기준)

{summary(NATO_ROUNDS, wp, 'NATO')}

### 4-B. NATO 표적 (소련 125mm 탄 {len(WP_ROUNDS)}종 기준)

{summary(WP_ROUNDS, nato, '소련')}

## 5. 동률·경계 자동 표시 (|Δ| ≤ {EDGE}, 기본장갑)

동률은 규칙상 관통이다([관통·피해 개념 §Δ](../../combat/PENETRATION_DAMAGE_AND_VEHICLE_HP_CONCEPT_2026-11-07.md)). 의도하지 않은 경계라면 장갑이나 탄 중 한쪽을 5~10 비켜 두는 것을 검토한다.

""" + "\n".join(flags(NATO_ROUNDS, wp) + flags(WP_ROUNDS, nato)) + "\n"
    return md


if __name__ == "__main__":
    probs = verify()
    for p in probs:
        print("[정본 불일치]", p)
    if not probs:
        print("정본 대조: 전차 %d형식, 탄 %d종 모두 일치" % (len(TANKS), len(NATO_ROUNDS) + len(WP_ROUNDS)))
    if "--check" in sys.argv:
        sys.exit(1 if probs else 0)
    with open(os.path.join(ROOT, OUT), "w", encoding="utf-8") as f:
        f.write(build())
    print("생성:", OUT)
