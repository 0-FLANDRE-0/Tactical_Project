"""경제 시뮬 v3 (2026-12-13): v2 + 장비 수량 제한(진영 차등) + 트럭 종류·수량 제한 + FOB 2단계(25분) 해금. 판 90분.
가정: 손실 2.5%/분, 차량 기동 40%, 물자 15%는 구조물, 15분마다 트럭 1대 피습 손실, 구매는 (보병, 기계화, 전차, 보병) 순환·가장 좋은 가용 단계 우선."""
LOSS, STRUCT, T, FOB2_T, FOB2_COST = 0.025, 0.15, 90, 25, 4000
def tankp(n, cost, crew, upc, ammo, fuel): return dict(n=n, cost=cost, crew=crew, ammo=ammo, use=upc, fuel=fuel)
SIDES = {
 "서방": dict(maxp=2500, start=650, cap=22, m=5000, a=3000, slots=15, wound=.60, kia=.30, upp=5,
   tanks=[("M1A1 HA", 2, 4 * 252, 2, 320, 7.5, 4 * 2.7 * .76), ("M1A1", 7, 4 * 156, 2, 320, 7.5, 4 * 2.7 * .76),
          ("M1·IPM1", 14, 4 * 110, 1, 280, 7.5, 4 * 2.7 * .76), ("M60A3", 6, 4 * 56, 1, 260, 7.0, 4 * 1.05 * .55)],
   ifv=[("M2A2", 20, 280, 1, 150, 4.5, 4 * .53 * .55), ("M113", 8, 84, 1, 60, 2.0, 4 * .3 * .55)], inf=(34, 170, 136, 35, 1.2),
   trucks=[("M923", 14, 37, 1, 150, 1), ("HEMTT", 6, 76, 2, 200, 2), ("M35A2", 999, 20, 1, 120, 1)]),
 "소련": dict(maxp=3500, start=700, cap=27, m=6000, a=3600, slots=12, wound=.35, kia=.35, upp=4,
   tanks=[("T-80U", 1, 3 * 180, 2, 200, 6.0, 3 * 2.6 * .76), ("T-80BV·T-72B", 3, 3 * 110, 2, 200, 6.0, 3 * 1.05 * .55),
          ("T-80B", 6, 3 * 80, 2, 200, 6.0, 3 * 2.6 * .76), ("T-64B·T-72A", 15, 3 * 70, 1, 200, 6.0, 3 * 1.05 * .55),
          ("T-55·T-62", 999, 3 * 28, 1, 160, 5.0, 3 * .9 * .55)],
   ifv=[("BMP-2", 25, 120, 1, 110, 3.9, 3 * .31 * .55), ("BMP-1·BTR", 999, 52, 1, 70, 2.5, 3 * .3 * .55)], inf=(30, 120, 90, 30, 1.2),
   trucks=[("KamAZ", 3, 50, 1, 150, 1), ("Ural-4320", 8, 37, 1, 150, 1), ("KrAZ", 2, 70, 2, 200, 2), ("Ural-375D", 999, 37, 1, 120, 1)]),
}
CREW = {"tank": (16, 9), "ifv": (39, 30)}

def run(nm, d):
    W = nm == "서방"
    res = d["maxp"] - d["start"]; m, a = d["m"], d["a"]; fob = 1
    left = {x[0]: x[1] for x in d["tanks"] + d["ifv"] + d["trucks"]}
    plats = [[35, 1.2, 0.0] for _ in range(d["start"] // 35)]
    trucks = [["M923" if W else "Ural-4320", 37, 1] for _ in range(3)]
    for x in d["trucks"]:
        if x[0] == trucks[0][0]: left[x[0]] -= 3
    cargo_a, pend, k, first, bought, log = 1, [], 0, {}, {}, []
    for t in range(T):
        if t == FOB2_T and m >= FOB2_COST:
            m -= FOB2_COST; fob = 2
        elif t > FOB2_T and fob == 1 and m >= FOB2_COST:
            m -= FOB2_COST; fob = 2
        inc = sum(tr[1] for tr in trucks)
        ia = min(cargo_a, len(trucks)) / max(1, len(trucks)) * inc
        m += (inc - ia) * (1 - STRUCT); a += ia
        need_a = sum(p[1] for p in plats); need_f = sum(p[2] for p in plats)
        sa = min(1, a / need_a) if need_a else 1; sf = min(1, m / need_f) if need_f else 1
        a = max(0, a - need_a); m = max(0, m - need_f)
        if sa < .9: first.setdefault("탄약 부족", t)
        if sf < .9: first.setdefault("연료 부족", t)
        mul = LOSS * (1 + .5 * (1 - min(sa, sf))); lost = 0
        for p in plats:
            l = p[0] * mul; p[0] -= l; lost += l; p[1] *= 1 - mul; p[2] *= 1 - mul
        pend.append((t + 10, lost * (1 - d["kia"]) * d["wound"])); res += sum(v for tt, v in pend if tt == t)
        if t % 15 == 14 and trucks:
            trucks.pop()                                  # 보급선 피습
        if a > 1500 and cargo_a > 1 and m < 1500: cargo_a -= 1
        elif a < 600 and cargo_a < len(trucks) - 1: cargo_a += 1
        used = sum(tr[2] for tr in trucks)
        for x in d["trucks"]:                              # 슬롯이 남으면 좋은 트럭부터
            while used + x[3] <= d["slots"] and left[x[0]] > 0 and m > x[4] + 300 and res >= x[5]:
                trucks.append([x[0], x[2], x[3]]); used += x[3]; left[x[0]] -= 1; m -= x[4]; res -= x[5]
        drawn = 0
        while True:
            kind = ("inf", "ifv", "tank", "inf")[k % 4]
            if kind == "inf":
                n, c, c2, am, use = d["inf"]; pick = ("보병", n, c, am, use, 0.0)
            else:
                pool = d["tanks"] if kind == "tank" else d["ifv"]
                ok = [x for x in pool if left[x[0]] > 0 and x[3] <= fob]
                if not ok: k += 1; continue
                x = ok[0]; n = CREW[kind][0 if W else 1]
                pick = (x[0], n, x[2] + n * d["upp"], x[4], x[5], x[6])
            name, n, c, am, use, fu = pick
            if res < n or drawn + n > d["cap"] + n * .5 or m < c or a < am: break
            res -= n; drawn += n; m -= c; a -= am; plats.append([n, use, fu]); k += 1
            if name != "보병": left[name] -= 1
            bought[name] = bought.get(name, 0) + 1
        if res < 34: first.setdefault("인력 고갈", t)
        if t % 15 == 14:
            log.append(f"{t+1}분: 맵 {sum(p[0] for p in plats):.0f} · 예비 {res:.0f} · 물자 {m:.0f} · 탄약 {a:.0f} · 트럭 {len(trucks)}({','.join(sorted(set(x[0] for x in trucks)))}) · FOB {fob}")
    return first, log, bought, left

for nm, d in SIDES.items():
    first, log, bought, left = run(nm, d)
    print(f"### {nm} — 최초: {first or '없음'}")
    for l in log: print("- " + l)
    print("- 구매(소대): " + ", ".join(f"{k} {v}" for k, v in bought.items()))
