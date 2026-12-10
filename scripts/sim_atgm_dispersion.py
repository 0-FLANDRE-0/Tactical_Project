#!/usr/bin/env python3
"""ATGM 산포(σ) vs 전차포 — 거리별 명중률·띠별 피격 분포 (게임 설계 검토용, 게임 코드 아님).

ATGM σ (2026-12-10 사용자 합의 초안):
  σ = 비행 방식 기본값 × 사수 능력 배율 + 0.03m × 거리(km), 포착 구간(최소 사거리 + 300m 이내) ×1.5
  고속 지령·빔 라이딩 0.30 / 직진(TOW) 0.35 / 활강·낙하(헬파이어) 0.40 / 회전 안정(MILAN·파곳·콩쿠르스·팔랑가) 0.45 / 수동(말륫카) 0.80
  사수 능력 배율: 일반 1.15~0.85, 수동(MCLOS) 1.60~0.80 (능력 0~100, 45 = 1.0)
전차포 σ (시험 가정, 정본 σ 식은 미정): 0.25m × 거리(km) — sim_duel.py의 2km σ 0.5와 맞춤.
표적: M1A1 HA 정면, 조준점 = max(포탑링, 보이는 부분 중앙)(개활지 = 포탑링), 2D 정규 산포.
  띠: 하부(0~0.62)·경사판(0.62~1, 차체 높이비), 포탑. 기하는 sim_frontal_engagement.py 재사용.
콩쿠르스 1발 관통: 경사판 명중 × (1 − 경사판 불발 20%), 하부(CE 740)·포탑은 못 뚫음.
실행: python3 scripts/sim_atgm_dispersion.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_frontal_engagement as F  # noqa: E402

F.USE_LFP = True
TGT = F.TARGETS["M1A1 HA"]
F.LFP_R = F.LFP["M1A1 HA"][0]

PTS = [0, 15, 30, 45, 60, 75, 90, 100]
SKILL_N = [1.15, 1.10, 1.05, 1.0, .97, .94, .89, .85]
SKILL_M = [1.60, 1.40, 1.20, 1.0, .93, .87, .83, .80]
BASE = {
    "슈투름·포발사(고속 지령)": (.30, False),
    "TOW(직진)": (.35, False),
    "헬파이어(활강·낙하)": (.40, False),
    "콩쿠르스·MILAN(회전 안정)": (.45, False),
    "말륫카(수동)": (.80, True),
}
DUD_GLACIS = .81 * .25


def lin(x, xs, ys):
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]


def sigma_atgm(kind, d_km, skill=45):
    b, manual = BASE[kind]
    m = lin(skill, PTS, SKILL_M if manual else SKILL_N)
    return b * m + .03 * d_km


def row(label, s):
    pl, pg, pt = F.geometry(TGT, s, 0.0)
    hit = pl + pg + pt
    return f"| {label} | {s:.2f} | {hit*100:.0f}% | {pl/hit*100:.0f} / {pg/hit*100:.0f} / {pt/hit*100:.0f} | {pg*(1-DUD_GLACIS)*100:.0f}% |"


if __name__ == "__main__":
    print("| 무기·거리 | σ(m) | 명중 | 피격 분포 하부/경사판/포탑 (%) | 콩쿠르스형 관통/발 |")
    print("|---|---:|---:|---|---:|")
    for d in (1, 2, 3):
        print(row(f"전차포 {d}km", .25 * d))
    for kind in BASE:
        for d in (1, 2, 3, 4):
            print(row(f"{kind} {d}km", sigma_atgm(kind, d)))
    print("\n말륫카 사수 능력별 (2km)")
    for sk in (15, 45, 75):
        print(row(f"말륫카 능력 {sk}", sigma_atgm("말륫카(수동)", 2, sk)))
