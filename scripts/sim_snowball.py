"""트럭 할당 경제 + 섹터 점령 눈덩이 검증 (BASES_SUPPLY_NETWORK.md 보급 수입 = 트럭 할당).
아주 거친 추상 모델 — 정확한 시간이 아니라 '격차가 커지나/줄어드나' 비교용. 모든 계수는 가정."""
import sys, random
K_ROUTE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0   # 전진할수록 왕복 시간 증가 계수
EDGE0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.60    # 서방 시작 점령률(우세 출발)
SIDES = {
 "W": dict(maxp=2500, start=650, base_slots=10, trk=37, trk_cost=150, cpp=13, q=1.3, cap=22),
 "S": dict(maxp=3500, start=700, base_slots=7,  trk=50, trk_cost=150, cpp=8,  q=1.0, cap=27),
}
def run(seed, k_route=K_ROUTE, edge0=EDGE0, T=120):
    rnd = random.Random(seed)
    st = {n: dict(res=d["maxp"]-d["start"], on=d["start"], sup=3000, trucks=3) for n, d in SIDES.items()}
    ctrl = edge0  # 서방 점령률(소련 = 1 − ctrl)
    hist = []
    for t in range(T):
        for n, d in SIDES.items():
            s = st[n]; mine = ctrl if n == "W" else 1-ctrl
            slots = d["base_slots"] + int(mine*100/10)
            rt = 12*(1 + k_route*max(0, mine-0.5)*2)          # 전진하면 왕복 시간 증가
            s["sup"] += s["trucks"]*d["trk"]*12/rt
            # 습격: 적 맵 위 병력 비례로 트럭 손실(전선이 길수록 노출)
            enemy = st["S" if n == "W" else "W"]["on"]
            if rnd.random() < 0.02*s["trucks"]*(enemy/1000)*(1+k_route*max(0, mine-0.5)*2): s["trucks"] = max(0, s["trucks"]-1)
            # 소모(맵 위 병력 유지비)
            s["sup"] -= s["on"]*0.15
            eff = 1.0 if s["sup"] > 0 else 0.5; s["sup"] = max(0, s["sup"])
            # 투자: 슬롯 남고 여유 있으면 트럭, 아니면 병력
            while s["trucks"] < slots and s["sup"] > d["trk_cost"]+300 and s["res"] > 0:
                s["trucks"] += 1; s["sup"] -= d["trk_cost"]; s["res"] -= 1
            buy = min(d["cap"], s["res"], int(s["sup"]/d["cpp"]))
            s["res"] -= buy; s["on"] += buy; s["sup"] -= buy*d["cpp"]; s["eff"] = eff
        sw = st["W"]["on"]*SIDES["W"]["q"]*st["W"]["eff"]; ss = st["S"]["on"]*SIDES["S"]["q"]*st["S"]["eff"]
        ctrl = min(0.95, max(0.05, ctrl + 0.01*(sw-ss)/(sw+ss)))
        lw = 0.02*st["W"]["on"]*(ss/max(sw, 1))**0.5; ls = 0.02*st["S"]["on"]*(sw/max(ss, 1))**0.5
        st["W"]["on"] -= lw; st["S"]["on"] -= ls
        hist.append(ctrl)
    return hist
for k in (0.0, 1.0, 2.0):
    for e in (0.40, 0.50, 0.60):
        hs = [run(s, k, e) for s in range(100)]
        avg = lambda i: sum(h[i] for h in hs)/len(hs)
        w = sum(h[-1] > 0.5 for h in hs)
        print(f"전진 페널티 {k} | 서방 시작 {e:.0%} → 30분 {avg(29):.0%} 60분 {avg(59):.0%} 120분 {avg(-1):.0%} | 서방 최종 우세 {w}%")
