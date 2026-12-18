#!/usr/bin/env python3
"""한국 라인 현대형(K1A2·K2) vs 현대 라인 결투 시험 (2026-12-18, 게임 설계 검토용, 게임 코드 아님).

sim_k1_duel.py(K1 설정, 피해 ×1.85)를 불러와 K1A2·K2·T-90M(2026)·M1A2C를 추가한다. 기존 시뮬 파일은 바꾸지 않는다
(sim_duel.py는 차량별 자동장전 시간 auto_t 한 줄만 추가, 기본 7.1 그대로).
정본: vehicles/tanks/korea/K1A2.md·K2.md, vehicles/tanks/modern/T-90M_2026.md·M1A2C.md, ammunition/cannon/KOREA_120.md,
      ammunition/modern/APFSDS_120MM.md·APFSDS_125MM.md, systems/armor/ANTI_ERA.md
† 시험 가정(정본 미정):
- T-90M 주포탄 = 3BM60(2km 530, 408HP, 1,660m/s). T-90M 기본 지급탄은 정본 미지정.
- M1A2C 주포탄 = M829A4(2km 635, 433HP, 1,650m/s, Relikt Anti-ERA 62.5%). 사통·야간은 M1A1 HA와 같게 둔다(사통 5, 열상 1세대).
- K1A2: 사통·야간 미정 → M1과 같게. 날탄 16발(프리셋 미정). 내부 피해 계열은 K1과 같다(배치 동일).
- K2: 사통 5, 열상 1세대(미정), 자동장전 5.75초(확정), 날탄 16발(바슬 전부 K279 가정). 내부 피해 계열 'K2'(†): 바슬 격리·차체 기초 격벽.
- T-90M: 사통 4, 소련 열상, 자동장전 7.1초, 날탄 15발. Arena-M은 날탄에 무관(속도 상한)이라 생략. 정면 Relikt는 차체 상부 띠·포탑에만.
- K2 측면 반응장갑: 측면 판정 도구가 차체 측면 전체에 한 피복률을 쓰므로 45% × 앞 58% ≈ 26%로 평균. 포탑 측면은 앞쪽 85만 쓴다(바슬 105 생략).
- 2026-12-18 사통·야간 정본 반영: 사통 6-1/6-2/6-3(GUN_LAYING_FCS, 값은 제안 초안), 열상 2세대(식별 3,000)·3세대(4,000) 채널(GROUND_OBSERVATION).
  K1A2 6-2·열상2/전차장 열상2, K2 6-3·열상3/열상3, M1A2C 6-2·열상3/열상3, T-90M 6-1·열상2/전차장 미광증폭(1세대 값).
  도구 한계: 전차장 '공유'는 야간맨눈으로 근사. 헌터킬러의 표적 인계 단축은 모델링하지 않았다(전차장 독립 탐지만 반영).
실행: python3 scripts/sim_korea_modern_duel.py [N]
"""
import os
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 800
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_k1_duel  # noqa: E402,F401  (K1·M1·T-64B 설정, dmg=1.85)
import sim_duel as D  # noqa: E402
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402
import sim_side_hits as SH  # noqa: E402

S.ERA.update({"RL": (12, 240), "RL2": (12, 220), "K2E": (6, 65)})
D.FCS_GEN.update({6.1: (.20, 1.04, 1.3, .7), 6.2: (.18, 1.03, 1.1, .6), 6.3: (.16, 1.02, .9, .5)})
D.CH.update({"열상2": (3000, 5000, 6000), "열상3": (4000, 6700, 8000)})
I.FATAL_G.setdefault("낮음~중간", .25)   # 낮음(.15)과 중간(.35) 사이 (K2 바슬 블로우아웃)
S.TARGETS["K1A2"] = dict(sil=(0.40, 2.10, 3.60, .66, .94), hp=1350,
                         hull=[("하부", 0, .44, 220, None, 0, .42), ("상부", .44, .74, 420, None, 0, 0), ("경사판", .74, 1, 220, None, 0, .68)],
                         tur=(680, None, 0))
S.TARGETS["K2"] = dict(sil=(0.43, 2.39, 3.60, .60, .90), hp=1400,
                       hull=[("하부", 0, .34, 145, None, 0, .40), ("상부", .34, .75, 495, None, 0, 0), ("경사판", .75, 1, 220, None, 0, .70)],
                       tur=(800, None, 0))
S.TARGETS["T-90M"] = dict(sil=(0.47, 2.23, 3.78, .56, .84), hp=1450,
                          hull=[("하부", 0, .37, 165, None, 0, 0), ("상부", .37, 1, 525, "RL", 92, 0)],
                          tur=(575, "RL", 90))
S.TARGETS["M1A2C"] = dict(sil=(0.48, 2.44, 3.66, .67, .90), hp=1450,
                          hull=[("하부", 0, .62, 435, None, 0, 0), ("경사판", .62, 1, 200, None, 0, .74)],
                          tur=(830, None, 0))
for r, v in {"K279": (630, 420, "120", 1780, "APFSDS-W"), "K276": (595, 410, "120", 1700, "APFSDS-W"),
             "3BM60": (530, 408, "125", 1660, "APFSDS-W"), "M829A4": (635, 433, "120", 1650, "APFSDS-DU")}.items():
    S.ROUNDS[r] = v[:3]
    D.MUZZLE_V[r] = v[3]
    I.ROUND_CLASS[r] = v[4]
D.TANKS["K1A2"] = dict(round="K276", fam="K1", auto=False, ap=16, night=("열상2", "열상2"), fcs=6.2, stab="독립", trav=40)
D.TANKS["K2"] = dict(round="K279", fam="K2", auto=True, auto_t=5.75, ap=16, night=("열상3", "열상3"), fcs=6.3, stab="독립", trav=40)
D.TANKS["T-90M"] = dict(round="3BM60", fam="소련 자동장전", auto=True, ap=15, night=("열상2", "미광증폭"), fcs=6.1, stab="독립", trav=24)
D.TANKS["M1A2C"] = dict(round="M829A4", fam="에이브럼스", auto=False, ap=20, night=("열상3", "열상3"), fcs=6.2, stab="독립", trav=40)
SH.LENGTH.update({"K1A2": 7.48, "K2": 7.5, "T-90M": 6.86, "M1A2C": SH.LENGTH["M1A1 HA"]})
SH.TUR_LEN.update({"K1A2": .62, "K2": .74, "T-90M": .68, "M1A2C": SH.TUR_LEN["M1A1 HA"]})
SH.SIDE.update({"K1A2": (120, 285, None, 0, 0), "K2": (115, 85, "K2E", 26, 58), "T-90M": (75, 315, "RL2", 80, 78), "M1A2C": (90, 355, None, 0, 0)})
SH.REAR.update({"K1A2": (40, 50), "K2": (40, 40), "T-90M": (40, 70), "M1A2C": SH.REAR["M1A1 HA"]})
SH.HULL_SIDE_SPLIT.update({"K1A2": (.47, 120, 30), "K2": (.58, 115, 30), "M1A2C": (.47, 90, 35)})
SH.SEG.update({"K1A2": SH.SEG["K1"], "K2": (.33, .28, .39, .31), "T-90M": (.29, .32, .39, .25), "M1A2C": SH.SEG["M1A1 HA"]})
I.TGT_FAMILY.update({"K1A2": "K1", "K2": "K2", "T-90M": "소련 자동장전", "M1A2C": "에이브럼스"})
I.FAMILY["K2"] = dict(crew="소련", ammo={   # 3인 승무원 → 소련식 승무원 목록(조종수·전차장·포수)을 빌림
    "차체 전면": ("중간", "중간"), "포탑 전면": ("아주낮음", "낮음"),
    "차체 우측": ("중간", "중간"), "차체 좌측": ("아주낮음", "낮음"),
    "포탑 우측": ("높음", "낮음~중간"), "포탑 좌측": ("높음", "낮음~중간"),
    "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("확정", "매우높음")})
I.FUEL_FIRE_SPREAD["K2"], I.FUEL_FATAL["K2"] = .10, "중간~높음"
I.SEG_INT["K2"] = {
    "앞쪽": dict(crew={"조종수": "높음"}, mods={"주행장치": "중간"}, ammo=("중간", "중간"), fuel="낮음~중간"),
    "중앙": dict(crew={"전차장": "중간", "포수": "중간"}, mods={"선회장치": "중간", "주행장치": "낮음"}, ammo=("아주낮음", "낮음"), fuel="낮음"),
    "뒤쪽": dict(crew={}, mods={"엔진": "높음", "주행장치": "중간"}, ammo=("없음", "낮음"), fuel="중간"),
    "버슬": dict(crew={}, mods={"자동장전기": "높음"}, ammo=("높음", "낮음~중간"), fuel="없음"),
}
I.SIDE_AMMO.update({("K2", "우측", "앞쪽"): ("중간", "중간"), ("K2", "좌측", "앞쪽"): ("아주낮음", "낮음")})
_band = I.band_ammo


def band_ammo(fam, band):
    if fam == "K2":
        return {"하부": ("중간", "중간"), "상부": ("중간", "중간"), "경사판": ("낮음", "낮음~중간")}.get(band)
    return _band(fam, band)


I.band_ammo = band_ammo


def run(label, a, b, anti=0.0, **kw):
    S.ERA["RL"] = (12, 240 * (1 - anti))
    S.ERA["RL2"] = (12, 200 + 20 * (1 - anti))   # 이중층: 바깥층 +20만 감쇄
    D.run(label, a, "전문", b, "전문", N=N, **kw)


if __name__ == "__main__":
    print(f"피해 배율 ×1.85, 2km, 전문 vs 전문, 각 {N}회. '헐다운' = 반차폐 + 엔진 정지(도구의 매복). 사통·야간은 2026-12-18 정본\n")
    print("| 시나리오 (A vs B, 2km) | A 승 | B 승 | 무승부·보류 | A 선제 사격 | 결착 시간 | 발사 A / B | 사격 보류 | 공황 발작 | 결과 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for night in (False, True):
        tag = "야간" if night else "주간"
        run(f"{tag} K2 vs T-90M, 둘 다 정지", "K2", "T-90M", night=night)
        run(f"{tag} T-90M vs K2, 둘 다 정지 (선제 반대)", "T-90M", "K2", night=night)
        run(f"{tag} K2 헐다운 vs T-90M 진격", "K2", "T-90M", night=night, ambush_a=True, moving_b=True)
        run(f"{tag} T-90M 헐다운 vs K2 진격", "T-90M", "K2", night=night, ambush_a=True, moving_b=True)
        run(f"{tag} K2 vs M1A2C, 둘 다 정지", "K2", "M1A2C", night=night)
        run(f"{tag} M1A2C vs K2, 둘 다 정지 (선제 반대)", "M1A2C", "K2", night=night)
        run(f"{tag} K2 헐다운 vs M1A2C 진격", "K2", "M1A2C", night=night, ambush_a=True, moving_b=True)
        run(f"{tag} K1A2 vs T-90M, 둘 다 정지", "K1A2", "T-90M", night=night)
        run(f"{tag} K1A2 헐다운 vs T-90M 진격", "K1A2", "T-90M", night=night, ambush_a=True, moving_b=True)
        run(f"{tag} K1A2 vs K2, 둘 다 정지", "K1A2", "K2", night=night)
        run(f"{tag} K2 vs K1A2, 둘 다 정지 (선제 반대)", "K2", "K1A2", night=night)
        run(f"{tag} 참고: M1A2C vs T-90M (M829A4 Anti-ERA 62.5%)", "M1A2C", "T-90M", night=night, anti=.625)
        run(f"{tag} 참고: T-90M vs M1A2C (선제 반대)", "T-90M", "M1A2C", night=night, anti=.625)
