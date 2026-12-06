# 모듈 일시 성능 저하·승무원 경중상·탄약고 사고

> **게임 설계 정본.** 확정 규칙·검토 중인 설계·차량별 시험값·미정 조건을 구분한다.

**참고 원문:** [모듈·승무원·탄약고 설계](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/archive/combat/TEMPORARY_MODULE_CREW_AMMO_DESIGN_UPDATE_2026-11-12.md) · [관통·모듈 설계](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/archive/combat/PENETRATION_DAMAGE_AND_VEHICLE_HP_CONCEPT_2026-11-07.md). **영구 모듈 손상/파괴는 도입하지 않는다. WIP18/20 시험값은 M1A2_1998 전용**이며 다른 차량에 자동 상속하지 않는다.

> **WIP18 시험 구현:** 승무원 경·중상과 능률 저하, 무기·탄종·피격 7구역별 발생률/대상 분포를 포함한다([WIP18](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/docs/tasks/TACTICAL_WIP18_HIT_REACTIONS_AND_CREW_INJURIES.md)). 구체 확률·계수·전투 중 부상 유지 정책은 초기 시험값이며 일반 화재·치료/교체는 해당 범위 밖이다. [구현 참고](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/docs/reviews/WIP18_MERGE_REVIEW_2026-11-13.md).
>
> **차량별 설정:** WIP18 시험표·대상 분포·승무원 구성·능률/수명/회복 계수는 피격 차량 `M1A2_1998`의 전용 프로파일에 둔다. 공통 처리 코드만 공유하고 다른 차종에 수치나 4인 구성을 자동 상속하지 않는다. 같은 M829A2가 다른 차량을 맞혔다고 M1A2의 반응표를 쓰지 않는다. 다른 차종은 별도 검토·명시 설정 전까지 WIP18 신규 기능을 적용하지 않는다.

## 1. 모듈 피해 방향 — 확정

- **모듈의 영구적인 손상 또는 파괴는 도입하지 않는다.**
- 피격에 따른 모듈 영향은 **일시적인 성능 저하** 중심으로 설계한다.
- 이유: 세부 고장과 영구 파괴를 지속 관리하는 방식보다 RTS 게임성에 적합한 구조를 지향한다.
- 차량 전체 HP, 일반 차량 격파, 관통·피해 판정 및 잔해 규칙은 별도 공통 규칙을 따른다.
- WIP15에서 이미 구현된 관측·사통 일시 이상은 기존 구현이며, 이 문서의 범용 모듈 상태 체계 전체가 구현됐다는 뜻이 아니다.

### 일시 상태 회복

- 현장 수리·보급 수리와 일시 상태 회복의 연결 여부 및 조건은 미정이다.

## 2. 승무원 상태 — 범용 설계 검토 중

- 승무원 피해를 **경상 / 중상** 정도로 단순화하고, 단계에 따른 **능률 저하**를 만드는 구상을 검토한다.
- 상해별 능률 차이, 누적/중첩 여부, 부상 지속 시간, 회복·보급·승무원 교체 방식은 아직 미정.
- 승무원 사망·영구 이탈·충원 규칙은 미확정이다.

## 3. 탄약고 예외 — 범용 설계 검토 중

> **WIP20 시험 구현:** M1A2_1998 전용 탄약 일부 소실·격리 화재/8초 안전 대응·치명 사고, 실제 저장/예약/약실 소유권, 피격 반응·AI·공개 정보 경계를 연결한다. 확률·가상 구획 매핑·시간은 초기 시험값이다. 일반 엔진 화재·영구 모듈 파괴·승무원 사망/치료·다른 차종 확장은 해당 시험 범위에 포함하지 않는다. [구현 참고](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/docs/reviews/WIP20_MERGE_REVIEW_2026-11-14.md).

> **시험 조건:** [WIP20 설계](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/docs/tasks/TACTICAL_WIP20_M1A2_AMMUNITION_INCIDENTS.md)는 관통 피격·실제 잔탄·차량별 구획 위험/격리 설정에 따라 탄약 소실 / 격리 화재와 일시 사격 중단 / 치명 사고를 구분한다. 실제 차량의 생존율이나 모든 차량 공통 즉시 격파 확률을 뜻하지 않는다.

- **탄약고의 형태/구조에 따라 피격 시 '즉사'가 일어날 수도 있는 예외**를 구상한다.
- 일반 모듈의 영구 손상·파괴 금지와 별도의 **탄약고 특수 사건**으로 분리해서 검토한다.
- 탄약고 형태별 구분, 유폭 또는 즉시 격파 판정, 차량/승무원 피해에 미치는 정확한 효과, 발생 조건과 확률은 아직 미정이다.
- 특정 차종이나 배치 방식이 즉시 격파된다고 단정하지 않으며 보편적 확률도 정하지 않는다.

## 4. 미정 사항

1. 모듈별 일시 성능 저하의 세기·지속·회복 방식 및 상태 중복 규칙
2. 승무원 경상/중상 피해량과 역할별 능률 하락
3. 탄약고 구조별 특수 판정 조건과 확률·차량 즉시 격파 처리 방식
4. 게임 UI 알림·보급/정비와의 연계, 구현 단계·테스트

참고 원문: [관통·피해 설계](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/archive/combat/PENETRATION_DAMAGE_AND_VEHICLE_HP_CONCEPT_2026-11-07.md) · [진행 관리 메모](https://github.com/0-FLANDRE-0/Tactical_Project/blob/main/archive/NEXT_STEPS_2026-11-07.md).

