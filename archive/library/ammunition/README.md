# TACTICAL 탄약·미사일 라이브러리 — 정식 카탈로그

> 탄약별 관통력·기본 피해·속도의 현행 데이터 카탈로그. 확정·잠정·미정 및 1989·후속 시대를 구분하며 [정본 소유권 규칙](../CANONICAL_RULES.md)을 따른다. 설계와 실행 코드 구현은 별개다.

## 전차포 / 화포 탄약

| 국적·구경 | 개별 정본 |
|---|---|
| 미국 105mm | [M392A2·M728 APDS, M735·M774·M833·M900 APFSDS 및 기타 탄약](cannon/US_105.md) |
| 미국 120mm (1989) | [M829·M829A1·M830](cannon/US_120.md) |
| 서독 105mm | [DM13 APDS·DM23 APFSDS(M111)·DM33 APFSDS(M413) 및 기타 탄약](cannon/WEST_GERMANY_105.md) |
| 서독 120mm (1989) | [DM13·DM23·DM23A1·DM33·DM33A1·DM43 및 HEAT-MP](cannon/WEST_GERMANY_120_1989.md) |
| 영국 120mm (1989 / 후속 시대) | [L15A3/A4/A5·L23A1·L26·L27A1·L31A7 및 L34A2 후보](cannon/UK_120.md) |
| 소련 125mm | [APFSDS 6종, HEAT·HE-FRAG·APERS](cannon/SOVIET_125.md) |
| 소련 BMP-3 100mm | [2A70 고폭탄](../vehicles/1989/ifv/BMP_3.md#3-100mm-2a70-고폭탄) |
| 동독 NVA 100/125mm | [NVA 탄약](cannon/NVA.md) |
| 전차별 기본 지급 탄종 | [NATO·소련 기본 탄종 연결](cannon/DEFAULT_TANK_AMMO.md) |

## 1989 기관포·기관총 탄약

- [A-10A GAU-8/A 30mm 탄약](autocannon/GAU8_A_30MM.md) · [고정 혼합급탄](../presets/1989/GAU8_A_COMBAT_MIX.md).

- [서독 게파르트 **35mm KDA DM21 HEI / DM13A1 SAPHEI-T / DM23 APDS-T**](autocannon/GEPARD_35MM.md) — 6거리×3각도 KE 관통력 이미지 수치, DM21 지상·공중 별도 CE 피해곡선, DM13A1 신관·외부 폭발, DM23 과관통. [차량 정본](../vehicles/1989/air_defense/GEPARD.md) · [탄띠 프리셋](../presets/1989/GEPARD_BELTS.md).
- [소련 초기형 2S6 **30mm 2A38 AP-T 83HP / HEF-T 129HP / HEF-I 152HP**](autocannon/TUNGUSKA_30MM_2A38.md) — 워썬더 0° KE/CE 6거리 자료, **5,000RPM·1,936발·HEF-I→HEF-T→HEF-I→AP-T**; [퉁구스카 차량](../vehicles/1989/air_defense/2S6_TUNGUSKA.md) · [탄띠](../presets/1989/TUNGUSKA_2A38_BELT.md).
- [미국 M163 M168 20mm **AP-I 38HP + HEI-T 68HP / 쉴카 AZP-23 23mm API-T 55HP + HEFI-T 108HP**](autocannon/M163_SHILKA_AA_20_23MM.md) — 각 탄종 제공 이미지/워썬더 거리별 KE/CE, **3 HE:1 AP 단일 고정 탄띠**. [M163](../vehicles/1989/air_defense/M163_VADS.md) · [쉴카](../vehicles/1989/air_defense/ZSU23_4_SHILKA.md) · [탄띠](../presets/1989/AA_FIXED_BELTS_M163_SHILKA.md).

- [IFV 기관포 피해 및 M791/M919 잠정 시험값](../systems/combat/AUTOCANNON_DAMAGE.md) · [M242/M792](../vehicles/1989/ifv/BRADLEY.md) · [Rh 202](../vehicles/1989/ifv/MARDER_1A2_1A3.md) · [2A42 및 2A28](../vehicles/1989/ifv/BMP_1_1P_2.md).
- [공통 기관총 기본탄](../vehicles/1989/apc/APC_BASE_AND_MACHINEGUNS.md). 개별 차량 및 무장 적용 범위는 차량 정본 참조.

## 후속 시대 / 현대 IFV 기관포

- [3UBR11 APFSDS-T](autocannon/3UBR11.md) — BMP 후속 시대 기관포탄 정본.

- [Puma MK30-2/ABM — 30mm DM33·DM21](../vehicles/modern/ifv/PUMA_S0_VJTF.md#4-mk30-2abm-30mm-기관포) — 차량 정본이 탄약 수치도 담당. 게파르트 35mm DM21과 별도.

## 후속 시대 / 현대 APFSDS

- [현대 120mm 탄약 — DM53·DM53A1·DM63·DM63A1(L/44·L/55), DM73·DM83(L/55A1), M829A2/A3/A4 및 M830A1](modern/APFSDS_120MM.md). 포신별 제원, 거리 노드, 피해 및 Anti-ERA를 구분한다.
- [현대 러시아 125mm APFSDS — 3BM42M·3BM46·3BM59/60·3BM69/70](modern/APFSDS_125MM.md). 3BM42M·3BM46의 포구초속은 자료기반 잠정값이며 근거리 KE 후보표는 정본 판정값이 아니다. 6종의 확정·미정 항목은 개별 정본 참조.
- [Anti-ERA 정본](../systems/armor/ANTI_ERA.md) · [피복 소모 정본](../systems/armor/SEVEN_ZONE_AND_KONTAKT_ERA.md). 탄종×ERA별 감쇄율, K5 비기폭, 포신별 보너스, 다층 ERA 최외곽층 적용과 피복 손실의 담당 정본.
- [근거리 0~10m KE 29종 3각도 참조표](references/NEAR_ZERO_10M_KE.md). 현행 기준표 및 추정 방식이며 개별 탄약 정본을 우선한다.

## 미사일

- **스트렐라-10 9M37/9M37M 발사 전 고정 2채널 시커 모드 및 플레어 저항성:** [미사일 정본](missiles/9M37_9M37M_STRELA10.md) — 광학/IR 모드별 플레어 저항성과 램프형 IRCM 감쇄율은 미사일 정본 참조. 발사 **전** 자동 선택·**후** 전환 없음, 야간 IR 모드. 광학 명중률은 CS 기반 판정. 정상 기본 명중률 **75~100% / 85~100%**(무/약기동), 급기동 추가 감쇄. [차량 정본](../vehicles/1989/air_defense/STRELA_10M2.md): 325HP·15/10/5/5/5/5/5 RHAe·즉응4+예비4=8발. [Mi-24 플레어/Lipa](../systems/air/MI24_FLARE_LIPA.md)·[공통 판정](../systems/air/COUNTERMEASURES_FLARE_IRCCM_ECCM.md). **9M37·9M37M 공통 25 CE·직격 375HP·근접 기본 140~245HP 확정**. [9M311](missiles/9M311_SAM.md)과 같은 조건부 신관/CE·거리 감쇄 구조, **근접 감지반경·성공률·폭발거리 피해 감쇄곡선은 별도 미정**. CE 비행거리 변화·재장전·저고도 임계값 미정, 코드 미구현.
- **채퍼럴 MIM-72A/C/E/G 미사일 게임 제원:** [미사일 정본](missiles/MIM72_A_C_E_G_CHAPARRAL.md) — 기본 명중률 **A 65~98 / C 75~100 / E 80~100 / G 85~100%**, 플레어 저항성 **22.5 / 55 / 60 / 80.5%**, 램프형 IRCCM 감쇄율은 미사일 정본 참조, **A 후방+제한적 측면 / C/E/G 전방위(정성 분류)**, 저연모터 **E/G**. **25 CE 공통**, 직격 **A 345HP / C·E·G 360HP**, 근접폭발 기본 **A 110~280 / C·E·G 130~245HP**. [M730 차체](../vehicles/1989/air_defense/M48_CHAPARRAL.md) **285HP·5/0/0/5/5/5/0·즉응4+예비8=12발**. 신관 작동률/반경·폭발거리 감쇄 함수, G형 1989 보급률 미정; 코드 미구현.
- **서독 Roland 2/3 자주방공 미사일 게임 제원:** [Roland 미사일 정본](missiles/ROLAND_2_3_SAM.md) — 최대 사거리 **6,300m/8,000m**, 거리무관 **30/35 CE**, 정상 직격 **395/420HP**, 근접신관 성공 시 기본 폭발피해 **155~295/180~325HP**. 레이더/광학 지상 추적+무선 지령유도, [9M311](missiles/9M311_SAM.md) 직격/조건부 근접신관 분기 재활용(롤란드는 레이더 근접신관, 세부 자체 미정), CE·폭발거리 감쇄 및 중복 합산 금지. [Roland 2 마르더 차체](../vehicles/1989/air_defense/ROLAND_2_MARDER.md) **525HP·7구역 35/25/20/10/5/5/5 KE(CE)·즉응2+예비8=10발**. 기본 명중률·추적 능력·신관 확률/작동거리·1989 Roland 3 공급 여부 미정. 코드 미구현.
- **1989 방공미사일:** [초기형 **9M311 SAM**](missiles/9M311_SAM.md) — **30 CE 거리 무관, 직격 415HP, 근접신관 성공 시 185~285HP 기본 폭발 피해**, 대상 CE 방호·폭발 거리 감쇄, 조건부 근접신관 발동 확률(수치 미정), **SACLOS/무선 지령 유도**, 초기 2S6 **4발**. [차량 정본](../vehicles/1989/air_defense/2S6_TUNGUSKA.md).

| 계열 | 개별 정본 | 주요 구분 |
|---|---|---|
| BGM-71 TOW A/B/C/D/E/F | [TOW 계열](missiles/TOW_FAMILY.md) | 2A 탠덤·2B 상부 전용 CE 240/535 HP |
| 소련 125mm 포발사 9M112/9M119 | [Soviet 125 ATGM](missiles/SOVIET_125_GUN_LAUNCHED.md) | 후기 9M119M 1989 제외, 9M124 선택 미정 |
| 서독 MILAN 1/2 | [MILAN](missiles/MILAN_1_2.md) | Marder 관련 |
| 현대 Spike LR / LR II | [Spike 계열](missiles/SPIKE_LR_LR2.md) | 현대 Puma VJTF 예정 미사일, 제원 및 유도 특성 정본 |
| 100mm 포발사 9M117 계열 | [9M117 / 9M117M1](missiles/9M117_FAMILY.md) | 기본형 기존 NVA 데이터 참조, M1 후속 시대 |
| 소련 BMP 탑재 | [BMP ATGM](missiles/BMP_ATGM.md) | 차량별 호환 |
| 미국 AGM-114A | [Hellfire](missiles/AGM_114A_HELLFIRE.md) | AH-64A 관련 |
| 소련 Mi-24 탑재 | [Hind ATGM](missiles/MI24_ATGM.md) | 6종 제원, 희귀 도입 설정 구분 |

- [AIM-9L Sidewinder](missiles/AIM_9L_SIDEWINDER.md) — A-10A 자체 방어용 무장 정본.

- [AGM-65B/D Maverick](missiles/AGM_65B_D_MAVERICK.md) · [AGM-65G Maverick](missiles/AGM_65G_MAVERICK.md) — A-10A 미사일별 게임 설계 정본.
- [**서방 ARM 1989 — AGM-88 함·AGM-45 슈라이크 + ARM 공통 규칙 (초안)**](missiles/ARM_WEST_1989.md) — 함 18km(PB 25km)·950m/s·꺼진 뒤 오차 초당 12m, 슈라이크 8km·500m/s·대역 하나 선택·오차 초당 40m. 수치 제안, 코드 미구현

## 1989 적재·전투 규칙

- [검산한 32종 × 3 = 96개 프리셋](../presets/1989/README.md)
- [기존 탄약 전체 원본](../../ammo/README.md) — **레거시 출처·이력 검증용**.
- **관통 배율·HEP·ERA·장전·보급 공통 시스템**은 [시스템 카탈로그](../systems/README.md)를 우선한다.
