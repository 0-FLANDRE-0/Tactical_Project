"""전차 소대 vs FPV 운용팀 (DRONES_EW_MODERN.md §3·3-A·5, 2026-12-13 시험).
전차 4대가 3km를 시속 12km로 전진(15분). FPV 운용팀 3개가 3분마다 1대씩 출격. 소대 절반이 격파·기동 불능이면 퇴각.
관통 1회 = 기본 피해 390HP(PG-7VL) + 치명 확률 35%(탄약·기관·승무원). 궤도 명중은 50% 기동 불능."""
import random, sys
sys.path.insert(0, "scripts")
from calc_drone_top import p_pen, fpv_hit, interp, SKILL_TOP

SIDE_PEN = {"M1A2C": .60, "Leo 2A8": .40, "T-90M": .25, "T-14M": .25}
TOP_APS = {"M1A2C+K3": (.5, 4)}               # 상부 능동방호(TAPS 능동층, 제안): 드론 요격 50%, 전차당 4발

def base(t): return t.split("+")[0]   # 측면(PG-7VL) 관통 확률 근사
HP = {"M1A2C": 1450, "Leo 2A8": 1450, "T-90M": 1450, "T-14M": 1500}
ZONES = (("측면", .40), ("후면", .25), ("정면", .15), ("주행부", .20))
CAGE_K = .5                    # PG-7VL 철망 무력화
JAM_LOSS = .5                  # 재머 영향권에서 링크 끊김(끊기면 사실상 실패)
SHOOTDOWN = .10                # 전차 승무원 기관총 등으로 접근 중 격추

SPAAG_KILL = .25               # 대공포 차량(게파르트급) 동행: 접근하는 FPV를 떨어뜨릴 확률(작아서 낮음, 시험값)
DF_LOCATE = {False: .12, True: .03}   # 출격 1회당 운용팀 위치가 잡힐 확률(무선 방향 탐지 / 광섬유는 발사 지점 육안·열상)
CB_DELAY, CB_KILL = 3.0, .6           # 위치가 잡히면 3분 뒤 포격·드론 반격, 60% 확률로 팀 무력화

def run(rng, tank, cage, jam, skill, fiber, teams=3, minutes=15, cycle=3.0, spaag=False, cb=False):
    hp = [HP[base(tank)]] * 4; dead = [False] * 4; immob = [False] * 4
    aps = [TOP_APS.get(tank, (0, 0))[1]] * 4
    t, nxt = 0.0, [rng.uniform(0, cycle) for _ in range(teams)]
    pens = 0
    team_ok = [True] * teams; strike = [None] * teams
    while t < minutes:
        t += .25
        for i in range(teams):
            if strike[i] is not None and t >= strike[i]:
                strike[i] = None
                if rng.random() < CB_KILL:
                    team_ok[i] = False
            if not team_ok[i] or t < nxt[i]:
                continue
            nxt[i] = t + cycle * rng.uniform(.8, 1.2)
            alive = [k for k in range(4) if not dead[k]]
            if not alive:
                break
            k = rng.choice(alive)
            if cb and strike[i] is None and rng.random() < DF_LOCATE[fiber]:
                strike[i] = t + CB_DELAY
            if rng.random() < SHOOTDOWN:
                continue
            if spaag and rng.random() < SPAAG_KILL:
                continue
            if jam and not fiber and rng.random() < JAM_LOSS:
                continue
            if rng.random() > fpv_hit(skill, moving=not immob[k], ew=(jam and not fiber)):
                continue                                         # 빗나감
            if aps[k] > 0 and rng.random() < TOP_APS[tank][0]:
                aps[k] -= 1; continue                            # 상부 능동방호 요격
            if cage and rng.random() < CAGE_K:
                continue                                         # 철망에 걸림
            if rng.random() < interp(SKILL_TOP, skill):
                pen = rng.random() < p_pen(tank, "FPV + PG-7VL(CE 540)", False)
            else:
                r, z = rng.random(), None
                for nm, w in ZONES:
                    if r < w: z = nm; break
                    r -= w
                z = z or "주행부"
                if z == "주행부":
                    if rng.random() < .5: immob[k] = True
                    pen = False
                else:
                    pen = rng.random() < {"측면": SIDE_PEN[base(tank)], "후면": .95, "정면": 0.0}[z]
            if pen:
                pens += 1
                hp[k] -= 390
                if hp[k] <= 0 or rng.random() < .35:
                    dead[k] = True
        if sum(dead[k] or immob[k] for k in range(4)) >= 2:
            return t, sum(dead), sum(immob[k] and not dead[k] for k in range(4)), pens, True
    return minutes, sum(dead), sum(immob[k] and not dead[k] for k in range(4)), pens, False

def stats(N=3000, **kw):
    rng = random.Random(7)
    ret = dd = im = tt = 0
    for _ in range(N):
        t, d, i, p, r = run(rng, **kw)
        ret += r; dd += d; im += i; tt += t if r else 0
    return ret / N, dd / N, im / N, (tt / max(1, ret))

if __name__ == "__main__" and "kits" in sys.argv:              # 서방 상부 키트 시험(고밀도)
    print("| 전차·키트 | FPV 팀 | 재머 | 퇴각(15분 안) | 격파 / 4 | 퇴각까지 평균 |")
    print("|---|---|---|---:|---:|---:|")
    for tank, cage, lab in (("M1A2C", False, "키트 없음"), ("M1A2C", True, "K1 철망"), ("M1A2C+K2a", True, "K2a 철망 + 지붕 콘탁트-1"),
                            ("M1A2C+K2b", True, "K2b 철망 + 이중 콘탁트-1 스크린"), ("M1A2C+K3", True, "K3 정식 상부 키트(+ 철망)"),
                            ("Leo 2A8+K2b", True, "Leo 2A8 + K2b"), ("T-90M", True, "(비교) T-90M + 철망")):
        for tl, tk in (("일반 무선", dict(skill=30, fiber=False)), ("베테랑 광섬유", dict(skill=75, fiber=True))):
            for jam in (False, True):
                if tl == "베테랑 광섬유" and jam: continue
                r, d, i, t = stats(tank=tank, cage=cage, jam=jam, teams=6, cycle=2.0, **tk)
                print(f"| {lab} | {tl} | {'O' if jam else '—'} | {r:.0%} | {d:.2f} | {t:.1f}분 |")
    sys.exit()

if __name__ == "__main__" and "counter" in sys.argv:          # 대응 수단 시험(고밀도)
    print("| 전차 | FPV 팀 | 대응 | 퇴각(15분 안) | 격파 / 4 | 퇴각까지 평균 |")
    print("|---|---|---|---:|---:|---:|")
    for tank in ("M1A2C", "T-90M"):
        for tl, tk in (("일반 무선", dict(skill=30, fiber=False)), ("베테랑 광섬유", dict(skill=75, fiber=True))):
            for lab, kw in (("철망", dict(cage=True, jam=False)), ("철망 + 대공포", dict(cage=True, jam=False, spaag=True)),
                            ("철망 + 운용팀 사냥", dict(cage=True, jam=False, cb=True)),
                            ("철망 + 재머", dict(cage=True, jam=True)),
                            ("철망 + 재머 + 대공포 + 사냥", dict(cage=True, jam=True, spaag=True, cb=True))):
                r, d, i, t = stats(tank=tank, teams=6, cycle=2.0, **tk, **kw)
                print(f"| {tank} | {tl} | {lab} | {r:.0%} | {d:.2f} | {t:.1f}분 |")
    sys.exit()

if __name__ == "__main__":
    dense = "dense" in sys.argv                                 # 고밀도: 팀 6개, 2분 주기(15분에 약 45발)
    extra = dict(teams=6, cycle=2.0) if dense else {}
    print(f"### {'고밀도(팀 6·2분 주기)' if dense else '기본(팀 3·3분 주기)'}")
    print("| 전차 | 조건 | 퇴각(15분 안) | 격파 / 4 | 기동 불능 / 4 | 퇴각까지 평균 |")
    print("|---|---|---:|---:|---:|---:|")
    for tank in ("M1A2C", "Leo 2A8", "T-90M", "T-14M"):
        for lab, kw in (("일반 팀, 대응 없음", dict(cage=False, jam=False, skill=30, fiber=False)),
                        ("일반 팀, 철망", dict(cage=True, jam=False, skill=30, fiber=False)),
                        ("일반 팀, 철망 + 재머", dict(cage=True, jam=True, skill=30, fiber=False)),
                        ("베테랑 팀, 철망 + 재머", dict(cage=True, jam=True, skill=75, fiber=False)),
                        ("베테랑 광섬유, 철망 + 재머", dict(cage=True, jam=True, skill=75, fiber=True))):
            r, d, i, t = stats(tank=tank, **kw, **extra)
            print(f"| {tank} | {lab} | {r:.0%} | {d:.2f} | {i:.2f} | {t:.1f}분 |")
