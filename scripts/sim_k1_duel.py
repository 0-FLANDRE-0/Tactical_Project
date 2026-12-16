#!/usr/bin/env python3
"""K1(1989) 결투 시험 (2026-12-16, 게임 설계 검토용, 게임 코드 아님).

sim_duel.py(2km 1v1, 관측·사통·내부 피해·스트레스)에 K1 데이터를 끼워 넣어 돌린다. 기존 시뮬 파일은 바꾸지 않는다.
K1 정본: archive/library/vehicles/tanks/korea/K1.md, 탄약: archive/library/ammunition/cannon/KOREA_105.md
- 차체 전면 3띠: 하부 0~0.44 175 KE(도탄 42%) / 상부 0.44~0.74 345 / 경사판 0.74~1 220(도탄 68%), 포탑 전면 470, HP 1,000
- 측면 95/30(앞 47% 경계), 포탑 측면 195, 후면 40/50, 실루엣 지상고 0.40·전고 2.10·폭 3.60·차체높이비 0.66·포탑폭비 0.94
- 사통·조준경 = M1과 같음(사통 5단계·독립 안정화·열상 1세대·선회 40°/s). 주력탄 K270(2km 290 KE, 338HP, 1,490m/s), 날탄 16발(기본 1:2)
- 내부 피해 계열 'K1'(†시험 가정): 레오파르트 2 계열(디젤·4인·비격리 차체 탄 랙)을 바탕으로, 탄 위치를 사용자 적재(차체 전면 우측 29·차체 중앙 좌측 12·중앙 후방 6)에 맞춰 바꾸고 포탑 탄 없음.
기본 피해 배율 ×1.85(차량 대상 공통 정본)을 켠 상태로 돈다.
실행: python3 scripts/sim_k1_duel.py [N]
"""
import os
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1500
sys.argv = [sys.argv[0], "dmg=1.85"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_duel as D  # noqa: E402
import sim_frontal_bands as S  # noqa: E402
import sim_internal_damage as I  # noqa: E402
import sim_side_hits as SH  # noqa: E402

S.TARGETS["K1"] = dict(sil=(0.40, 2.10, 3.60, .66, .94), hp=1000,
                       hull=[("하부", 0, .44, 175, None, 0, .42), ("상부", .44, .74, 345, None, 0, 0), ("경사판", .74, 1, 220, None, 0, .68)],
                       tur=(470, None, 0))
S.ROUNDS["K270"] = (290, 338, "105")
D.MUZZLE_V["K270"] = 1490
D.TANKS["K1"] = dict(round="K270", fam="K1", auto=False, ap=16, night=("열상1", "야간맨눈"), fcs=5, stab="독립", trav=40)
SH.LENGTH["K1"], SH.TUR_LEN["K1"] = 7.48, .62
SH.SIDE["K1"] = (95, 195, None, 0, 0)
SH.REAR["K1"] = (40, 50)
SH.HULL_SIDE_SPLIT["K1"] = (.47, 95, 30)
SH.SEG["K1"] = (.33, .28, .39, .29)
I.ROUND_CLASS["K270"] = "APFSDS-W"
I.TGT_FAMILY["K1"] = "K1"
I.FAMILY["K1"] = dict(crew="서방", ammo={
    "차체 전면": ("중간", "중간~높음"), "포탑 전면": ("아주낮음", "낮음"),
    "차체 우측": ("중간", "중간~높음"), "차체 좌측": ("중간", "중간~높음"),
    "포탑 우측": ("없음", "낮음"), "포탑 좌측": ("없음", "낮음"),
    "차체 후면": ("아주낮음", "낮음"), "포탑 후면": ("없음", "낮음")})
I.FUEL_FIRE_SPREAD["K1"], I.FUEL_FATAL["K1"] = .10, "중간~높음"
I.SEG_INT["K1"] = {
    "앞쪽": dict(crew={"조종수": "높음"}, mods={"주행장치": "중간"}, ammo=("중간", "중간~높음"), fuel="낮음~중간"),
    "중앙": dict(crew={"전차장": "중간", "포수": "중간", "탄약수": "중간"}, mods={"선회장치": "중간", "주행장치": "낮음"}, ammo=("중간", "중간~높음"), fuel="낮음"),
    "뒤쪽": dict(crew={}, mods={"엔진": "높음", "주행장치": "중간"}, ammo=("없음", "낮음"), fuel="중간"),
    "버슬": dict(crew={"탄약수": "낮음"}, mods={}, ammo=("없음", "낮음"), fuel="없음"),
}
I.SIDE_AMMO.update({("K1", "우측", "앞쪽"): ("중간~높음", "중간~높음"), ("K1", "좌측", "앞쪽"): ("낮음", "중간"),
                    ("K1", "좌측", "중앙앞"): ("중간", "중간~높음"), ("K1", "우측", "중앙앞"): ("낮음", "중간"),
                    ("K1", "좌측", "중앙뒤"): ("낮음~중간", "중간"), ("K1", "우측", "중앙뒤"): ("낮음~중간", "중간")})
_band = I.band_ammo


def band_ammo(fam, band):
    if fam == "K1":   # 차체 전면 우측 29발 랙: 하부·상부 뒤, 경사판은 위로 빗겨감(† 시험 가정)
        return {"하부": ("중간", "중간~높음"), "상부": ("중간", "중간~높음"), "경사판": ("낮음", "중간")}.get(band)
    return _band(fam, band)


I.band_ammo = band_ammo

# 비교 상대 추가: T-64B (1984) — 정본 SOVIET.md(차체 전면 하부 175·상부 400, 포탑 420, 측면 75/155, HP 1,000, ERA 없음),
# 기본탄 3BM26(DEFAULT_TANK_AMMO), 사통 3·독립·24°/s(GUN_LAYING_FCS), 날탄 14(대기갑 프리셋), 야간 미광증폭.
D.MUZZLE_V["3BM26"] = 1720
D.TANKS["T-64B (1984)"] = dict(round="3BM26", fam="소련 자동장전", auto=True, ap=14, night=("미광증폭", "능동적외선"), fcs=3, stab="독립", trav=24)
SH.LENGTH["T-64B (1984)"], SH.TUR_LEN["T-64B (1984)"] = 6.54, .44
SH.SIDE["T-64B (1984)"] = (75, 155, None, 0, 0)
SH.REAR["T-64B (1984)"] = (40, 65)
SH.SEG["T-64B (1984)"] = (.29, .32, .39, 0.0)
# 비교 기준: M1 (1989, M774 350·338HP·1,508m/s, 날탄 21 = 대기갑 15+6) — 정본 US.md. 측면·후면은 M1A1 HA 구조, 포탑 측면 180.
S.ROUNDS["M774"] = (350, 338, "105")
D.MUZZLE_V["M774"] = 1508
I.ROUND_CLASS["M774"] = "APFSDS-W"
D.TANKS["M1"] = dict(round="M774", fam="에이브럼스", auto=False, ap=21, night=("열상1", "야간맨눈"), fcs=5, stab="독립", trav=40)
for k in ("LENGTH", "TUR_LEN", "REAR", "HULL_SIDE_SPLIT", "SEG"):
    getattr(SH, k)["M1"] = getattr(SH, k)["M1A1 HA"]
SH.SIDE["M1"] = (90, 180, None, 0, 0)
# 1989 이후 비교: K274 (2km 380, 345HP, 1,495m/s)
S.ROUNDS["K274"] = (380, 345, "105")
D.MUZZLE_V["K274"] = 1495
I.ROUND_CLASS["K274"] = "APFSDS-W"
D.TANKS["K1 (K274)"] = dict(D.TANKS["K1"], round="K274")
S.TARGETS["K1 (K274)"] = S.TARGETS["K1"]
I.TGT_FAMILY["K1 (K274)"] = "K1"
for k in ("LENGTH", "TUR_LEN", "SIDE", "REAR", "HULL_SIDE_SPLIT", "SEG"):
    getattr(SH, k)["K1 (K274)"] = getattr(SH, k)["K1"]

if __name__ == "__main__":
    print(f"피해 배율 ×1.85, 2km, 전문 vs 전문, 각 {N}회\n")
    print("| 시나리오 (A vs B, 2km) | A 승 | B 승 | 무승부·보류 | A 선제 사격 | 결착 시간 | 발사 A / B | 사격 보류 | 공황 발작 | 결과 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    E = "전문"
    for foe, lab in (("T-64B (1984)", "T-64B(84)"), ("T-72B (1989)", "T-72B(89)"), ("T-80U (1989)", "T-80U(89)")):
        D.run(f"K1 vs {lab}, 둘 다 정지·개활지", "K1", E, foe, E, N=N)
        D.run(f"K1 매복 vs {lab} 이동", "K1", E, foe, E, N=N, ambush_a=True, moving_b=True)
        D.run(f"{lab} 매복 vs K1 이동", foe, E, "K1", E, N=N, ambush_a=True, moving_b=True)
    D.run("측면 90°: K1 매복 vs T-72B(89) 측면 노출", "K1", E, "T-72B (1989)", E, N=N, ambush_a=True, flank_b=90, side_b=True)
    D.run("측면 90°: T-72B(89) 매복 vs K1 측면 노출", "T-72B (1989)", E, "K1", E, N=N, ambush_a=True, flank_b=90, side_b=True)
    D.run("참고: M1A1 HA vs T-80U(89), 둘 다 정지", "M1A1 HA", E, "T-80U (1989)", E, N=N)
    D.run("참고: M1A1 HA vs K1, 둘 다 정지", "M1A1 HA", E, "K1", E, N=N)
    if True:  # 비교 기준(M1)·1989 이후(K274)
        D.run("비교: M1 vs T-64B(84), 둘 다 정지", "M1", E, "T-64B (1984)", E, N=N)
        D.run("비교: M1 vs T-72B(89), 둘 다 정지", "M1", E, "T-72B (1989)", E, N=N)
        D.run("비교: K1 vs M1, 둘 다 정지", "K1", E, "M1", E, N=N)
        D.run("1989 이후: K1(K274) vs T-64B(84), 둘 다 정지", "K1 (K274)", E, "T-64B (1984)", E, N=N)
        D.run("1989 이후: K1(K274) vs T-72B(89), 둘 다 정지", "K1 (K274)", E, "T-72B (1989)", E, N=N)
