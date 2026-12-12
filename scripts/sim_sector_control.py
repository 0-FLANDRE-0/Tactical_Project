"""섹터 점령률 검증 (BASES_SUPPLY_NETWORK.md 'CP와 섹터 점령').
CP 지휘 반경 원이 섹터 면적을 덮는 비율 + 소형 목표 보너스. 50m 격자."""
import numpy as np, sys
R = {1: 800, 2: 1200, 3: 1600}
COST = {1: 150, 2: 450, 3: 1050}
OBJ_BONUS = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15
rng = np.random.default_rng(1)

def grid(w, h, cell=50):
    xs = np.arange(cell/2, w, cell); ys = np.arange(cell/2, h, cell)
    X, Y = np.meshgrid(xs, ys); return X, Y

SECTORS = {"정사각 3.6x3.6km": (3600, 3600), "길쭉 5.2x2.5km": (5200, 2500)}

def cover(X, Y, cps):
    m = np.zeros(X.shape, int)  # 최고 단계
    for (x, y, t) in cps:
        m = np.where((X-x)**2+(Y-y)**2 <= R[t]**2, np.maximum(m, t), m)
    return m

def greedy(X, Y, tiers, w, h, cand=150, edge=False):
    cps = []
    for t in tiers:
        best = None
        for _ in range(cand):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            v = (cover(X, Y, cps+[(x, y, t)]) > 0).mean()
            if best is None or v > best[0]: best = (v, (x, y, t))
        cps.append(best[1])
    return cps

def contest(X, Y, A, B):
    a, b = cover(X, Y, A), cover(X, Y, B)
    return ((a > b).mean(), (b > a).mean())

for name, (w, h) in SECTORS.items():
    X, Y = grid(w, h)
    print(f"\n== {name} (면적 {w*h/1e6:.1f}km²) ==")
    # 1) 단독 CP 중앙 vs 가장자리 vs 모서리
    for t in (1, 2, 3):
        c = (cover(X, Y, [(w/2, h/2, t)]) > 0).mean()
        e = (cover(X, Y, [(w/2, 0, t)]) > 0).mean()
        k = (cover(X, Y, [(0, 0, t)]) > 0).mean()
        print(f"CP{t}: 중앙 {c:5.1%} | 변 {e:5.1%} | 모서리 {k:5.1%}")
    # 2) 같은 예산 분산 vs 집중 (최적 배치 근사)
    for label, tiers in [("CP1×3 (450)", [1, 1, 1]), ("CP2×1 (450)", [2]),
                         ("CP1×7 (1050)", [1]*7), ("CP2×2+CP1 (1050)", [2, 2, 1]), ("CP3×1 (1050)", [3])]:
        cps = greedy(X, Y, tiers, w, h)
        print(f"{label:18s} 점령률 {(cover(X, Y, cps) > 0).mean():5.1%}")
    # 3) 맞대결: 같은 예산, 각자 자기 쪽 절반에서 출발해 무작위 배치 200회
    for la, ta, lb, tb in [("CP1×3", [1, 1, 1], "CP2×1", [2]), ("CP1×7", [1]*7, "CP3×1", [3]),
                           ("CP2×2+CP1", [2, 2, 1], "CP3×1", [3])]:
        res = []
        for _ in range(200):
            A = [(rng.uniform(0, w), rng.uniform(0, h*0.6), t) for t in ta]
            B = [(rng.uniform(0, w), rng.uniform(h*0.4, h), t) for t in tb]
            res.append(contest(X, Y, A, B))
        r = np.array(res)
        print(f"{la} vs {lb}: {r[:,0].mean():5.1%} : {r[:,1].mean():5.1%}  (A 우세 {np.mean(r[:,0] > r[:,1]):.0%})")
    # 4) 목표만 잡기: CP1 하나 + 목표 n개 → 소유선 50% 넘나
    c1 = (cover(X, Y, [(w/2, h/2, 1)]) > 0).mean()
    print("CP1 1개 + 목표: " + ", ".join(f"{n}개 {min(1, c1+OBJ_BONUS*n):.0%}" for n in (1, 2, 3)))
