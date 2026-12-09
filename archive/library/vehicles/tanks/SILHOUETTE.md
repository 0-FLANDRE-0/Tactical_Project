# 전차 실루엣 치수 — 계열 비율 + 차량별 공개 제원 (1989·현대 공통)

> **게임 판정용 치수 정본(작성 중).** [산포 기반 명중·차체/포탑 피격 분배](../../systems/combat/TWO_STAGE_HIT.md#2026-12-09-사용자-방향--산포-기반-명중차체포탑-피격-분배)에 쓰는 차체·포탑 사각형 치수를 관리한다. 차량별 공개 제원은 1차 입력(2026-12-09), **계열 비율은 미정**(대표 모델 측정 대기), 코드 미구현. 장갑 KE(CE)·HP는 각 차량 정본이 소유한다.

## 원칙 (2026-12-09 사용자 방향)

- 전차전에 완전히 파고드는 게임이 아니므로 **계열 단위로 실루엣 비율을 통합**한다.
- **비율은 계열 대표 모델 1개에서 측정**하고, **절대 크기는 차량별 공개 제원**(전고·차체 폭·차체 길이·지상고)을 쓴다. 같은 계열 안의 높이·크기 차이는 공개 제원이 살린다.
- 공개 제원에 없는 값은 대표 모델(무료 공개 3D 모델, 워썬더 추출 모델 포함)을 공개 제원으로 축척을 맞춰 측정한다. **추출 모델 파일은 측정에만 쓰고 레포·빌드에 넣지 않는다.**
- 같은 계열이라도 포탑 형상이 크게 다른 차량은 **차량별 보정 한 줄**(예: 포탑 폭 +10%)로 처리한다. 처음에는 보정 없이 시작한다.
- 실측·기밀 치수 주장이 아니라 게임용 근사값이다.

## 박스 계산

```text
차체 박스: 바닥 = 지상고, 윗면 = 지상고 + (전고 − 지상고) × 차체높이비
          폭 = 차체 폭, 길이 = 차체 길이
포탑 박스: 바닥 = 차체 윗면, 윗면 = 전고
          폭 = 차체 폭 × 포탑폭비, 길이 = 차체 길이 × 포탑길이비
```

## 측정 기준 (잠정)

| 항목 | 기준 |
|---|---|
| 지상고 | 지면 ~ 차체 바닥. 이 높이 아래 착탄은 빗나감 |
| 전고 | 지면 ~ 포탑 지붕. **큐폴라·기관총·잠망경·안테나·원격무장 제외** |
| 차체 폭 | 사이드스커트·궤도 포함 최대 폭 |
| 차체 길이 | 포신 제외 차체 전장 |
| 차체높이비 | (차체 상면 − 지상고) / (전고 − 지상고) |
| 포탑폭비 | 정면 포탑 최대 폭(증가장갑·ERA 포함, 연막탄 발사기 제외) / 차체 폭 |
| 포탑길이비 | 포탑 길이(포신 제외, 바슬·적재함 포함) / 차체 길이 |

## A. 계열 비율 (전부 미정 — 대표 모델 측정 대기)

대표 모델은 2026-12-09 **사용자 제안** 기준.

| 계열 | 대표 모델 (사용자 제안) | 차체높이비 | 포탑폭비 | 포탑길이비 | 묶이는 차량 | 보정 후보 |
|---|---|---:|---:|---:|---|---|
| 에이브럼스 | M1A1 | 미정 | 미정 | 미정 | M1, IPM1, M1A1, M1A1 HA, M1A2 (1992/1998), M1A2C | — |
| 레오파르트 2 | Leopard 2A4 | 미정 | 미정 | 미정 | 2A3, 2A4 B-Type*, 2A4 C-Type, KVT, 2A8 | 2A8 쐐기형 포탑 증가장갑 |
| 레오파르트 1 | Leopard 1A5 | 미정 | 미정 | 미정 | 1A1A1, 1A5 | — |
| M60/M48 | M60A3 | 미정 | 미정 | 미정 | M60A3 TTS, M48A2GA2 | M48 포탑 형상 차이 |
| 치프틴 | Chieftain | 미정 | 미정 | 미정 | Mk.5/9/10/11* | Stillbrew 장착형 |
| 챌린저 | Challenger 1 | 미정 | 미정 | 미정 | Mk.2*, Mk.3* | — |
| T-55 | T-55A | 미정 | 미정 | 미정 | T-55A, T-55AM2, T-55AM2B | AM2/AM2B BDD 증가장갑 |
| T-64 | T-64B | 미정 | 미정 | 미정 | T-64A (1969/1975), T-64B (1976/1984), T-64BV | — |
| T-72 | T-72A | 미정 | 미정 | 미정 | T-72 Ural, T-72M (1981/1986), T-72M1, T-72A (1979/1983), T-72B (1985/1989) | T-72B 확대 포탑 |
| T-80 | T-80 (형식 미정, B 또는 U) | 미정 | 미정 | 미정 | T-80B (1978/1984), T-80BV, T-80U (1985/1989) | B와 U 포탑이 다름 — 대표가 아닌 쪽에 보정 |
| T-90 | T-90M | 미정 | 미정 | 미정 | T-90M (2026) | — |
| T-14 | T-14 | 미정 | 미정 | 미정 | T-14M | 무인포탑: 차체가 높고 포탑이 작음 |

`*` 1989 기존 32종 집계 외 추가 편성.

## B. 차량별 공개 제원 (m) — 2026-12-09 1차 입력

| 차량 | 계열 | 지상고 | 전고(포탑 지붕) | 차체 폭 | 차체 길이 | 포 축선(참고) | 포탑링(참고) |
|---|---|---:|---:|---:|---:|---:|---:|
| M1 / IPM1 | 에이브럼스 | 0.48 | 2.37 | 3.66 | 7.92 | 1.89 | 2.16 |
| M1A1 / M1A1 HA | 에이브럼스 | 0.48 | 2.44 | 3.66 | 7.92 | — | 2.16 |
| M1A2 (1992/1998) | 에이브럼스 | 0.43 | 2.44 | 3.66 | 7.92 | — | 2.16 |
| M1A2C | 에이브럼스 | 0.43 | 2.44 | 3.70 | 7.92 | — | 2.16 |
| Leopard 2A3 / 2A4 / KVT | 레오파르트 2 | 0.49 | 2.48 | 3.70 | 7.72 | — | — |
| Leopard 2A8 | 레오파르트 2 | 0.50 | 2.72 | 3.80 | 8.05 | — | — |
| Leopard 1A1A1 / 1A5 | 레오파르트 1 | 0.44 | 2.39 | 3.37 | 7.09 | — | — |
| M60A3 TTS | M60/M48 | 0.46 | **미정†** | 3.63 | 6.95 | 2.10 | 2.16 |
| M48A2GA2 | M60/M48 | 0.39 | **미정†** | 3.63 | 6.87 | ~2.00 | 2.16 |
| Chieftain | 치프틴 | 0.51 | **미정†** | 3.50 | 7.52 | — | — |
| Challenger 1 | 챌린저 | 0.50 | 2.50 | 3.51 | 8.33 | — | — |
| T-55A / AM2 / AM2B | T-55 | 0.43 | **2.35‡** | 3.27 | 6.20 | — | — |
| T-64 전 형식 | T-64 | 0.50 | 2.17 | 3.42 | 6.54 | — | — |
| T-72 Ural·M·M1·A | T-72 | 0.49 | 2.20 | 3.59 | 6.95 | — | — |
| T-72B | T-72 | 0.49 | 2.20 | 3.59 | 6.95 | — | — |
| T-80B / BV | T-80 | 0.38 | 2.22 | 3.58 | 6.98 | — | — |
| T-80U | T-80 | 0.45 | 2.20 | 3.60 | 7.01 | — | — |
| T-90M (2026) | T-90 | 0.47 | 2.23 | 3.78 | 6.86 | — | — |
| T-14M | T-14 | 0.50 (신뢰 낮음) | **3.30§** | 3.50 | 8.70 | — | — |

- **†** 공개 전고(M60A3 3.27, M48A2 3.09, Chieftain 2.90)는 큐폴라·기관총 포함 전체 높이로 보여 기준과 맞지 않는다. 대표 모델 측정 때 포탑 지붕 높이도 함께 잰다.
- **‡** T-55A 2.35는 큐폴라 상단 기준 자료. 포탑 지붕은 이보다 낮다. 임시값.
- **§** T-14 3.3m는 포탑 지붕 기준이라는 자료와 전체 높이라는 자료가 섞여 있고, 무인포탑 위 센서류 포함 여부도 불명확하다. 차체 높이 약 2.6m 추정 자료도 있다. 대표 모델 측정으로 확인 필요.
- **포 축선(참고):** 지면~주포 축선. 조준점 기준 후보. **포탑링(참고):** 포탑 폭 하한 참고.

### 자료 차이·선택 메모
- **M1 계열:** 전체 높이 2.89m는 기관총 포함. 포탑 지붕은 M1 2.37m, M1A1 이후 2.44m(8.0ft). M1A2C 폭 3.70m는 SEPv3 공개 제원.
- **Leopard 2:** 제조사 현행 2A4 제원은 포탑 지붕 2.64m로 원형 자료(2.48m)보다 높다. 1989 형식은 2.48m. 2A8은 포탑 지붕 2.72m, 폭은 3.8m와 4.0m 자료가 공존(3.8m 채택).
- **T-64:** 지상고 0.38~0.50m로 자료 차이가 크다(0.50 채택, 확인 필요). 차체 폭은 스커트 포함 3.415m.
- **T-72:** 포탑 지붕 2.19~2.23m. 포탑 지붕 기준을 명시한 자료의 2.2m 채택. T-72B 폭은 스커트 제외 3.46m 자료도 있다.
- **T-80B:** 차체 길이 7.4m(백과사전)와 6.98m(여러 제원표)가 충돌. 6.98m 채택. 폭도 3.4m/3.58m.
- **T-90M:** 차체 길이 6.68~6.90m, 폭 3.4~3.8m(스커트·ERA 포함 여부)로 자료 차이. 스커트 포함 3.78m, 차체 6.86m 채택.
- **T-14:** 차체 길이 8.7m는 여러 자료 공통이나 공식 확인 아님.
- **T-55:** 차체 길이 6.04~6.45m. T-55A 명시 자료의 6.20m 채택.
- **Chieftain:** 폭 3.66m(펜더) / 3.50m(스커트), 지상고 0.51~0.56m.

### 출처 — 1989 공개 제원
- M1: [FAS M1](https://man.fas.org/dod-101/sys/land/m1.htm) · [Gary's Combat Vehicle Reference Guide M1](https://www.inetres.com/gp/military/cv/tank/M1.html) · [AFV Database M1](https://afvdatabase.com/usa/m1abrams.html)
- M60A3: [CRREL 시험 차량 제원](https://coldregionsresearch.tpub.com/CR99_03/CR99_030077.htm) · [AFV Database M60](https://afvdatabase.com/usa/m60.html)
- Leopard 2: [Gary's Guide Leopard 2](https://www.inetres.com/gp/military/cv/tank/Leopard2.html) · [KNDS Leopard 2A4](https://knds.de/en/systems-products/tracked-vehicles/main-battle-tank/leopard-2-a4)
- Leopard 1A5: [KNDS Leopard 1A5](https://knds.de/en/systems-products/tracked-vehicles/main-battle-tank/leopard-1-a5) · [Special Ops Leopard 1](https://special-ops.org/leopard-1-mbt)
- M48A2: [Gary's Guide M48](https://inetres.com/gp/military/cv/tank/M48.html) · [AFV Database M48](https://afvdatabase.com/usa/m48patton.html)
- Challenger 1: [Special Ops Challenger](https://special-ops.org/?p=79118) · [FAS Challenger 1](https://man.fas.org/dod-101/sys/land/row/challenger1.htm)
- Chieftain: [History of War Chieftain](https://www.historyofwar.org/articles/weapons_chieftain.html)
- T-64B: [Gary's Guide T-64](https://www.inetres.com/gp/military/cv/tank/T-64.html)
- T-72: [Weapon Systems T-72](https://old.weaponsystems.net/weaponsystem/CC05%20-%20T-72.html) · [Steel Beasts T-72B](https://www.steelbeasts.com/sbwiki/index.php/T-72B)
- T-80B/U: [Gary's Guide T-80](https://inetres.com/gp/military/cv/tank/T-80.html) · [Weapon Systems T-80](https://old.weaponsystems.net/weaponsystem/CC05%20-%20T-80.html)
- T-55A: [Weapon Systems T-55](https://old.weaponsystems.net/weaponsystem/CC05%20-%20T-55.html)

`*` 기존 32종 집계 외 추가 편성.

**분리 후보 메모:** 같은 계열 안에서도 포탑 형상이 달라지는 형식은 측정 후 차이가 크면 행을 나눈다. 후보: Leopard 1A5(증가장갑 포탑), M1A1 계열(IPM1 이후 포탑 길이), T-72B(포탑 전면 확대), T-55AM2/AM2B(BDD 증가장갑), ERA 장착형(블록 두께). 차이가 작으면 계열값을 공유한다.

### 출처 — 후속·현대 공개 제원
- M1A2/M1A2C: [FAS 업그레이드 제원표](https://man.fas.org/dod-101/sys/land/wsh/22.pdf) · [Defense Advancement SEPv3](https://www.defenseadvancement.com/projects/abrams-m1a2-sepv3-main-battle-tank/)
- Leopard 2A8: [Army Recognition 2A8](https://armyrecognition.com/news/army-news/2025/germany-unveils-new-leopard-2a8-tank-with-advanced-protection-against-anti-tank-missiles-and-drones) · [Army Technology 2A8](https://www.army-technology.com/?p=324463)
- T-90M: [GlobalSecurity T-90](https://www.globalsecurity.org/military/world/russia/t-90-specs.htm) · [FAIR T-90M](https://www.fair.org.ua/en/?p=25498)
- T-14: [ESD T-14 제원](https://euro-sd.com/2020/12/articles/exclusive/20197/t-14-armata-series-delivery/) · [Army Recognition T-14 추정](https://www.armyrecognition.com/xd88)

## 미정

- 계열 비율 3종(대표 모델 측정)과 †·‡·§ 차량의 포탑 지붕 높이
- T-80 대표 형식(B 또는 U)과 반대 형식 보정값, T-72B·Leopard 2A8 등 보정 후보의 실제 보정 여부
- 측면·사선 방위에서 쓸 투영 방식(박스 두 개의 방위별 투영 폭)
- ERA·사이드스커트·증가장갑이 실루엣을 바꾸는 경우의 반영 여부
- 조준점 규칙과 σ 산출식([명중 모델](../../systems/combat/TWO_STAGE_HIT.md) 소관)
