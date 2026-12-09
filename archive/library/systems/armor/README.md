# 장갑·ERA·증가장갑 판정 체계

| 계층 | 문서 | 게임 상태 |
|---|---|---|
| 7구역·Kontakt ERA | [피복률 소모](SEVEN_ZONE_AND_KONTAKT_ERA.md) | K1 +5(+380), K5 **+120(+460)** 전 피복 부위 통일; **소모량 AP 8/15, HEAT 20/25, HE·HEP 35/35%p**(K1/K5 순) |
| **Relikt (렐릭트)** | [ERA 추가 방호력 규격](ANTI_ERA.md) | **KE +240/CE +560** 공통 확정, A2 18.6%·A3 47.6%; [T-90M(2026)](../../vehicles/tanks/modern/T-90M_2026.md) 장착·부위별 피복률·**소모량 12/25/32%p**(AP/HEAT/HE) 및 측면 이중층 **안 +200(+560)·밖 +20(+460) = +220(+1020)**(바깥층만 Anti-ERA) 확정, 타 차량·일반 규칙·나머지 탄종 대응 미정 |
| **차체 전면 띠 구역** | [경사판·상부·하부 장갑](HULL_FRONT_BANDS.md) | **2026-12-10 사용자 확정**: 계열별 2~3분할, 경사판 고유 도탄 에이브럼스 85%·레오파르트 2 75%(HEAT +7%p), 치프틴 스틸브루 포탑링 띠 415(415), 2A8 경사판 증가장갑 +300(460)·HP 550. ERA·BDD·D-Tech·T-14 증가장갑은 상부(BV 하부 20%, T-14 하부 Malakhit 35%). 코드 미구현 |
| BDD·D-Tech | [독립 장갑 HP](NON_EXPLOSIVE_ADDON_ARMOR.md) | 고정 피복률, 잔존 하한 25/40% |
| Stillbrew | [게임 내구도 프로필](NON_EXPLOSIVE_ADDON_ARMOR.md#stillbrew--chieftain-mk10mk11-게임-프로필) · [영국 차량 정본](../../vehicles/tanks/1989/UK.md) | Mk.10/11, 차체 650 HP·포탑 공유 1,000 HP, 하한 35%, 고정 피복률 |
| 현대 2A8 모듈러 | [장갑 HP와 하한](LEOPARD_2A8_MODULAR_ARMOR.md) | 5부위 독립 HP, 하한 42.5% |
| **M1A2C TUSK I/II** | [ARAT-1/ARAT-2 ERA 규칙](ARAT_TUSK_I_II.md) | 교체형 ERA, 차체 피복 85%·TUSK II 포탑 65%, 포탑 별도 소모·AP 비피복 손실 0, 탠덤의 Anti-ERA 대응력은 ARAT-2에만 적용 |
| **T-14M Malakhit + 증가장갑** | [이중 ERA 및 명중 계층별 손실 규칙](T14M_MALAKHIT_ERA.md) | 일반 +275(+630), 차체 측면 이중층 **안 +240(+630)·밖 +20(+580) = +260(+1210)**(바깥층만 Anti-ERA), **단층 10/18/28·이중 12/22/30%p**(AP/HEAT/HE), **AP ERA 비명중 소모 0**; 증가장갑 있는 기본장갑 피격 **ERA 소모 25%**, 증가장갑 없는 기본장갑 피격 **50%** |
| Anti-ERA | [탄종별 대응 단계·확정 감쇄율](ANTI_ERA.md) | M829A1 0%; A2 K5 38.5%/Relikt 18.6%; A3 K5 74.8%/Relikt 47.6%; A4 포함 각 탄종의 확정 감쇄율은 [Anti-ERA 정본](ANTI_ERA.md) 참조 |
| **다층 ERA 공통** | [Anti-ERA 최외곽 감쇄 규칙](ANTI_ERA.md) | **2겹 이상은 바깥층에만 Anti-ERA 적용**; TUSK II·Relikt·Malakhit에 공통 적용, 내부층 정상 계산 |
| APS | [Trophy HV](../aps/TROPHY_HV.md) | 좌우 별도 요격탄·대기시간; [Arena-M](../aps/ARENA_M_T90M.md) T-90M(4×3발·140ms·0.25초), [Afghanit](../aps/AFGHANIT_T14M.md) T-14M(90ms·0.2초) |

**게임 설계값이며 실제 장갑 시험치가 아니다.** [정식 정본 책임 규칙](../../CANONICAL_RULES.md)을 따르며, 실제 코드 적용은 별도 상태다.

- **2026-12-09 게임 데이터 개정:** T-90M 측면 Relikt와 T-14M 차체 측면 Malakhit의 내·외층 KE(CE) 설정값을 서로 교환. 두 층의 총 추가 방호값 및 기존 피복·소모·단층 설정은 유지. 이전 층별 수치를 전제로 한 중복 계산 예시는 제거하고 담당 정본을 참조한다. 실행 코드 변경 없음.
