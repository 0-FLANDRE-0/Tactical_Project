#!/usr/bin/env python3
"""ATGM 대 연막 — 유도 끊김 시험 (게임 설계 검토용, 게임 코드 아님) — 2026-12-11.

규칙(SMOKE_OBSCURANTS §2-B):
- 표적 전차가 발사를 목격하면(확률 OBS_LAUNCH) 반응 REACT초 뒤 연막 일제 → 형성(서방 2초, 소련 3D6 10초).
- 형성 시각이 착탄 전이면 그 순간 유도를 잃는다(비컨·조준선 모두 연막 판정, 아래 표). 잃은 뒤에는 마지막 명령으로 직진:
  σ_후 = √(σ_유도² + (DRIFT × 남은 비행시간)²), 표적 정면 상자 3.6 × 2.3m 근사.
- 유도 유지 조건: 발사기가 표적을 볼 수 있고(열상 조준기 + 일반 연막) 비컨도 보일 때(열 비컨 + 일반 연막).
실행: python3 scripts/sim_atgm_smoke.py
"""
import random
from math import erf, sqrt

OBS_LAUNCH = .50   # 표적 승무원이 발사 섬광을 목격할 확률 (RWR 문서의 미사일 육안 탐지 50%와 같게)
REACT = 1.5        # 목격 → 연막 발사 반응 시간(s)
DRIFT = 1.5        # 유도 상실 후 표류(m/s)
SMOKE = {"M1A1 HA": ("적외선", 2.0), "Leopard 2A4 C": ("일반", 2.0), "T-72B (1989)": ("일반", 10.0)}
# 미사일: (평균 속도 m/s, 유도 σ m @2km, 비컨, 발사기 열상 조준 여부, 유도 방식)
MSL = {
    "TOW(ITOW, 근적외 비컨)": (195, .41, "근적외", True, "SACLOS"),
    "TOW 2(열 비컨 추가)": (195, .41, "열", True, "SACLOS"),
    "MILAN 2": (160, .51, "근적외", True, "SACLOS"),
    "9M113 콩쿠르스": (210, .51, "근적외", False, "SACLOS"),
    "9M114 슈투름(헬기)": (360, .36, "근적외", False, "SACLOS 무선"),
    "9M117 바스티온(포발사 빔 라이딩)": (340, .36, "레이저 빔", False, "빔 라이딩"),
    "9M14 말류트카(수동)": (115, .86, "육안", False, "MCLOS"),
}
VS = {
    "M1A1 HA": ["9M113 콩쿠르스", "9M114 슈투름(헬기)", "9M117 바스티온(포발사 빔 라이딩)", "9M14 말류트카(수동)"],
    "Leopard 2A4 C": ["9M113 콩쿠르스", "9M114 슈투름(헬기)", "9M117 바스티온(포발사 빔 라이딩)"],
    "T-72B (1989)": ["TOW(ITOW, 근적외 비컨)", "TOW 2(열 비컨 추가)", "MILAN 2"],
}


def Phi(x):
    return .5 * (1 + erf(x / sqrt(2)))


def p_box(s, W=3.6, H=2.3):
    return (2 * Phi(W / 2 / s) - 1) * (2 * Phi(H / 2 / s) - 1)


def keeps_guidance(m, kind):
    _, _, beacon, thermal, _ = MSL[m]
    if kind == "적외선":
        return False
    return thermal and beacon == "열"  # 일반 연막: 열상으로 표적을 보고 열 비컨으로 미사일을 볼 때만 유지


def run(m, tgt, d=2000, N=20000, smoke=True, rng=None):
    v, sg, *_ = MSL[m]
    T = d / v
    kind, form = SMOKE[tgt]
    hit = 0.0
    for _ in range(N):
        t_loss = None
        if smoke and rng.random() < OBS_LAUNCH:
            tf = REACT + form
            if tf < T and not keeps_guidance(m, kind):
                t_loss = tf
        if t_loss is None:
            hit += p_box(sg)
        else:
            hit += p_box(sqrt(sg ** 2 + (DRIFT * (T - t_loss)) ** 2))
    return hit / N, T


if __name__ == "__main__":
    rng = random.Random(1989)
    print("| 표적(연막) | 미사일 | 2km 비행 | 연막 없음 | 자동 연막 | 1km 자동 연막 |\n|---|---|---:|---:|---:|---:|")
    for tgt, ms in VS.items():
        for m in ms:
            p0, T = run(m, tgt, smoke=False, rng=rng)
            p1, _ = run(m, tgt, rng=rng)
            p2, _ = run(m, tgt, d=1000, rng=rng)
            print(f"| {tgt} ({SMOKE[tgt][0]}, {SMOKE[tgt][1]:.0f}초) | {m} | {T:.1f}초 | {p0*100:.0f}% | {p1*100:.0f}% | {p2*100:.0f}% |")
