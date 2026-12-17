# TACTICAL 차량 제원 라이브러리 — 정식 카탈로그

> **현행 차량 스펙 카탈로그.** 확정·잠정·미정 상태를 구분하며 [정본 책임 규칙](../CANONICAL_RULES.md)을 따른다. 설계와 실행 코드 구현은 별개다.

## 1989년 본편 전차

- [**32종 전차 검색 색인과 HP 표**](tanks/1989/README.md) — 미국 5·서독 6·소련 14·NVA 7
- [1989 전차 통합 상부장갑·ERA 상부 피복률](tanks/1989/UPPER_ARMOR.md)
- 국가별 상세: [미국](tanks/1989/US.md) · [서독](tanks/1989/WEST_GERMANY.md) · [소련](tanks/1989/SOVIET.md) · [동독 NVA](tanks/1989/NVA.md)
- [1989 본편 96개 탄약 적재 프리셋](../presets/1989/README.md)

## 후속 시대 / 현대 전차

- [M1A2 (1992·1998) 2종](tanks/post-1989/M1A2_1992_1998.md) — 1989년 본편에 포함하지 않음
- [M1A2C (SEP v3)](tanks/modern/M1A2C.md) — 7구역 고정장갑, TUSK I/II 교체형 ARAT, **1,450 HP**
- [Leopard 2A8](tanks/modern/LEOPARD_2A8.md) — 1,450 HP, 모듈러 증가장갑, Trophy HV 좌·우 독립
- [T-90M (2026)](tanks/modern/T-90M_2026.md) — **1,450 HP**, 기본장갑 7구역, Relikt 전면/상부 +240(+560), **차체·포탑 측면 2겹 +220(+1020)**, 부위별 피복률·AP/HEAT/HE 소모율 확정, **측면 Anti-ERA 최외곽만 적용**, [Arena-M APS](../systems/aps/ARENA_M_T90M.md) **4방향×3발·140ms·0.25초·45~1,000m/s**, 교차 방어 가능(구획별 상세각·성공률 미정)
- [T-14M 아르마타](tanks/modern/T-14M.md) — **1,500 HP**, 기본장갑 7구역·증가장갑 4구역 KE/CE·피복률·독립 HP(**1,150/700/250/550**)·탄종별 감쇄·**잔존 38.5%**, **Malakhit ERA** 일반형 +275(+630)·차체 측면 이중층 **+260(+1210)**·피복률 및 **바깥층만 Anti-ERA 적용** 확정. **증가장갑 → ERA 판정**, [명중 계층별 소모 규칙](../systems/armor/T14M_MALAKHIT_ERA.md). [Afghanit APS](../systems/aps/AFGHANIT_T14M.md) 전방 ±60°·좌우 5발·90ms·0.2초 차탄 대기·50~1,700m/s·KE 관통력 최대 38% 감쇄 및 **무인포탑 차량 HP 피해 50% 감쇄**

**한국 전차 라인** (유럽 본편 자동 편입 없음)
- [**K1 (88전차)**](tanks/korea/K1.md) — 1,000 HP, 차체 전면 3띠(경사판 220(245) 도탄 68% / 상부 345(680) / 하부 175(240) 도탄 42%), 포탑 전면 470(940). 105mm KM68A1·[K270/K274](../ammunition/cannon/KOREA_105.md). 띠 높이비·적재 미정
- [**K1A2**](tanks/korea/K1A2.md) — 1,350 HP, 3띠(경사판 220(245) 68% / 상부 420(880) / 하부 220(320) 42%), 포탑 전면 680(1100)·측면 285(520). 120mm KM256·[K276/K277](../ammunition/cannon/KOREA_120.md). 적재 미정
- [**K2 흑표 — 작성 중**](tanks/korea/K2.md) — 1,400 HP, 3띠(경사판 220(245) 도탄 70% / 상부 495(980) / 하부 145(230) 도탄 40%), 포탑 전면 800(1300), 포탑 측면 앞 85(225)·바슬 105(380), 차체 측면 115(320)/30(105), 측면 반응장갑 +65(+500)(차체 45%·포탑 58%). 탄약 대기

## 후속 시대 / 현대 IFV

- [Puma S0·Puma VJTF](modern/ifv/PUMA_S0_VJTF.md) — 공통 차량 제원·증가장갑·ERA·MUSS·30mm 기관포 및 탄약, VJTF 관측장비·MELLS 차이. [Spike LR/LR II](../ammunition/missiles/SPIKE_LR_LR2.md).

## 1989 장갑차·정찰

| 종류 | 개별 정본 |
|---|---|
| 미국 IFV/CFV | [M2·M2A1·M2A2 Bradley](1989/ifv/BRADLEY.md) · [TOW 미사일 정본](../ammunition/missiles/TOW_FAMILY.md) |
| 서독 IFV | [Marder 1A2/1A3](1989/ifv/MARDER_1A2_1A3.md) · [MILAN](../ammunition/missiles/MILAN_1_2.md) |
| 소련 IFV | [BMP-1·1P·2](1989/ifv/BMP_1_1P_2.md) · [BMP-3](1989/ifv/BMP_3.md) · [BMP 탑재 ATGM](../ammunition/missiles/BMP_ATGM.md) · [9M117 계열](../ammunition/missiles/9M117_FAMILY.md) |
| APC 기본형 | [M113A2/A3·BTR-70/80](1989/apc/APC_BASE_AND_MACHINEGUNS.md) |
| APC 추가형 | [BTR-60PB·M113G·Fuchs·BTR-50PK·MT-LB](1989/apc/APC_ADDITIONAL.md) |
| 정찰차량 | [BRDM-2·Luchs·BRM-1K·M3/M3A1 Bradley](1989/recon/RECON_VEHICLES.md) |

## 1989 자주대공포

- [**미국 M163 VADS — M113A2 400HP·20mm M168 HEI-T 68HP / AP-I 38HP·3:1 고정 탄띠·AI 가변 점사·대공 유효 1.2km/최대 1.5km**](1989/air_defense/M163_VADS.md) — [20mm/23mm 탄약 상세](../ammunition/autocannon/M163_SHILKA_AA_20_23MM.md), 레이더·포탑 방호 수치 미정

- [**서독 Flakpanzer Gepard — 35mm KDA 2문·650 HP·7구역 장갑·대공 유효 3.5km/최대 4km**](1989/air_defense/GEPARD.md) — [35mm 탄약](../ammunition/autocannon/GEPARD_35MM.md) · [대공형/범용형 실제 3:1 탄띠](../presets/1989/GEPARD_BELTS.md) · [수색레이더 최대 15km·공통 추적 규칙](../systems/air/RADAR_SEARCH_TRACKING.md)
- [**ZSU-23-4 Shilka — 7구역 20/15/10/15/15/10/15 KE(CE)·450HP·23mm 4문·API 55HP/HE 108HP·3:1 고정 탄띠**](1989/air_defense/ZSU23_4_SHILKA.md) — [사용자 이미지 KE/워썬더 CE 및 탄속](../ammunition/autocannon/M163_SHILKA_AA_20_23MM.md); **문당 900RPM·합계 3,600RPM / 대공 유효 2.5km·최대 3km 확정**. **M163보다 낮은 명중 안정성·신뢰성 방향** 채택; **4문 각 500발, 총 2,000발 전량 즉응탄(HE 1,500/AP 500), 준즉응탄 없음 확정**. 레이더 탐지거리·명중률 수치·고장률·외부 재보급 시간은 미정.

- [**9K35M2 스트렐라-10M2 — MT-LB 계열 단거리 SAM 차량**](1989/air_defense/STRELA_10M2.md) — **325HP**, 7구역 **15/10/5/5/5/5/5 RHAe**, **즉응 4발+예비 4발=8발**. [9M37/9M37M 시커 정본](../ammunition/missiles/9M37_9M37M_STRELA10.md): **발사 전 광학/IR 자동 선택·발사 후 고정**, 광학 모드 CS 기반 명중률, 플레어 저항성과 램프형 IRCCM 감쇄율 분리. **9M37/9M37M 25 CE·직격 375HP·근접 기본 140~245HP** 채택; 신관 반경·작동률·거리 감쇄는 개별 미정. 코드 미구현.
- [**M48 Chaparral / M730 단거리 SAM 차량 정본**](1989/air_defense/M48_CHAPARRAL.md) — **285HP·7구역 KE(CE) 5/0/0/5/5/5/0 RHAe·즉응 4발+예비 8발=총 12발**. [MIM-72A/C/E/G 미사일](../ammunition/missiles/MIM72_A_C_E_G_CHAPARRAL.md): A **345HP 직격/근접 110~280**, C/E/G **360HP/130~245**, 공통 **25 CE**; 명중률·플레어 저항성·IRCCM/모터 각 형식별 구분. 코드 미구현.
- [**9K37M1 부크-M1 (SA-11) 중거리 방공 포대 — 초안**](1989/air_defense/BUK_9K37M1.md) — 묶음 유닛 5대(지휘·수색·발사차 2·발사·적재차), 즉응 12+적재 4, 발사차마다 자체 레이더(90° 섹터·단독 교전), 채널 2, 9M38M1 직격 950/근접 410~715HP, 발사 12km·최소 2km·최저 30m. [중방공 공통](../systems/air/MEDIUM_HEAVY_AD_COMMON.md). 수치 제안, 코드 미구현
- [**서독 Marder 차체 Roland 2 자주방공차량 정본**](1989/air_defense/ROLAND_2_MARDER.md) — **525HP·7구역 KE(CE) 35/25/20/10/5/5/5 RHAe·즉응 2발+차내 예비 8발=총 10발**. [Roland 2/3 미사일 정본](../ammunition/missiles/ROLAND_2_3_SAM.md): 최대 사거리 **6.3/8km**, 거리무관 **30/35 CE**, 직격 **395/420HP**, 근접 기본 **155~295/180~325HP**. 지상 광학/레이더 추적+무선 지령유도, 기존 9M311 공통 분기 재활용. 기본 명중률·추적성능/신관 세부 미정, Roland 3 1989 지급량 미정. 코드 미구현.

- [**소련 초기형 2K22 / 2S6 Tunguska — 30mm 2A38 쌍열×2기/5,000RPM/1,936발·대공 유효 3km/최대 4km·9M311 4발**](1989/air_defense/2S6_TUNGUSKA.md) — [30mm AP-T 83/HEF-T 129/HEF-I 152HP](../ammunition/autocannon/TUNGUSKA_30MM_2A38.md), [4발 고정 탄띠](../presets/1989/TUNGUSKA_2A38_BELT.md), [9M311 SAM 30 CE·직격 415/근접 185~285HP](../ammunition/missiles/9M311_SAM.md); **7구역 KE(CE) 15/10/10/15/10/10/15 RHAe·차량 최대 425HP 확정**(알루미늄은 실차 재질 설명). 레이더 수치·신관 확률·신뢰도 수치는 미정. **런타임 미구현**.

## 1989 공격헬기

- [AH-64A Apache](1989/air/AH64A.md) · [AGM-114A Hellfire](../ammunition/missiles/AGM_114A_HELLFIRE.md) · [중구경 플레어·AN/ALQ-144](../systems/air/AH64A_FLARE_ALQ144.md). 기체 제원과 장비 규칙은 개별 정본 참조.

- [Mi-24D·V·P Hind](1989/air/MI24_D_V_P.md) · [Mi-24 탑재 대전차유도미사일](../ammunition/missiles/MI24_ATGM.md)
- [Mi-24D/V/P 방어 장비](1989/air/MI24_D_V_P.md) — D형 Lipa 선택 장착(기본 미장착), V/P형 기본 장착. [플레어·Lipa 상세](../systems/air/MI24_FLARE_LIPA.md).

## 1989 고정익 공격기

- [A-10A Thunderbolt II](1989/air/A10A.md) · [AIM-9L](../ammunition/missiles/AIM_9L_SIDEWINDER.md) · [플레어·채프](../systems/air/A10A_FLARE_CHAFF.md).

**공통 전투 시스템 정본**은 [시스템 카탈로그](../systems/README.md), **구형 자료**는 [이력 자료실](../history/README.md)에서 구분한다. 게임 코드 구현 사실은 별도 확인.
