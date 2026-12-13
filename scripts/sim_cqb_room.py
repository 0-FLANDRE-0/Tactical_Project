"""건물 내부 소탕(CQB) 추상 모델 — 특수부대 설계 검산 (2026-12-13, 시험값).
방(room)마다 진입 교전: 진입 측 1~2명 vs 방 안 0~3명. 교전 1회 = 서로 먼저 맞히기 경쟁.
먼저 쏠 확률 = 진입 CQB × 기습 / (진입 CQB × 기습 + 방어 CQB × 대기 보너스). 먼저 쏜 쪽이 상대 1명을 무력화(확률 kill),
실패하면 상대가 응사. 섬광탄은 그 방 첫 교전 방어 측 ×0.4. 야간 야시경 ×1.5(가진 쪽)."""
import random, sys
CQB = {"특수부대": 6.0, "레인저": 3.5, "공수": 1.3, "일반 보병": 1.0, "예비·동원": 0.7}
DEF_READY = 1.6          # 방어 측이 문을 겨누고 기다리는 이점
KILL = 0.8               # 먼저 쏜 쪽이 상대 1명을 무력화할 확률

SUPPRESSED = {"특수부대"}   # 소음기 기본 → 앞 방 총성이 다른 방을 깨우지 않음

def clear(rng, att, n_att, dfd, n_def, rooms=6, flash=False, night=False, nvg_att=False, nvg_def=False, alert=False):
    a, d = n_att, n_def
    occ = [0] * rooms
    for _ in range(n_def):
        occ[rng.randrange(rooms)] += 1
    for r in range(rooms):
        k = occ[r]
        first = True
        while k > 0 and a > 0:
            sa = CQB[att] * (1.0 if alert else 1.3)              # 기습(조용히 접근) — 경보 시 없음
            sd = CQB[dfd] * DEF_READY * (0.4 if (flash and first) else 1.0)
            if night:
                sa *= 1.5 if nvg_att else 0.7
                sd *= 1.5 if nvg_def else 0.7
            first = False
            if rng.random() < sa / (sa + sd):
                if rng.random() < KILL: k -= 1; d -= 1
            else:
                if rng.random() < KILL: a -= 1
        if a <= 0:
            return False, n_att - a, n_def - d
        if occ[r] and att not in SUPPRESSED:
            alert = True                                         # 총성 → 남은 방은 기습 없음
    return True, n_att - a, n_def - d

def stats(N=4000, **kw):
    rng = random.Random(5)
    win = la = ld = 0
    for _ in range(N):
        w, l_a, l_d = clear(rng, **kw); win += w; la += l_a; ld += l_d
    return win / N, la / N, ld / N

if __name__ == "__main__":
    print("| 진입 | 방어 | 조건 | 소탕 성공 | 진입 측 손실 | 방어 측 손실 |")
    print("|---|---|---|---:|---:|---:|")
    for att, n_att in (("특수부대", 6), ("레인저", 8), ("공수", 8), ("일반 보병", 8)):
        for dfd, n_def in (("일반 보병", 8), ("예비·동원", 8)):
            for lab, kw in (("주간·조용히", {}), ("주간·섬광탄", dict(flash=True)), ("경보 상태", dict(alert=True)),
                            ("야간·진입만 야시경", dict(night=True, nvg_att=True))):
                if att not in ("특수부대", "일반 보병") and lab != "주간·조용히":
                    continue
                w, la, ld = stats(att=att, n_att=n_att, dfd=dfd, n_def=n_def, **kw)
                print(f"| {att} {n_att}명 | {dfd} {n_def}명 | {lab} | {w:.0%} | {la:.1f} | {ld:.1f} |")
