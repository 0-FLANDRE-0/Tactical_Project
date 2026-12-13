# 보병 문서 목록

| 문서 | 내용 |
|---|---|
| [보병 설계](DESIGN.md) | 부대 구성·편제, 부상 단계(§10), 명중·자세·은엄폐·응급처치(§11), 제압(§12), 보병-장갑 협동과 AI 사격 규칙(§13) |
| [방어구·탄약](ARMOR_AMMO.md) | 방어구 표시(임무형/NIJ), 서부군집단 지급, 소총탄 관통(KE)·상대 피해, 방어구 방호 넓이·방탄값 |
| [대전차화기](AT_WEAPONS.md) | RPG-7 탄종, 일회용 대전차화기, 판처파우스트 3, 칼 구스타프, 드래곤, 명중률·조준 시간 |
| [기갑·차량 화기의 대보병 성능](VEHICLE_WEAPONS_VS_INFANTRY.md) | 고폭 R50(확정), 파편 수 기반 다중 피격(§1-B), M494 캐니스터, 철갑 0.05m, 기관총 |
| [보병 시험 기록 2026-12-11~12](INFANTRY_TEST_2026-12-12.md) | 부상·제압·분대 교전 시험 결과. **최신 기준은 §5(정정 후)** |

## 시뮬 스크립트

- 공용 수치: `scripts/infantry_params.py` — 문서가 정본, 수치를 바꾸면 여기도 같이 바꾼다.
- `scripts/sim_platoon_combined.py`(소대 대 소대, 보병 + 차량 — 시험 기록 §15)
- `scripts/sim_infantry_wound.py`(부상), `scripts/sim_infantry_suppress.py`(제압), `scripts/sim_squad_fight.py`(분대 교전: 기본 / `at` / `at pos` / `at coop` / `at presmoke`).

## 다음 할 일

1. 시뮬의 폭발 피해를 파편 수 기반 다중 피격(VEHICLE_WEAPONS_VS_INFANTRY §1-B)으로 바꾸고 포병·IFV 시험 재실행.
2. AI 교리 문서(사격 통제, 대전차 사수 일부 화력 전환) — 결과가 AI 규칙에 크게 좌우된다.
3. 나중: 수류탄·박격포·분대 칼 구스타프·참호, 소련 중대 대전차(메티스·SPG-9), 사진 측정(6B3·SSh-68 넓이).
- [보병 종류별 기본 프리셋 — 1989](INFANTRY_TYPES_1989.md) — 기계화·경보병·공수·서독 기갑척탄병·예비군 / BMP·BTR·VDV·동독군·2선 동원, 특수부대 자리
