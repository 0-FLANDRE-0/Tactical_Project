# TTK ×1.85 이후 승무원 스트레스 재조정 시험 (2026-12-15). 사용: python3 scripts/sim_stress_ttk.py <피해배율> [스트레스배율] [flat|pen]
import sys, random, importlib
mul = float(sys.argv[1]); scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
mode = sys.argv[3] if len(sys.argv) > 3 else "flat"
sys.argv = ["x", f"dmg={mul}"]
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
D = importlib.import_module("sim_duel")
orig = D.Tank.add_stress
def add(self, amount, who=None, t=0):
    if mode == "flat" or (mode == "pen" and who is None and amount in (10, 6, 15)):
        amount *= scale
    return orig(self, amount, who, t)
D.Tank.add_stress = add
def stage_of(tk): return max(D.stress_stage(v) for v in tk.stress.values())
scen = [("정지 M1A1 HA vs T-80U", "M1A1 HA", "T-80U (1989)", {}),
        ("매복 T-72B vs Leo2A4C 이동", "T-72B (1989)", "Leopard 2A4 C", dict(ambush_a=True, moving_b=True)),
        ("측면 M1A1 매복 vs T-80U", "M1A1 HA", "T-80U (1989)", dict(ambush_a=True, flank_b=90, side_b=True))]
for lab, a, b, kw in scen:
    rng = random.Random(1989); N = 800
    win_st = [0]*5; lose_st = [0]*5; panic = 0; wins = {"A":0,"B":0}; tt = []
    for _ in range(N):
        A, B, t, la, lb = D.duel(a, "전문", b, "전문", rng, **kw)
        if A.dead and not B.dead: w, l = B, A
        elif B.dead and not A.dead: w, l = A, B
        else: continue
        wins["A" if w is A else "B"] += 1; tt.append(t)
        win_st[stage_of(w)] += 1; lose_st[stage_of(l)] += 1
        panic += (A.panic_until > 0) or (B.panic_until > 0)
    n = sum(win_st)
    f = lambda s: "/".join(f"{x/n*100:.0f}" for x in s)
    print(f"{lab} | A승 {wins['A']/N*100:.0f}% | {sum(tt)/len(tt):.0f}s | 승자 최고단계 안정/긴장/불안/동요/공황 {f(win_st)} | 패자 {f(lose_st)} | 발작 {panic/N*100:.0f}%")
