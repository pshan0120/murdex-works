"""바스타즈 오브 더 유니버스 역할 밸런스 시뮬레이션 (2026-12-24)
방법: works/역할_밸런스_분석_방법.md. 결과와 해석: ../밸런스_테스트.md
이 작품은 살해범이 없으므로(엘드리치 자작극) "처형 후보 여섯 명에게 의심이 고르게 가는가"를 본다.
단서, 조사 제한, AP는 2026-12-24 DB 값. 의심 무게(W)와 COMBOS, TESTIMONY는 분석자가 정한 값이다.
"""
import random, sys, math
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")
S, M, B, G, L, E, X = "스컬크러셔", "말리스", "발로그", "고어후프", "슬리더", "엘란트라", "엘드리치"
SIX = [S, M, B, G, L, E]; ALL = SIX + [X]
# 구역 담당은 전반부에 자기 구역 단서를 열 수 없다
ZONE = {"서재": X, "연구실": M, "무기고": B, "연회장": G, "문서고": L, "지하창고": E, "왕좌의 방": S}
P1 = {"서재#1": {}, "서재#2": {B: .1}, "연회장#1": {G: .3}, "연회장#2": {G: .3}, "연회장#3": {G: 1.2}, "연회장#4": {G: .5},
      "문서고#1": {L: .2}, "문서고#2": {S: .2}, "문서고#3": {E: .5}, "지하창고#1": {L: .2}, "연구실#1": {}, "연구실#2": {M: 1.0},
      "연구실#3": {M: .4}, "연구실#4": {M: .7, B: .4}, "왕좌의 방#1": {S: .5}, "왕좌의 방#2": {S: .6}, "왕좌의 방#3": {},
      "무기고#1": {E: .6}, "무기고#2": {B: .5}, "지하창고(잠긴 문)": {}}
P2 = {"마법탑#1": {M: .5}, "마법탑#2": {B: .3}, "서재#3": {}, "서재#4": {L: .5, B: .4, G: .3}, "서재#5": {M: .5, B: .5},
      "서재#6": {M: .5, B: .6, L: .5, G: .5, E: .5}, "중앙 복도#1": {L: 1.5}, "중앙 복도#2": {M: .4}, "중앙 복도#3": {},
      "지하창고#3": {E: 1.2}, "외곽 망루#1": {E: 1.0}, "외곽 망루#2": {E: .8}, "연회장#5": {G: .4}, "연회장#6": {S: .3, G: .2},
      "연구실#5": {M: 1.2, B: 1.0}, "연구실#6": {B: .5}, "연구실#7": {}, "문서고#4": {E: .5}, "문서고#5": {S: .3},
      "문서고#6": {L: 1.0, B: .3}, "왕좌의 방#4": {L: .7, S: .2}, "왕좌의 방#5": {E: .9}, "왕좌의 방#6": {E: .4},
      "왕좌의 방#7": {M: .6}, "무기고#3": {G: .6}, "무기고#4": {}, "지하창고#2": {}}
W = {**P1, **P2, "지하창고#4": {L: 1.0}}
STAGES = ["조사 I", "조사 II", "조사 III", "조사 IV", "조사 V", "조사 VI", "통합 조사"]
COMBOS = [({"연구실#4", "서재#5"}, {M: .7, B: .5}), ({"서재#1", "연구실#3"}, {M: .5}), ({"무기고#2", "문서고#6"}, {B: .8}),
          ({"무기고#1", "왕좌의 방#5"}, {E: .5}), ({"중앙 복도#1", "문서고#6"}, {L: .8}), ({"왕좌의 방#1", "문서고#2"}, {S: .4}),
          ({"무기고#3", "연회장#2"}, {G: .8}), ({"마법탑#1", "왕좌의 방#7"}, {M: .6})]
TESTIMONY = [  # (대상 무게, 나올 확률, 설명)
    ({M: .4, B: .4, L: .4, E: .4}, 1.0, "스컬크러셔: 자리를 비운 사람들"),
    ({L: .6}, 1.0, "고어후프·엘란트라: 슬리더가 젖어 있었다"),
    ({M: .8, B: 1.0}, .5, "고어후프: 말리스와 발로그가 연구실로 들어갔다(말리스를 좋아해 숨길 수 있음)"),
    ({G: 1.0}, .5, "슬리더: 두 개의 붉은 빛이 서재로 갔다(자기 잠입이 드러나 숨길 수 있음)"),
    ({M: .4}, .8, "엘란트라: 투명 망토를 말리스에게 지급했다")]
ELIM = [({"서재#4", "서재#5", "연구실#4"}, {G: .8, S: .5, L: .6, E: .5})]  # 천장 트랩임을 밝혀 직접 찌른 사람을 뺌
TRUTH = {"정체(낙인+결계+봉인 기록)": {"서재#3", "지하창고#2"}, "의식(해독한 도식+영혼석)": {"연구실#7", "중앙 복도#2"},
         "트랩 작동(와이어+그을음)": {"서재#5", "연구실#4"}, "정오의 이상(비틀거림)": {"중앙 복도#3"}}

def can(c, r):
    if c == "서재#1": return r in (G, L)
    if c == "지하창고(잠긴 문)": return r != E
    if c in P1: return ZONE.get(c.split("#")[0]) != r
    return r == S if c == "지하창고#2" else True

def play(hide=.8, noise=.4, confess=False, wmod=None, strategic=False):
    owner, known, hidden = {}, set(), set()
    guard, hinder = random.choice(range(3, 7)), random.choice(range(3, 7))
    gt, ht = random.choice([r for r in SIX if r != G]), random.choice([r for r in SIX if r != L])
    for si in range(7):
        rs = ALL if si < 3 else SIX; ap = {r: 1 for r in rs}
        if si == guard: ap[gt] += 2
        if si == hinder: ap[ht] = max(0, ap[ht] - 1)
        pool = P1 if si < 3 else P2
        turns = [r for r in rs for _ in range(ap[r])]; random.shuffle(turns)
        for r in turns:
            av = [c for c in pool if c not in owner and can(c, r)]
            if not av: continue
            bad = [c for c in av if W[c].get(r, 0) >= .5]
            if "지하창고#2" in av and random.random() < .6: c = "지하창고#2"
            elif strategic and bad and random.random() < .6: c = random.choice(bad)
            else: c = random.choice(av)
            owner[c] = r
            if c == "지하창고#2": owner["지하창고#4"] = None
    for c, r in owner.items():
        if r and W[c].get(r, 0) > 0 and random.random() < hide: hidden.add(c)
        else: known.add(c)
    j = defaultdict(lambda: random.uniform(1 - noise, 1 + noise)); p = {r: 0. for r in SIX}
    mod = wmod or {}
    for c in known:
        for r, v in mod.get(c, W[c]).items(): p[r] += v * j[c]
    for i, (req, w) in enumerate(COMBOS):
        if req <= known:
            for r, v in w.items(): p[r] += v * j[i]
    for i, (w, pr, _) in enumerate(TESTIMONY):
        if random.random() < pr:
            for r, v in w.items(): p[r] += v * j["t%d" % i]
    if confess: p[M] += 2.5; p[B] += 1.5
    q = dict(p)
    for req, w in ELIM:
        if req <= known:
            for r, v in w.items(): q[r] -= v
    return owner, known, hidden, p, q

def vote(p, T=1.0):
    v = Counter()
    for r in SIX:
        o = [x for x in SIX if x != r]; mx = max(p[x] for x in o)
        v[random.choices(o, [math.exp((p[x] - mx) / T) for x in o])[0]] += 1
    t = v.most_common(); return None if len(t) > 1 and t[0][1] == t[1][1] else t[0][0]

def report(name, n=20000, T=1.0, **kw):
    R = [play(**kw) for _ in range(n)]
    pct = lambda c: " ".join(f"{r} {c[r]/n*100:.0f}%" for r in SIX)
    print(f"\n## {name} (n={n})")
    print("의심 1위     ", pct(Counter(max(x[3], key=x[3].get) for x in R)))
    print("트랩을 밝힘  ", pct(Counter(max(x[4], key=x[4].get) for x in R)))
    print("의심 합계    ", " ".join(f"{r} {sum(x[3][r] for x in R)/n:.1f}" for r in SIX))
    ex = Counter(vote(x[3], T) for x in R); print("모의 투표 처형", pct(ex), f"동률 {ex[None]/n*100:.0f}%")
    if name.startswith("기본"):
        un = Counter(c for x in R for c in W if c not in x[0]); print("못 연 단서 평균 %.1f장" % (sum(un.values())/n), [(c, f"{v/n*100:.0f}%") for c, v in un.most_common(4)])
        for k, req in TRUTH.items(): print("  진상 재료", k, f"{sum(req <= x[1] for x in R)/n*100:.0f}%")
        print("  진상 재료 네 묶음이 모두 공개", f"{sum(set().union(*TRUTH.values()) <= x[1] for x in R)/n*100:.0f}%")
        own = lambda c, r: sum(x[0].get(c) == r for x in R)/n*100
        print("  엘란트라가 직접 찾을 확률: 정찰 보고서 %.0f%%, 화이트클로 기록 %.0f%%, 폐기 작전 보고 %.0f%%, 셋 다 %.1f%%" % (own("왕좌의 방#5", E), own("무기고#1", E), own("문서고#4", E),
              sum(all(x[0].get(c) == E for c in ("왕좌의 방#5", "무기고#1", "문서고#4")) for x in R)/n*100))
        print("  오래된 투구를 누군가 찾음 %.0f%%, 발로그가 직접 찾음 %.0f%% / 펜던트를 말리스가 직접 찾음 %.0f%% / 단검을 슬리더가 직접 찾음 %.0f%%" % (sum("무기고#4" in x[0] for x in R)/n*100, own("무기고#4", B), own("왕좌의 방#7", M), own("문서고#6", L)))

# ---- 최종 전투: murdex-web/lib/utils/bastardsBattle.ts 와 같은 규칙 ----
BASE = {S: (33, 28), M: (28, 33), B: (33, 28), L: (32, 29), G: (34, 27), E: (31, 30)}
ITEMS = {"빛의 검": (4, [S]), "대지의 창": (3, [G, E]), "바람의 장검": (3, [B, E]), "물의 쌍검": (3, [L, E]), "마력석": (5, [M])}
def judge(x, own):
    e, a = BASE[x]; e += 3; el = False
    for it, h in own.items():
        v, ok = ITEMS[it]
        if h not in ok: continue
        if h == E: el = True
        elif h == x: e += 8 if it == "마력석" else 0 if it == "빛의 검" else v
        else: a += v
    if el:
        if x == E: e += 3
        else: a += 3
    return "A" if a <= e else "B"
def battle(weapon_right, stone_right, n=20000):
    out = {}
    for x in SIX:
        w = 0
        for _ in range(n):
            own = {it: (random.choice(ok) if random.random() < (stone_right if it == "마력석" else weapon_right) else X) for it, (v, ok) in ITEMS.items()}
            w += judge(x, own) == "A"
        out[x] = w / n
    return out

if __name__ == "__main__":
    random.seed(1)
    report("기본: 자기 불리 단서 80% 숨김, 무게 ±40%")
    report("조원에게 바로 말하는 규칙을 지킴: 숨김 30%", hide=.3)
    report("무게 ±20%", noise=.2)
    report("전략적 조사: 자기에게 불리한 단서를 먼저 엶", strategic=True)
    report("의심이 갈릴 때(투표 온도 3)", T=3.0)
    report("발로그가 말리스의 부탁이었다고 밝힘", confess=True)
    print("\n## 처형 대상별 엘드리치(판정 A) 승률")
    for w, m, t in ((0, 0, "무기·마력석 없음"), (0, 1, "말리스가 마력석만"), (.3, .4, "최근 플레이 수준: 무기 30%, 마력석 40%"), (.6, .6, "힌트가 통함: 각 60%"), (.9, .9, "거의 다 모음: 각 90%")):
        print(f"{t}: " + " ".join(f"{r} {v*100:.0f}%" for r, v in battle(w, m).items()))
