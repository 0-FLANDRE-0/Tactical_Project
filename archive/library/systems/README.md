# 공통 시스템 라이브러리 — 정식 카탈로그

> 방호·전투·보급·지도·항공 설계 규칙의 카탈로그. 확정/잠정/미구현 상태와 [정본 책임 규칙](../CANONICAL_RULES.md)을 따른다.

## 장갑·APS
- [7구역 / Kontakt ERA 피복률 %p 손실](armor/SEVEN_ZONE_AND_KONTAKT_ERA.md)
- [BDD·D-Tech 비폭발성 증가장갑 독립 HP](armor/NON_EXPLOSIVE_ADDON_ARMOR.md)
- [2A8 모듈러 증가장갑(하한 42.5%)](armor/LEOPARD_2A8_MODULAR_ARMOR.md)
- [Anti-ERA 탄종·ERA별 감쇄 및 다층 ERA 최외곽만 적용](armor/ANTI_ERA.md)
- [T-14M 증가장갑·Malakhit 피격 계층](armor/T14M_MALAKHIT_ERA.md)
- [TUSK I/II ARAT](armor/ARAT_TUSK_I_II.md)
- [Trophy HV 좌우 독립 APS](aps/TROPHY_HV.md)
- [T-90M Arena-M APS — 포탑 추종 4구획×3발·총 12발·140ms·차탄 0.25초·45~1,000m/s](aps/ARENA_M_T90M.md)
- [T-14M Afghanit APS — 포탑 전방 ±60°·좌우 5발·90ms·차탄 0.2초·50~1,700m/s·KE 관통력 최대 38% 감쇄](aps/AFGHANIT_T14M.md)

## 전투·피해
- [105/120/125mm APFSDS 피해·과관통 곡선과 APDS 예외](combat/APFSDS_DAMAGE_CURVES.md)
- [지상 입사각·도탄·HEAT 신관 / **모든 공중장비 입사각 생략·거리별 0°값**](combat/ANGLE_RICOCHET_FUZE.md)
- [발사→착탄 2단계와 장갑구역](combat/TWO_STAGE_HIT.md)
- [**모든 탄약 2km 이후 거리별 관통력 감쇄**](combat/RANGE_PENETRATION_EXTRAPOLATION.md) — 기존 노드와 0~2km 감쇄 추세 기반 원거리 강화 감쇄, **거리무관 개별 탄종 예외** 및 수치 함수 미정
- [기관포 피해 정책](combat/AUTOCANNON_DAMAGE.md)
- [모든 공중장비·모든 탄종 **비관통 직격**, AP계열 **과관통** 시 기본 피해 최소 25%](combat/AIR_TARGET_DAMAGE.md)
- [HEP 30mm 파공·30~120mm 스폴/비파공 감쇄, HE-FRAG·APERS 피해 경로](combat/HEP_HEFRAG_APERS.md)
- [게파르트 DM21 지상/공중 폭발 피해곡선, DM13A1 신관·DM23 KE](../ammunition/autocannon/GEPARD_35MM.md) — HEP와 구분
- [퉁구스카 **30mm 2A38 탄약**](../ammunition/autocannon/TUNGUSKA_30MM_2A38.md) · [9M311 SAM](../ammunition/missiles/9M311_SAM.md) — 기본 HP 및 CE, 직격/근접신관 분리·신관 확률 미정
- [M163·쉴카 **20/23mm AP·HE 탄약 정본**](../ammunition/autocannon/M163_SHILKA_AA_20_23MM.md) — **AP-I 38/HEI-T 68/API-T 55/HEFI-T 108HP**, 3:1 고정 탄띠, 공중 최소 피해/정확한 CE 매핑 미정
- [IFV 고폭탄 공통 **지상 급감·공중 완만 감쇄** 곡선](combat/IFV_HE_DAMAGE_CURVES.md) — **20/25/30mm 기관포 HE 적용**, **73mm 그롬 OG-15V 제외**, 탄종별 기본 HP·CE값 불변, 상세 매핑 미정
- [범용 피격 반응 — 승무원·모듈·탄약고·누적 확률·스트레스](combat/MODULE_CREW_AMMO_INCIDENTS.md) — 복수 피해, 모듈 5단계·부분 자연 복구·보급 수리, 누적 확률, 개인 스트레스·차량 사기·비전투 전용 선형 회복, 지원 직접 회복 금지; 세부 수치 미정·신규 코드 미구현.
- [잔해·관측/선택](combat/WRECK_VISIBILITY.md)
- [소대·중대 교전 시험 v1 (2026-12-11)](combat/PLATOON_TEST_2026-12-11.md) — 관측·사격·연막·이탈 규칙의 다수 차량 검증, 소련 전차 발사기 사전 연막 역효과 발견

## 포병
- [포병·로켓·전술 미사일 — 범위와 목록](artillery/ARTILLERY.md) — 2026-12-11: **맵 안 유닛**(WARNO·Broken Arrow 방식, 전술 미사일 포함) 결정. 사격 방식·파편 모델·차량 피해 1차 규칙.
- [1989 포병 유닛 1차 묶음 — 실제 제원 조사](artillery/ARTILLERY_UNITS_1989.md) — M109A3G·2S1·2S3·M106·2S12·BM-21·M270·M981·PRP-3

## 운용·지도·항공
- [**지상 차량 관측 — 식별 3단계·관측 채널·포수/전차장 분리**](observation/GROUND_OBSERVATION.md) — 2026-12-10 구조·채널 거리·날씨·시간 누적 확정, 탐지:분류:식별 거리 1:0.5:0.3. 표적 크기·열 등급·열 역전은 2026-12-11 확정. 연막은 [연막·차폐제](observation/SMOKE_OBSCURANTS.md). 코드 미구현.
- [발사 흔적 — 전장 안개 속 발사 지점 표시](observation/LAUNCH_SIGNATURE.md) — 2026-12-11: 아무도 안 봐도 포탄·로켓·미사일이 날아가는 궤적 자체가 보인다(마커 없음, 유닛은 계속 안 보임). 종류별 후연·발사 연기 차이. 별도 대포병 시스템 대신 이것으로 대응.
- [장전·탄약 이동·보급/비용/편성](logistics/RELOAD_AMMO_SUPPLY.md)
- [1989 전차 96개 프리셋](../presets/1989/README.md)
- [공중·지상 센서 신호와 레이더 수색·탐지·추적](air/RADAR_SEARCH_TRACKING.md) — CS/IR/RCS, 관측자별 환경 보정, 수색과 정밀추적 및 사격통제 분리.
- [방향별 IR 신호 및 IR 시커 락온](air/IR_SIGNATURE_LOCKON.md) — 기체별 기본 IR, 노출면 가중, 실효 IR, 시커별 최소 요구 IR.
- [항공 플레어·IRCM·IRCCM·ECCM 공통 규칙](air/COUNTERMEASURES_FLARE_IRCCM_ECCM.md) — 플레어와 램프형 IRCM 독립 판정, 포화형 J/S, 최대 기만확률 98%, 미사일별 감쇄율, 광학 채널 별도. 출력 적용률·IRCCM 단계 경계 미정, 실행 코드 미구현.
- [Mi-24 ASO-2V 플레어·Lipa](air/MI24_FLARE_LIPA.md) — D형 Lipa 선택 장착, V/P형 기본 장착 및 적재 차이, 일반/긴급 살포, 공통 IRCM 규칙.
- [AH-64A 플레어·AN/ALQ-144](air/AH64A_FLARE_ALQ144.md) — 플레어 적재, 일반/긴급 살포, 공통 IRCM 규칙.
- [A-10A 플레어·채프](air/A10A_FLARE_CHAFF.md) — 예방/표준/긴급 살포, 시간효율 및 장비 세부 규칙.
- [자주대공포 **발당 명중률 잠정 시험안**](air/AA_GUN_HIT_PROBABILITY.md) — **게파르트 500m~4km 제안 범위**, M163 근거리 안정성·거리/오차 민감도(정량 미정); 사격·탐지·점사 확률 구분, 코드 미구현
- [항공 투입·방공·레이더 LOS](air/AIR_ENTRY_RADAR_AA.md)
- [**중거리·중방공 공통 규칙**](air/MEDIUM_HEAVY_AD_COMMON.md) — 크루그·쿠브·호크·부크·PAC-1·S-300V. 다중 차량 묶음 유닛, 고정 전개·자동/수동 배치(지휘 차량 기준 최대 거리), 최소 사거리·최저 고도·저고도 클러터, 시야선 유지 유도, 탄두 무게 제곱근 피해. 수치 제안, 코드 미구현
- [지도 크기·LOS·경로탐색·분대 AI](maps/LARGE_MAP_LOS_AND_AI.md)

**피복률 손실과 추가장갑 HP 감소, Anti-ERA, APS 재고는 서로 다른 상태.** 관통력·기본 피해·피해 배율·증가장갑 충격 HP도 각각 분리. WIP의 시험 구현은 전체 차량 범용 구현의 증거가 아님.

- [진지·요새화·장애물](engineering/FIELD_FORTIFICATION.md) — 2026-12-12 사용자 방향(준비된 방어선 / 덜 된 곳 / 무방비, 보병 손 굴착 vs 공병·장비·보급), 초안
- [기지·보급망 구조](logistics/BASES_SUPPLY_NETWORK.md) — 2026-12-12 사용자 확정: MOB → FOB → FARP/COP → BP·방어진지, CP, 구조물 건설 = 보급라인 형성·할당 차량 자동 보급
  - [섹터 점령](logistics/SECTOR_CONTROL.md) — CP 지휘 반경 기반 점령률, 소형 목표 보너스, 검증 결과
  - [탄약 도입 단계(IOC/FOC) 가격·가용량](logistics/AMMO_AVAILABILITY_1989.md) — 구형·표준·보급 중·초도·희귀 5단계(배율 0.7~2.5 확정)
  - [장비·부대 가용 수량표](logistics/UNIT_AVAILABILITY_1989.md) — 보병·대전차·정찰·포병·헬기·CAS·방공·공병 판당 수량(제안)
  - [연료](logistics/FUEL_1989.md) — 게임 연료통(전차 40~60분, 헬기 25~35분), 재급유 물자, 판 안 재급유 필요
  - [자원·인력·증원·보급 수입](logistics/ECONOMY_MANPOWER.md) — 물자·탄약·인력, 진영 비대칭, 소대 비용 v2, 트럭 할당 수입, 긴급 징집·종료 판정
- [탄약 무게·보급 단위 1989](logistics/AMMO_WEIGHTS_1989.md) — 보급 단위 1 = 10kg(사용자 확정), 탄종별 포장 포함 무게 초안

## 실험 현대 패키지

- [드론·전자전](drones/DRONES_EW_MODERN.md) — FPV·광섬유 FPV·배회 탄약, 상부 판정(철망 → ERA → 증가장갑), APS 속도 하한과 드론, 재머(2026-12-13 제안)
