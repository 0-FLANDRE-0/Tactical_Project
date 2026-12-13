"""경제 시뮬 v2 (2026-12-13): 트럭 할당 수입 + 소대 비용 v2 + 연료 확정값 + 탄약 소모 + 인력·부상 복귀. 판 90분.
확정값을 그대로 넣고(추가 배율 없음) 무엇이 언제 마르는지 본다. 행동 정책·손실률·탄약 소모는 가정."""
LOSS = 0.025          # 맵 위 인력 분당 사상 비율(교전 평균, 가정)
ACT_MOVE = 0.4        # 차량이 기동하는 시간 비율(나머지 정지 공회전, 가정)
STRUCT_SHARE = 0.15   # 물자 수입 중 구조물에 쓰는 비율(가정)
T = 90
SIDES = {
 "서방": dict(maxp=2500, start=650, cap=22, stock_m=5000, stock_a=3000, trk=37, slots=10 + 5, wound=.60, kia=.30,
              # (이름, 인력, 물자, 휴대 탄약, 분당 탄약 소모(×3 반영), 분당 연료 물자)
              mix=[("보병", 34, 170, 35, 1.2, 0), ("기계화", 39, 475, 150, 4.5, 4 * .53 * (.4 + .6 * .25)),
                   ("전차", 16, 560, 320, 7.5, 4 * 2.7 * (.4 + .6 * .6)), ("보병", 34, 170, 35, 1.2, 0)]),
 "소련": dict(maxp=3500, start=700, cap=27, stock_m=6000, stock_a=3600, trk=37, slots=7 + 5, wound=.35, kia=.35,
              mix=[("보병", 30, 120, 30, 1.2, 0), ("기계화", 30, 240, 110, 3.9, 3 * .31 * (.4 + .6 * .25)),
                   ("전차", 9, 246, 200, 6.0, 3 * 1.05 * (.4 + .6 * .25)), ("보병", 30, 120, 30, 1.2, 0)]),
}

def run(name, d):
    res = d["maxp"] - d["start"]; m, a = d["stock_m"], d["stock_a"]
    plats = []                                     # [인력, 탄약 소모, 연료 소모]
    n0 = d["start"] // 35
    for i in range(n0):                            # 시작 병력: 목록 비율로
        u = d["mix"][i % 4]; plats.append([u[1], u[4], u[5]])
    trucks, cargo_a = 3, 1                         # 탄약 트럭 수(나머지는 물자)
    pend, k, log, first = [], 0, [], {}
    for t in range(T):
        # 수입: 트럭(왕복 12분 ÷ 적재 → 분당 trk)
        m += (trucks - cargo_a) * d["trk"] * (1 - STRUCT_SHARE); a += cargo_a * d["trk"]
        # 소모
        need_a = sum(p[1] * p[0] / max(1, p[0]) for p in plats if p[0] > 0)
        need_f = sum(p[2] for p in plats if p[0] > 0)
        sa = min(1.0, a / need_a) if need_a else 1.0; sf = min(1.0, m / need_f) if need_f else 1.0
        a = max(0.0, a - need_a); m = max(0.0, m - need_f)
        if sa < .9 and "탄약 부족" not in first: first["탄약 부족"] = t
        if sf < .9 and "연료 부족" not in first: first["연료 부족"] = t
        # 손실(보급 부족이면 더 맞음)
        mul = LOSS * (1 + .5 * (1 - min(sa, sf)))
        lost = 0.0
        for p in plats:
            l = p[0] * mul; p[0] -= l; lost += l
            frac = 1 - mul; p[1] *= frac; p[2] *= frac
        pend.append((t + 10, lost * (1 - d["kia"]) * d["wound"]))
        res += sum(v for tt, v in pend if tt == t)
        # 트럭 투자: 슬롯 남고 물자 여유, 탄약/물자 비율로 화물 배정
        if trucks < d["slots"] and m > 150 + 400 and res >= 1:
            trucks += 1; m -= 150; res -= 1
        # 화물 재배정(플레이어가 트럭 화물을 바꾸는 판단 근사): 재고가 넘치는 쪽 → 모자란 쪽
        if a > 1500 and cargo_a > 1 and m < 1500:
            cargo_a -= 1
        elif a < 600 and cargo_a < trucks - 1:
            cargo_a += 1
        # 증원(상한 안에서 목록 순환)
        drawn = 0
        while True:
            u = d["mix"][k % 4]
            if res < u[1] or drawn + u[1] > d["cap"] + u[1] * .5 or m < u[2] or a < u[3]:
                break
            res -= u[1]; drawn += u[1]; m -= u[2]; a -= u[3]; plats.append([u[1], u[4], u[5]]); k += 1
        if res < 34 and "인력 고갈" not in first: first["인력 고갈"] = t
        onmap = sum(p[0] for p in plats)
        if t % 10 == 9:
            log.append(f"{t+1}분: 맵 {onmap:.0f} · 예비 {res:.0f} · 물자 {m:.0f} · 탄약 {a:.0f} · 트럭 {trucks}(탄약 {cargo_a})")
    return first, log

for name, d in SIDES.items():
    first, log = run(name, d)
    print(f"### {name} — 최초 발생: {first or '없음'}")
    for l in log:
        print("- " + l)
