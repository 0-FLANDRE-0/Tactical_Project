# TACTICAL v0.4 WIP23 — T-80U(1989) 정지 사격·3BM42·6초 자동장전

> **프로젝트 목적 / Project purpose:** TACTICAL은 1989년 냉전 대체역사를 배경으로 하는 개인용 RTS/전술 게임 개발·테스트 프로젝트다. 현재 상업용 게임 출시가 목표가 아니라 개인 학습, 게임 시스템 실험 및 프로토타입 검증이 목적이다. WARNO, Wargame: Red Dragon, Armored Brigade II, Combat Mission 등의 게임에서 장르적 영감을 받으며, 실제 군사 작전·무기 공학·실전 훈련을 위한 도구가 아니다. 확률 기반 명중, 차량 HP, 7구역 장갑 등은 추상화된 게임 규칙이며 실제 장비 성능을 보증하지 않는다.
>
> TACTICAL is a personal, experimental real-time tactical strategy video game project for learning, prototyping and gameplay testing, not currently intended for commercial release. Its alternate-history setting and equipment data serve fictional gameplay; it is not intended for real-world military operations, weapons engineering or operational training.
>
> 개발자 및 AI 코딩 도구 공통 작업 지침: [AGENTS.md](AGENTS.md). 현행 게임 설계 정본: [archive/library/CANONICAL_RULES.md](archive/library/CANONICAL_RULES.md).

WIP23은 기존 `T80U_1989`의 WIP21 방호와 WIP22 관측을 유지하면서 2A46M-1·3BM42, 공통 조준/비행/피해 경로와 6.00초 자동장전을 연결한다. `T-80U 정지 교전시험`에서 전차장/포수 자체 관측→확보→실제 포탑 정렬→조준→발사선 확인→포구 발사→착탄→자동장전을 고정 0.05초 틱으로 실행한다. T-80U의 차체와 방위는 고정되고 TacticalAI는 생성하지 않는다.

- 권장 다운로드: [실행 HTML ZIP](https://raw.githubusercontent.com/0-FLANDRE-0/Tactical_Project/refs/heads/main/Tactical_v0.4_WIP23.zip). 압축을 풀면 `Tactical_v0.4_WIP23.html` 한 파일이 나온다.
- 현재 실행 파일: [Tactical_v0.4_WIP23.html](Tactical_v0.4_WIP23.html), 같은 바이트의 [dist/index.html](dist/index.html).
- [독립 병합 검토](docs/reviews/WIP23_MERGE_REVIEW_2026-11-19.md) · [WIP23 구현](docs/T80U_FIRE_AND_AUTOLOADER_WIP23.md) · [릴리스·검증](TACTICAL_RELEASE_WIP23.md) · [체크섬](SHA256SUMS_WIP23.txt) · [작업 목차](docs/tasks/README.md).
- T-80U 기동·순찰/교전 AI, 혼합 45발 프리셋, 장전장치/승무원/모듈/탄약고 피해와 ERA 소모·폭발은 이번 범위가 아니다.

관측·인계·선회와 격파 자세 보존의 독립 재검증은 [WIP22 병합 검토](docs/reviews/WIP22_MERGE_REVIEW_2026-11-15.md)에 기록했다.

## T-80U(1989) 정지 교전시험

우측 시나리오 선택에서 `T-80U 정지 교전시험`을 고른다. M1A2(1998)과 T-80U가 정지 상태에서 기존 관측·사격 조건으로 상호 교전한다. T-80U는 장전된 3BM42 1발과 즉응 저장 12발로 시작하며, 실제 발사 뒤 다음 탄을 정확히 6초 동안 자동장전한다. 3BM42의 기본 피해 370 HP와 10m/2km 관통 표, 125mm APFSDS 피해 곡선은 게임 시험값이다. M1A2 정면 비관통은 정상 결과이며 측면 fixture에서 공통 피해 경로의 관통을 별도로 검증했다.

## T-80U(1989) 관측시험

우측 시나리오 선택에서 `T-80U 관측시험`을 고른다. 아군 M1A2(1998)은 최초 `보류`로 시작하고 이동과 기존 자동/보류 전환을 그대로 사용한다. 적 T-80U는 체위치·차체 방위를 고정하고, 90° 전차장 시야와 30° 포수 시야를 실제 큐폴라·포탑 방위에 붙여 탐색·인계·추적한다. 포탑 24°/s·큐폴라 40°/s는 인용한 2차 자료에서 채택한 상한이고, 거리·FOV·탐색 주기·절차 시간은 조정 가능한 게임 시험값이다.

## T-80U(1989) 방호시험과 외형

우측 명령 영역의 시나리오 선택에서 `T-80U 방호시험`을 고른다. 아군 M1A2(1998) 한 대와 전면·측면·후면 자세의 고정 T-80U 표적 세 대가 배치된다. T-80U는 피격·HP 감소·격파·잔해·충돌에 참여하지만 차량별 마스크로 자체 관측·인계를 끄며, 이동·AI·발사도 없다. 미식별 때는 실제 외곽 실루엣만, 식별 뒤에는 수정 도안을 표시하며 기억과 잔해도 마지막 관측 자세와 차종 도안을 유지한다.

[단독 미리보기 ZIP](https://raw.githubusercontent.com/0-FLANDRE-0/Tactical_Project/refs/heads/main/T80U_TopView.zip)은 기존대로 보존한다. 수정 2판 도안의 차체·포탑·전차장 큐폴라/관측경·NSVT 회전과 원본 대조를 확인할 수 있다. 게임 어댑터는 이 도안을 다시 그리지 않고 라디안 월드 절대각을 원본의 도 단위 부모 상대각으로 변환한다. [모델·자료·검증 설명](docs/T80U_ART_STUDY.md).

독립 재검증 결과와 게임 내 도안 캡처는 [WIP21 병합 검토](docs/reviews/WIP21_MERGE_REVIEW_2026-11-15.md)에 기록했다.

## 실행과 조작

[실행 HTML ZIP](https://raw.githubusercontent.com/0-FLANDRE-0/Tactical_Project/refs/heads/main/Tactical_v0.4_WIP23.zip)을 내려받아 압축을 푼 뒤 `Tactical_v0.4_WIP23.html`을 브라우저에서 연다. GitHub에서 HTML을 바로 열면 소스가 표시될 수 있다. 고도·지표·도로·건물·수목·벡터 등고선·지형 해석선·길찾기 캐시가 모두 포함된 단일 파일이며, 실행 중 인터넷이나 외부 라이브러리를 요구하지 않는다. 모바일은 가로 화면에서만 게임 입력을 받는다. 세로로 돌리면 자동 일시정지하고, 가로로 돌아올 때 진입 전 재생/일시정지 상태를 복원한다.

- 전차 탭: 선택. 우측 선택 차량 메뉴로도 생존 아군을 명시적으로 고를 수 있다.
- 지면 탭: 이동 지점 지정. 후진 버튼을 선택한 뒤 지점을 누르면 후진한다.
- 정지: 경로 취소 후 감속한다.
- 시야 버튼 홀드 또는 V 키 홀드: 선택 전차의 가시·차폐 영역을 표시한다.
- 우측 상단 명령 영역의 `지형`: 일반 지도와 지형 강조를 전환한다. 강조 모드의 황갈색 실선은 능선, 청회색 파선은 골짜기이며 골짜기가 항상 물길이라는 뜻은 아니다. `등고선`은 별도 버튼으로 독립 전환한다.
- 드래그: 지도 이동. 핀치·휠: 확대/축소. 우측 맞춤 버튼: 현재 내장 지도 전체 보기.
- 관측 표적 탭: 미식별 실루엣은 일반 정보만, 식별한 현재 접촉은 차종·부위 관측 비율을 표시한다. 흐린 잔상은 마지막 관측 위치다.
- 우측 **경계** 버튼 → 전차장/포수 선택 → 방향 지정(L) → 지도 탭. 이동 중에도 지정 월드 지점을 바라본다. 기본 유지 시간은 해제까지이며 추가 옵션에서 5/10/30초를 고를 수 있다. 자동 경계 복귀로 해당 장비의 지점 명령만 해제한다. Esc·팝업 닫기·선택 변경은 완료하지 않은 입력만 취소한다.
- 표적 패널의 포수 직접 지정과 인계 취소를 사용할 수 있다. 지정한 표적은 현재 임무보다 우선하며 `auto`에서는 별도 G 입력 없이 확보·조준 후 사격한다. 지정 전달과 포수 확보는 별도 상태다.
- 정상 시나리오의 적은 실제 경로로 이동·순찰한다. 자체 현재 관측·식별·사거리 안 접촉만 점수화해 실제 포수 표적과 공유한다. 한 차량은 접촉 중 이동을 유지하고, 다른 차량은 정차 교전 후 상실 유예·관측 대기를 거쳐 같은 임무·경유점으로 한 번 복귀한다. 같은 발사선 차폐는 2초 간격으로 제한해 재확인하고 4초 종료 대기를 초기화하지 않는다. 종료된 차폐 기록도 사수가 발사선 방향으로 충분히 이동하거나 지면 고도가 바뀌면 기존 사격선 검사로 제한 재확인하며, 차폐가 실제로 풀리면 자동 교전을 복구한다. 사거리 밖 수동 지정은 명령을 보존하지만 자동 교전 정차를 계속 유지하지 않는다. 적의 점수·임무·예정 경로·AI 상태는 아군 UI에 공개하지 않는다.
- 실행 시 양측 차량은 **자동 사격**이다. 자체 확보·조준·발사선 조건이 맞으면 버튼 입력 없이 단발을 반복한다. 우측 명령 영역의 `자동` 버튼으로 `보류`를 전환할 수 있다. 보류는 관측·인계·조준을 유지하며 **발사 버튼 또는 G**의 수동 단발을 허용한다. 탄종 메뉴는 현재 장전탄을 강제 배출하지 않고 다음 준비·장전 탄종만 바꾼다. 선택 탄종이 실제로 없으면 다른 탄으로 조용히 대체하지 않는다.
- 황백색 포구 섬광·짧은 예광·회갈색 탄착 먼지·충돌 불꽃을 표시한다. 미관측 적의 사격도 효과 위치와 방향은 보이지만 적 차량 정보나 현재 위치 추적을 새로 공개하지 않는다. 도탄 탄광은 표시 전용이다.
- 확인된 잔해는 전투 종료까지 팀별로 계속 표시되고 통행을 막지만, 지도·명단·직접 API에서 선택하거나 표적으로 지정할 수 없다. 미관측 격파는 나중에 실제 관측·식별하기 전까지 공개되지 않는다.
- Space: 일시정지. R: 후진 모드. X: 정지. F: 전체화면. Home: 전체 지도.
- 전체화면 요청이 거절되거나 지원되지 않으면 지도 집중 모드로 전환한다.
- 시나리오: `기본 전투`, `T-80U 방호시험`, `T-80U 관측시험`, `T-80U 정지 교전시험`을 선택한다. 전환과 초기화는 선택·접촉·인계·Worker 응답·비행체·효과·HP·탄약·장전·센서 선회 위상을 새 시나리오로 함께 초기화한다.

## 실제 자료와 게임 편집

| 항목 | 적용 내용 |
|---|---|
| 위치 | 독일 헤센주 라스도르프 서부와 마을 일대 |
| 좌표계·정확한 범위 | EPSG:25832, E 560500~564500 / N 5616500~5620500 |
| 크기 | 4000×4000m. 임의 위경도 사각형의 대략적인 크기가 아닌 투영 좌표상 4km 정사각형 |
| 원본 고도 | HVBG DGM1 공식 WCS에서 잘라 받은 1m 지면 고도 GeoTIFF |
| 게임용 고도 | 2m 간격, 2000×2000개 셀 중심 표본. 실제 높이 단위 유지 |
| 미세 지형 정리 | 약 2m 규모의 5탭 필터. 표본 변화는 ±0.5m로 제한, 평균 절대 변화 약 0.022m |
| 높이 저장 | 0.1m 단위 양자화와 행별 차분 부호화. 양자화 오차 최대 약 0.05m |
| 등고선 | 게임용 고도에서 직접 생성. 10m 간격, 50m마다 강조. 지도 이미지에 포함된 선을 가져오지 않음 |
| 도로 | OSM에서 가져온 도로·농로·보행로 등 522개 잘린 선 객체. 실제 중심선 연결 유지 |
| 건물 | 가져온 1,039개 중 375개 선별. 유지한 건물의 위치·외곽선은 실제 자료를 따름 |
| 숲 | 실제 숲 경계 34개. 내부 나무 4,023개의 위치와 크기는 고정 합성 |
| 수계 | 실제 면 수역 및 94개 수로 선 객체. 수심 자료는 사용하지 않음 |

건물·도로의 실제 높이/폭 태그가 없는 경우에는 종류에 따른 게임용 추정값을 사용했다. 작은 차고·창고·부속시설과 일부 주거 건물을 생략해 밀도를 낮췄다. 건물 외곽선을 옮기거나 전체 지형을 좌우 대칭으로 바꾸지 않았다.

작은 실개천은 감속해서 통과하며, 면 수역은 통행을 차단한다. 이는 게임 규칙이며 실제 도하 가능성이나 수심의 재현을 뜻하지 않는다. 나무는 숲의 시각적 표현이며 개별 줄기 충돌은 아직 계산하지 않는다. 숲은 밀도 기반으로 시야를 감쇠하고 이동 비용을 늘린다.

## 공통 판정 기준

게임용 고도와 선별한 구조물이 하나의 전장 데이터에 들어 있다. 화면·이동·관측은 이 고정 데이터를 공유한다. 이동은 연속 좌표이며 내부 길찾기만 16m 격자를 사용한다.

- 높이 조회: 공통 2m 높이장 보간.
- 지표 분류: 같은 벡터에서 생성한 4m 지표 아틀라스.
- 길찾기: 16m A*와 고정 연결 캐시. 실제 차량 반경과 건물 외곽선으로 연결 구간을 미리 검사한다.
- 경로 정리: 지형 비용을 고려해 경로를 줄이고 실제 충돌 조회로 재확인한다.
- 이동: 부호 있는 실제 종방향 속도, 전후진 interlock, 질량·출력 기반 구동, 4단 전진/2단 후진 자동변속, 속도별 조향과 지표/경사별 목표 속도. 정지·도착·충돌 대기를 구분한다. 양 팀이 같은 적분기를 사용한다.
- 적 AI: 물리 path/goal 밖에 이동·순찰 임무를 보존하고 0.75초 분산 판단으로 자체 접촉을 선택한다. 자동 표적은 2.25초 유지하며 0.20 초과 우위가 2회 이어질 때 전환한다. 이동 유지/정차 교전/재개를 연결하고, 틱당 경로 요청 2건과 실패 재시도 2초를 유지한다.
- 발사 이동 조건: M1A2 시험 프로파일은 기동간 사격을 허용하며 기존 이동 오차를 쓴다. 정차 필수 프로파일은 실제 종방향 속도 0.10m/s 이하를 0.35초 유지해야 하며 발사 직전에 다시 검사한다.
- 관측: 지형·건물·숲 차폐. 차량 부위 관측은 2m 간격의 경로 표본과 실제 건물 외곽선을 사용한다.
- 홀드 표시: 지면 위 1.5m 표적 기준. 720개 기본 방위와 건물 윤곽 방향의 추가 가시선(총 최대 1,980개)을 따라 2m 간격으로 지형·지붕 수평선을 계산한다. 숲은 시선 높이에 따른 광학 깊이로 누적한다. 4m 거리 표본 사이의 가시 경계를 보간·연결해 벡터 폐곡선으로 표시한다. 25m 표시 격자는 제거했다.
- 능선이나 건물 바로 뒤가 가려져도, 더 먼 높은 지형이 다시 보이면 별도의 가시 영역으로 남는다. 숲 위를 지나는 시선도 구분한다.
- 시야 영역은 화면용 근사치다. 차체·포탑 노출 판정은 기존의 개별 가시선을 계속 사용한다. 경계나 얇은 구조물 부근은 두 판정의 표본 차이가 남을 수 있다.
- 차체·포탑: 각각 6개/3개 높이 표본. 관측 비율과 단발의 게임 노출 가중치에 사용한다.

길찾기 캐시는 전장 revision hash와 차량 반경·경사 한계·격자 규격 계약에 묶인다. 지도나 계약이 달라지면 다시 제작해야 한다. 고정 지도에서 매 실행마다 전체 연결을 재계산하는 비용을 없앴다.

## M1A2 제원과 상부 도안

활성 시험 구성은 양측 모두 M1A2 (1998)이며, 기존 기본형 `M1A2` 프로파일은 WIP10 역사 검사 호환용으로 남겼다. 새로 정하지 않은 치수·기동·센서·도안은 기존 게임 설정을 이어 쓰며 1998년형의 새 실측값으로 취급하지 않는다. 상세 데이터는 `data/vehicles/M1A2_1998.json`과 `data/ammunition/M829A2.json`, `M829A1.json`, `M830.json`에 있다.

- 42발은 장전 M829A2 1발, 즉응탄 A2/A1/M830 7/4/6, 준즉응탄 8/6/4, 예비탄 2/2/2로 시작한다. 자동 다음 탄은 A2→A1→M830, 공급 위치는 즉응→준즉응→예비 순이다.
- 준즉응/예비탄은 장전 전에 3/10초 준비하고 이후 기존 5.98초 장전을 수행한다. 장전수 부상은 각 작업 효율에 한 번 적용하며 기존 장전 상한 14초는 유지한다.
- 마지막 1발이 준비·장전 작업에 예약된 뒤 다음 선호 탄종을 바꿔도 예약 탄종·진행률과 교전 가능한 장전 대기를 유지한다. 실제 0발 또는 유효한 장전 작업 없이 수동 선택탄만 없는 상태와 구분한다.
- 정지 속도 0.10m/s 이하, 실제 발사/피격 뒤 10초, 자체 현재 위협 없음 조건에서 즉응탄 목표 7/4/6까지 준즉응 4초·예비 8초로 한 발씩 보충한다. 수동 다음 탄종의 부족분을 먼저 고르고 이후 A2→A1→M830 순으로 보충하며, 이미 예약한 탄은 선호 변경으로 바뀌지 않는다. 자체 관측으로 확인된 잔해는 위협에서 제외하지만 정상 적 접촉은 계속 보충을 막는다.
- M829A2 기존 표는 유지한다. M829A1은 KE·1575m/s·기본 피해 380, M830은 CE·1140m/s·기본 피해 435이며 M830 관통 피해 배율은 1, 비관통/도탄/장갑차 폭발 피해는 0이다. 모두 게임 시험 데이터다.

- 포 전방 전장 9.8298m, 차체 7.9248×3.6576m, 포탑 지붕 2.3749m. 차체 길이는 M1 계열 도면의 근사값이다.
- 도로 67.6km/h, 야지 48.3km/h 상한. 후진 40.2km/h는 같은 계열·SEP 교범에서 가져온 가정이다. 실제 속도는 지표·경사·선회·감속에 따라 달라진다.
- 평지에서 0→20mph(32.2km/h) 7.2초 끝점을 맞춘 경량 구동 모델이다. 질량·출력이 가속 계산에 들어가며 자동변속 범위가 구동력에 영향을 준다. 전체 실차 곡선이나 정밀 구동계 물리를 주장하지 않는다.
- 관측점은 사용자가 지정한 **전차장 CITV 수준, 지면 위 2.65m**다. 광학축 높이는 공개 실측치를 확인하지 못해 외형 근사로 분류했다. 포수 조준경 시점으로 바꾸지 않는다.
- 관측은 주변 **200m/360°(실루엣까지만)**, 전차장 **2500m/90°**, 포수 **2000m/30°**다. 실제 선회는 전차장 50°/s, 포탑 40°/s이며 프로파일 게임 설정이다. 4km는 표시용 기하 조회 상한, 3km는 주포 참고 메타데이터이고 이번 시험 사격은 2km 한도다.
- 이동은 60% 종방향·40% 횡방향 경사를 구분한다. 60도/40도가 아니다. 차체 여유 반경 4.62m에 맞춰 길찾기 캐시를 다시 제작했다.
- 상부 외형은 미 육군 DVIDS 3055956 사진으로 장비 배치를 확인하고, USMC의 M1A1 공통 차체·포탑 도면과 동일 축척으로 비교했다. M1A1 도면을 M1A2의 정확한 세부 도면으로 취급하지 않는다.
- WIP05: 상부 외곽을 USMC A-3 평면도에 동일 축척으로 겹쳐 다시 그렸다. 포탑 전면은 포방패 옆이 거의 횡방향인 뭉툭한 면과 짧은 사선 측면으로 바꿨고(이전의 뾰족한 화살촉형 제거), 도면대로 좌측(장전수) 측면 사선이 우측보다 길다. 포탑 본체 길이 4.75m, 수납함 포함 폭 3.28m, 뒤 바스켓 포함 약 5.30m는 **외형 근사값**이다.
- WIP08A: 제공 HTML의 M1A2 형상·장비 배치로 갱신했다. 링 회전축은 차체 전방 0.66m, 도안 원점은 0.15m로 구분한다. 측면/후방 선회 중에도 포구와 발사 표시가 일치한다.
- WIP05: M256 포신에 열차폐 고정 링·배연기·포구 칼라·포구 기준 센서를 도면 위치대로 넣었다. 포구 위치는 공개 전장 9.8298m를 유지한다.
- 상부 궤도 주행부는 사이드스커트·펜더 아래에 모두 숨겼다. 전방 펜더 수납함, 좌측 터빈 흡기 그릴, 엔진 데크 흡기 그릴(사진 기준, 포탑 선회 시 노출), 후방 배기 그릴, 견인 고리, 버슬 랙, 해치·CITV·GPS·기관총·연막탄 발사기·패널·고정구를 벡터로 분리했다. CROWS/TUSK는 기본형에 추가하지 않았다.
- 차체와 포탑을 서로 독립된 변환으로 그린다. 장비 배치와 세부 체결구는 사진을 참고한 표현이며 장갑·충돌·피해 모델은 아니다.
- 최대 확대는 **32px/m**다. 차체는 월드 단위, 이름·선택 링·24px 여유 선택은 화면 단위다. 확대해서 차체 중심에서 24px보다 먼 부분을 눌러도 차체 내부라면 선택된다.
- 벡터 지도는 현재 화면 해상도에 맞춰 다시 그린다. 긴 시야 계산은 내장 Worker에서 처리하고, 지원하지 않는 환경에서는 같은 계산을 본문에서 실행한다. 빠른 전차 선택·초기화 후 이전 계산 결과가 새 전차의 시야를 덮지 않도록 했다.

단독 도안은 `data/vehicles/M1A2_top_view.svg`, 비교 화면은 `dist/qa/M1A2_comparison.html`이다. 비교 화면은 공통 차체 도면과 게임 도안을 같은 차체 길이·폭으로 정렬하고 1m 기준선을 표시한다. 실제 M1A2 사진도 함께 확인할 수 있다. 미 육군·해병대 사진/도면은 출처를 기록했으며, 실행 HTML에 원본 사진을 넣지는 않는다.

## 파일 구조

| 경로 | 내용 |
|---|---|
| `Tactical_v0.4_WIP23.html`, `dist/index.html` | 동일한 현재 버전의 단일 실행 HTML |
| `src/map-spec.js`, `scripts/map_spec.py` | 할당 전 지도 규격·파생자료 계약 검증 |
| `data/map-build-rasdorf-4km.json` | 기본 실측 지도 생성 입력·출력 설정 |
| `tests/fixtures/sim-core-WIP11D.js`, `tests/helpers/los-wip11d-reference.cjs` | 빌드에 포함되지 않는 해시 고정 WIP11D 비교 코어와 로더 |
| `tests/los-shared-path.test.cjs` | 같은 경로의 다중 높이·캐시·합성 차폐 정확성 대조 |
| `scripts/benchmark_los_shared_compare.cjs`, `benchmark_los_scenes.cjs`, `benchmark_los_browser.cjs` | 분리 프로세스 기본/고정 장면/실제 Chromium LOS 성능 비교 |
| `src/page.html`, `styles.css`, `app.js`, `sim-core.js` | UI·표시·입력·독립 시뮬레이션 코어 |
| `src/mobility.js` | 방향 interlock·자동변속·질량/출력 구동·제동·속도별 조향의 순수 고정 틱 모듈 |
| `src/tactical-ai.js` | 비공개 이동·순찰 임무, 자체 관측 표적 점수·유지/전환, 교전 이동 정책, 저주기 결정·경로 요청 예산 |
| `src/observation.js` | 차량별 관측·명령·접촉·식별 지식·인계와 팀 공개 사본 |
| `src/vehicle-profiles.js` | 능력별 검증 차량 레지스트리·M1A2 운용 프로파일·T-80U 관측/피격 프로파일 |
| `src/art/t80u-topview.js`, `src/t80u-art-adapter.js` | 수정 T-80U 벡터 도안과 게임 좌표/상대각 어댑터 |
| `src/vehicle-geometry.js` | 차체 고정 링·포탑 로컬 점·실제 포구의 공통 2D 변환 |
| `src/fire-control.js` | 자체 확보·조준·예측 발사·탄종/구획별 준비·장전·보충·착탄 시점 확률·지형/건물 탄착 |
| `src/combat-state.js` | M829A2/A1/M830 독립 게임 표·KE/CE·고각 보간·도탄/관통/피해·착탄 ID별 HP/격파 상태 전이 |
| `src/effects.js`, `assets/effects/` | 표시 전용 파티클 렌더러와 자체 제작 투명 RGBA atlas·제작 기록 |
| `src/m1a2-art.js` | 독립 차체·포탑 벡터 도안과 SVG 내보내기 |
| `src/visibility-client.js` | 내장 시야 Worker와 오류 시 동일 계산 대체 실행 |
| `data/vehicles/`, `data/ammunition/` | 적용 차량·탄약 게임 데이터, 필드별 근거·외형 SVG·참고 자료 |
| `scripts/export_vehicle_profile.cjs`, `scripts/build_vehicle_review.py` | 제원·도안 내보내기와 동일 축척 비교 화면 제작 |
| `src/map-renderer.js` | 고정 고도 팔레트·다방향 음영·등고선·능선/골짜기 벡터 렌더러와 표시 캐시 |
| `data/terrain-readability.json`, `src/terrain-data.js` | 지도 해시에 묶인 표시 전용 능선·골짜기 파생 데이터와 HTML 내장본 |
| `scripts/build_terrain_readability.py` | 2m 게임 높이장에서 20m 분석 축척의 능선·골짜기 벡터 재생성 |
| `src/visibility.js` | 지형·건물·수관에 대한 방사형 가시선 계산과 벡터 경계 연결 |
| `data/contours.json`, `src/contour-data.js` | 게임 높이장에서 생성한 동일 벡터 등고선 |
| `src/battlefield-data.js` | HTML에 삽입하는 고정 전장 데이터 |
| `data/rasdorf_4km.json` | 같은 전장의 독립 JSON. 고도·지표·벡터·수목·길찾기 캐시 포함 |
| `data/raw/rasdorf_dgm1.tif` | 실제로 내려받은 1m 원본 고도 |
| `data/raw/rasdorf_osm.json` | 실제로 내려받은 OSM 객체 |
| `data/raw/bounds.json`, `overpass_query.txt`, `osm_source.json` | 요청 범위·질의·출처 |
| `data/map_manifest.json` | 전장 메타데이터·원본 파일 체크섬·게임 편집 내역 |
| `scripts/fetch_sources.py` | 원본 재수집. 평소 빌드에는 재수집 불필요 |
| `scripts/build_battlefield.py` | 고도·지표·건물 선택·숲·고정 수목 제작 |
| `scripts/build_contours.py` | 동일한 게임용 고도에서 벡터 등고선 제작 |
| `scripts/bake_navigation.cjs` | 지도별 길찾기 비용·연결 사전 계산 |
| `tests/` | 게임·입력·실제 자료 대조 검사와 결과 |
| `archive/` | 이전 보관 파일과 이름이 고정된 WIP06 HTML 스냅샷 |

## 빌드

일반 UI/코어 수정 후에는 다음을 실행한다.

```sh
node scripts/export_vehicle_profile.cjs
python3 scripts/generate_wip10_reference.py
python3 build.py
python3 scripts/package_release.py WIP22
node --check src/combat-state.js
node --check src/mobility.js
node --check src/tactical-ai.js
node --check src/sim-core.js
node --check src/app.js
node --check src/effects.js
node --check src/look-animation.js
node --test --test-concurrency=2 tests/*.test.cjs
node --test tests/wip20-ammunition-incidents.test.cjs
python3 -m unittest tests/terrain_readability_test.py
node tests/map.test.cjs
node tests/input.test.cjs
node tests/visibility.test.cjs
node tests/vehicle.test.cjs
node --test tests/mobility.test.cjs
node scripts/benchmark_mobility.cjs
node scripts/benchmark_ai.cjs
node scripts/benchmark_ai_map.cjs
node scripts/benchmark_wip16_engagement.cjs
node scripts/benchmark_wip16_map.cjs
# Playwright 개발 의존성과 시스템 Chromium이 있는 환경:
node tests/browser.test.cjs
node tests/wip12-effects-browser.test.cjs
node tests/wip15-browser.test.cjs
node tests/wip16-browser.test.cjs
node tests/wip17-browser.test.cjs
node tests/wip20-browser.test.cjs
node --expose-gc scripts/benchmark_wip17_maps.cjs
WIP13_BASELINE_HTML=/path/to/baseline/dist/index.html node scripts/benchmark_mobility_browser.cjs
node scripts/benchmark_observation.cjs
node scripts/benchmark_combat.cjs
node scripts/benchmark_auto_engagement.cjs
node scripts/benchmark_effects_browser.cjs
node scripts/benchmark_terrain_render.cjs
node scripts/benchmark_los_compare.cjs
WIP11E_TRIALS=5 node scripts/benchmark_los_shared_compare.cjs
node scripts/benchmark_los_scenes.cjs
node scripts/benchmark_los_browser.cjs
BASELINE_ROOT=/path/to/WIP19 node scripts/benchmark_wip20.cjs
node scripts/benchmark_wip20_browser.cjs
```

능선·골짜기 파생 데이터를 재생성할 때는 `/usr/bin/python3 scripts/build_terrain_readability.py`를 실행한다. NumPy 2.2.4와 SciPy 1.15.3이 필요하며, 결과 확인은 `--check`와 `python3 scripts/validate_terrain_readability.py`로 수행한다. 원본 지도·등고선·길찾기 데이터는 재생성하거나 수정하지 않는다.

전장 데이터를 다시 만들 때는 원본을 보존한 상태에서 다음 순서로 실행한다. GDAL·NumPy·Pillow가 필요하다. 이 환경에서는 `/usr/bin/python3`에 설치되어 있다.

```sh
/usr/bin/python3 scripts/build_battlefield.py
node scripts/bake_navigation.cjs
/usr/bin/python3 scripts/build_contours.py
node scripts/export_vehicle_profile.cjs
python3 build.py
/usr/bin/python3 tests/source_quality.py
node tests/map.test.cjs
node tests/input.test.cjs
node tests/visibility.test.cjs
node tests/vehicle.test.cjs
```

차량의 반경·경사 한계나 길찾기 격자를 변경할 때도 캐시를 다시 제작하고 계약 버전을 올린다. 지도 변경은 원본과 게임 편집 규칙을 수정해 제작하며 `dist/index.html`만 직접 고치지 않는다.

## 과거 검증 기록 (WIP04/WIP05)

아래는 기존 버전의 기록이다. WIP06에서 다시 실행한 항목과 실행하지 않은 항목은 상단의 버전 노트에서 구분한다. 과거 Chromium·모바일 viewport 결과를 현재 시선 연출 UI의 브라우저 검증으로 해석하지 않는다.

- 게임/지도 16개, 입력 16개, 시야·벡터 등고선 12개, 전차·비동기 시야 9개, 실제 자료 대조 7개: **60/60 통과**.
- WIP05(외형만 변경): 게임/지도·입력·시야·전차 JS 검사 53/53 재통과. 지도·고도 원본은 건드리지 않았으므로 실제 자료 대조 7개(GDAL 필요)는 WIP04 결과를 유지한다. 새 도안은 USMC A-3 평면도와 같은 축척으로 겹쳐 외곽·해치·포신 위치를 확인했고, Chromium에서 3~32px/m 확대 및 포탑 선회 상태를 확인했다.
- 가시선 검사는 평지의 원형 범위, 얇은 건물 그림자, 건물·능선 너머의 먼 고지 재노출, 숲의 감쇠·수관 위 관측, 건물 안뜰, 지도 경계의 폐곡선을 확인한다.
- 실제 지도 세 위치에서 4km 이내 개별 가시선과 비교한 4,550개 표본 중 4,522개 일치(위치별 약 99.1~99.7%). 영역 근사치와 개별 표본은 동일한 알고리즘이라고 주장하지 않는다.
- 벡터 등고선 정점 2,813개를 게임 고도와 대조했다. 높이 오차 최대 약 0.00031m(정점 반올림 포함). 선 사이 구간은 단순화 허용오차를 가진다.
- 실제 자료 대조에는 전체 고도 400만 표본의 편집·양자화 오차, 375개 건물의 원래 좌표·외곽선 보존, 원본 체크섬 검사를 포함한다.
- 실제 지도상의 개활지·마을 주변 경로 4건에서 도착과 충돌 0회를 확인했다.
- 동일 고정 시간 간격 결과, 후진, 감속 정지, 건물·수역 차단, 실제 숲 차폐, 실제 고저차의 차체/포탑 노출 차이를 확인했다.
- Chromium에서 벡터 나무·등고선·건물의 최대 32px/m 확대, 수정된 M1A2 실축척, 24px 이내의 여유 탭 선택, 이동 경로·실제 속도 갱신, 시야 홀드/해제를 확인했다.
- 844×390 가로 및 390×844 세로 viewport에서 수평 넘침 없이 표시됨을 확인했다. 가로 화면의 전차 선택·후진·시야 홀드를 확인했다.
- 실제 휴대폰의 멀티터치·메모리·발열·지속 프레임률과 네이티브 전체화면/방향 고정은 별도 실기기 검증 대상이다.

## 현재 범위

이번 버전은 적 경로 이동·기본 AI, 경량 구동·실제 지도, 관측, 자동교전, 가변 장전과 기본 HP 전투·표시 효과를 연결한 시험장이다. 양측 M1A2 (1998)는 M829A2/A1/M830 혼합 42발과 1,450 HP를 사용한다. 실제 장전탄 한 발과 세 저장 구획을 분리하며 준비·장전·자동 즉응탄 보충 작업은 차량별 한 개만 진행한다. 관통 뒤 탄약고 사고는 현재 재고와 예약탄만 손실시키며, 격리 화재 대응 중에는 이동·관측·지정·조준을 유지하고 발사와 탄약 작업만 8초 동안 멈춘다.

명중과 조건부 부위 선택은 추상 게임 모델이다. WIP15의 사통/관측 대응과 WIP18의 일시 기능 이상·승무원 부상은 기존 M1A2에 유지된다. WIP19의 발사 사건은 실제 장전탄 ID와 설정을 저장해 선택 변경이나 피격 차량의 상태와 섞이지 않는다. WIP20 탄약고 사고도 M1A2(1998) 전용이다. WIP21의 ERA 난수는 착탄 ID·seed·피격 차량에 고정되며 렌더·UI 조회가 판정을 바꾸지 않고, 피복·최종 방호력은 공개 접촉/효과에 노출하지 않는다. WIP22의 T-80U 관측 거리·시야각·탐색·인계 시간은 주간 게임 시험값이며 실제 광학 성능을 재현한 것이 아니다. T-80U의 영구 모듈 손상·승무원 피해·일반 화재/지속 피해·ERA 소모/폭발·자동장전·기동·125mm 무장은 후속 범위다. 장갑·탄약·확률·부상·사고 계수는 게임 데이터이며 실장비 성능 검증이 아니다. 전체 결과는 WIP22 릴리스 문서에 있다.

## 출처

- 고도: Hessische Verwaltung für Bodenmanagement und Geoinformation, DGM1. 공식 공개 데이터 및 WCS. 원본 요청은 `data/raw/bounds.json`에 기록되어 있다.
- 도로·건물·숲·토지 이용·수계: © OpenStreetMap contributors. 지리 데이터 이용 조건은 `DATA_LICENSES.md`를 참조한다.

## UI 갱신 성능 정리

목록 갱신에서 ID별 반복 검색을 한 번의 인덱스 구성으로 바꾸고, 같은 DOM 값의 재할당과 반복 하위 요소 검색을 줄였다. 초기화 시 같은 ID의 새 객체를 사용해도 이전 값이 남지 않는다. 시뮬레이션·관측 계산·입력 규칙은 변경하지 않았다.

- 새 UI 회귀 검사: `node --test tests/ui-cache.test.cjs`
- 50/100개 합성 목록 비교: `node scripts/benchmark_ui.cjs`
- 측정 방법·결과·한계: [`docs/UI_PERFORMANCE.md`](docs/UI_PERFORMANCE.md)

이 측정은 목록 UI의 합성 마이크로벤치마크이며 게임 전체 FPS나 실기기 성능을 뜻하지 않는다. 기존 JavaScript 검사 53개와 새 검사 12개를 통과했다.

## WIP07A 관측 상태

화면용 시선 연출을 실제 관측으로 교체했다. 모션 줄이기·선택·카메라는 결과에 영향을 주지 않는다. seed가 같은 0.05초 스텝은 1×/2× 프레임 묶음에서도 같은 접촉 결과를 만든다. 미탐지는 숨기고, 미식별은 실제 외곽의 검은 실루엣, 식별은 정상 외형, 상실은 고정된 마지막 자세의 흐린 기억으로 표시한다.

전차장 독립 시야와 헌터킬러는 별도 프로파일 기능이다. 헌터킬러가 없어도 직접 지정과 포수 자체 관측이 가능하다. 포수 거리 밖 인계는 대기/만료하며 범위를 늘리지 않는다. [구현 문서](docs/OBSERVATION_WIP07A.md)에 정보 공개·기억·경계 우선·캐시 유효성·인계 상태와 모든 초깃값을 기록했다.

## WIP07A 보정

전차장은 전방 ±45°를 20초 주기로, 포수는 전방 ±15°를 12초 주기로 왕복 수색한다. 순간 시야각은 전차장 90°·포수 30°다. 포수는 자기 장비로 발견한 접촉을 직접 확인하고 유지하며, 전차장 단독 미식별 접촉 때문에 식별·인계 전에 돌아가지 않는다. 확보한 포수 표적은 새 자동 후보가 덮어쓰지 않는다. 전차장 후보는 자체 최초 발견 시각 순으로 저장하며, 식별 완료 시각과 분리하고 재관측 때 순서를 바꾸지 않는다.

주변 탐지와 미완료 식별 감쇠를 분리했다. 팀 화면 정보와 선택 차량의 자체 관측·확보도 별도로 표시한다. 움직이는 표적의 건물·능선·숲 차폐, 기억 고정, 양 끝점/자세 변화의 캐시 무효화를 실제 코어로 검사한다. [현재 상태·출처·우선순위](docs/OBSERVATION_WIP07A.md), [작업지시서](docs/TACTICAL_WIP07A_OBSERVATION_CORRECTION_INSTRUCTIONS.md), [수정 전·후 및 검증 결과](TACTICAL_RELEASE_WIP07A.md)를 참조한다.

## WIP07B 최적화

32m 구역에 지형 보간 상한·건물 높이·숲 유무를 한 번 요약한다. 차폐와 숲 감쇠가 없다고 증명되는 구간만 건너뛰고 애매한 구간은 기존 2m 검사로 처리한다. 관측 주기·확률·9개 표본·광선 캐시·관측 출처와 표적 유지 동작은 바꾸지 않았다. 요약 자료는 코어당 265,625바이트다.

[알고리즘과 보수적 조건](docs/LOS_OPTIMIZATION_WIP07B.md), [원본 대조와 성능·전체 검증](TACTICAL_RELEASE_WIP07B.md), [3회 별도 프로세스 비교](tests/releases/WIP07B-comparison.json)를 참조한다. CPU 시간의 개선을 전체 FPS로 해석하지 않는다.
