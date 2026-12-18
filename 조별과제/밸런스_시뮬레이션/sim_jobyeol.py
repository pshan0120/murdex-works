"""조별과제 역할 밸런스 시뮬레이션 (2026-12-18)

방법은 works/역할_밸런스_분석_방법.md 를 따른다.
조별과제는 단서마다 AP 값이 다르고(2~5), 선행 단서가 있어야 열리는 연쇄 단서가 많다.
그래서 템플릿의 "1 AP = 1장" 엔진을 AP 예산제와 연쇄 조건으로 바꿔 썼다.

실행: python sim_jobyeol.py
"""
import random, sys, statistics as st
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")

# =====================================================================
# 작품별 설정
# =====================================================================
ROLES = ["이준서", "한세린", "최도윤", "황기순"]
CULPRIT = "이준서"
ACCOMPLICE = None
HIDE_SELF_P = .8
HIDE_SELF_P_CULPRIT = .9
HAND_LIMIT = 4         # 손에 쥘 수 있는 단서 수. 꽉 차면 공개하거나 넘겨야 더 조사할 수 있다
MIN_HAND = 0           # 최소 보유 단서 수. 이 수 아래로는 공개할 수 없다(조별과제 현재 설정은 없음=0)
PEEK_AP = 3            # '뒷조사' 액션 AP
PEEK_P = .5            # 단계마다 쓸 확률
PEEK_SHARE_P = .8

STAGES = [("자료조사(1차)", 30), ("자료취합(2차)", 30)]   # 인당 AP

A = ROLES  # 누구나
def ex(*who):  # 그 역할만 빼고
    return [r for r in ROLES if r not in who]

# code: (단계, AP, 열람가능 역할, 선행조건(단서코드 리스트, 하나라도 공개되면 열림), {역할: 무게})
#   단계 None = 선행 단서가 열린 뒤부터 그 단계에서 조사 가능
CLUES = {
    # ---- 1차: 강의실(기본 공개, AP 0~2) ----
    "강의계획서": (0, 0, A, None, {}),
    "강의실1": (0, 2, A, None, {}),                       # 조원 이메일 명단
    "강의실2": (0, 2, A, None, {}),                       # 앞문 카드리더
    "강의실3": (0, 2, A, None, {"황기순": .25}),           # 뒷문 틈새 긁힌 자국
    "강의실4": (0, 2, A, None, {"이준서": .25}),           # 창문 살짝 열림
    "강의실5": (0, 2, A, None, {"한세린": .8}),            # 여성용 작은 장갑
    "강의실6": (0, 2, A, None, {}),                       # 발표용 PC 켜져 있음
    "발표자료1": (0, 1, A, None, {}),
    "발표자료2": (0, 1, A, None, {}),
    "발표자료3": (0, 1, A, None, {"황기순": .9}),          # 세로드립 고백 메시지
    "발표자료4": (0, 1, A, None, {"최도윤": .3}),          # 참고문헌 Often AI
    # ---- 1차: 인물 ----
    "준서1": (0, 3, ex("이준서"), None, {"이준서": .8}),    # 운동화에 눈, 크고 넉넉
    "준서2": (0, 5, ex("이준서"), None, {"이준서": .9}),    # 공군 정비, 높은 곳 작업
    "준서3": (0, 5, ex("이준서"), None, {"이준서": .6}),    # 조편성 때 자리 이동, 조장 자청
    "준서4": (0, 5, ex("이준서"), None, {"이준서": .2}),
    "세린1": (0, 3, ex("한세린"), None, {"한세린": .4}),    # 니코틴 패치
    "세린2": (0, 5, ex("한세린"), None, {"한세린": .3}),    # 원래 꼴초
    "세린3": (0, 5, ex("한세린"), None, {"한세린": .3}),
    "세린4": (0, 5, ex("한세린"), None, {"한세린": .6}),    # 학점에 관심 없음
    "도윤1": (0, 3, ex("최도윤"), None, {"최도윤": .7}),    # 눈 충혈, 코끝 붉음
    "도윤2": (0, 5, ex("최도윤"), None, {"최도윤": 1.2}),   # AI 채점 도입 소식
    "도윤3": (0, 4, ex("최도윤"), None, {"최도윤": .4}),
    "기순1": (0, 5, ex("황기순"), None, {"황기순": .9}),    # 컴공 신입생 단체사진 요청
    "기순2": (0, 5, ex("황기순"), None, {"황기순": .7}),    # 한세린 얘기할 때 달랐다
    "기순3": (0, 5, ex("황기순"), None, {"황기순": .5}),    # 백업 습관, 바탕화면 정리
    "기순4": (0, 5, ex("황기순"), None, {"황기순": .5}),    # 행정병, 문서 편집
    "기순5": (0, 3, ex("황기순"), None, {"황기순": .8}),    # 구두에 눈
    # ---- 1차: 장소 ----
    "복도1_1": (0, 3, A, None, {"이준서": .5, "황기순": .5}),  # 계단 젖은 발자국 구두+운동화
    "복도2_1": (0, 5, A, None, {"이준서": .3}),               # 정통과 과내 연애 금기
    "게시판1": (0, 3, A, None, {"최도윤": .4}),               # AI 칼럼
    "정통사무실": (0, 5, A, None, {"이준서": 1.0}),            # 옵튼AI 우수학생 추천
    "컴공동아리": (0, 5, A, None, {"한세린": .3}),             # 회비 미납
    "컴공게시판": (0, 3, A, None, {"최도윤": .4}),             # 개인과제→조별과제 변경
    "수학게시판": (0, 3, A, None, {"이준서": .5}),             # 옵튼AI 채용 공고

    # ---- 2차: 인물 ----
    "준서5": (1, 3, ex("이준서"), None, {"이준서": .5}),       # 운동화 물기 남음
    "세린5": (1, 5, ex("한세린"), None, {"한세린": .5}),       # 늘 두 번째, 질투
    "도윤4": (1, 3, ex("최도윤"), None, {"최도윤": -1.0}),     # 신발 깨끗 (후보에서 빠짐)
    "도윤5": (1, 5, ex("최도윤"), None, {"최도윤": 1.2}),      # 어학연수 AI 대필
    "기순6": (1, 3, ex("황기순"), None, {"황기순": .3}),       # 구두 마른 흔적, 굽 높음
    # ---- 2차: 장소 ----
    "복도3": (1, 4, A, None, {"한세린": .4}),                 # 단톡 로그
    "복도4": (1, 3, A, None, {"이준서": .8}),                 # 흙 발자국 컴공과 쪽
    "복도5": (1, 3, A, None, {}),                             # 발자국 말라감
    "게시판2": (1, 3, A, None, {"한세린": .2}),               # 학생주점 뒤 흡연
    "게시판3": (1, 3, A, None, {}),                           # 비품창고 관리 안내
    "학생회실": (1, 5, A, None, {}),                          # 졸업생 연락망 바인더
    "복도1층2": (1, 4, A, None, {}),                          # 원스탑 PC 로그인 화면
    "정통휴게실": (1, 5, ex("이준서"), ["복도1층2"], {"이준서": .9}),  # 2019 OT 사진
    "컴공휴게1": (1, 5, ["이준서", "황기순"], ["원스탑3", "원스탑2"], {"한세린": .3}),
    "컴공휴게2": (1, 5, ["이준서", "황기순"], ["원스탑3", "원스탑2"], {"한세린": 1.0, "최도윤": .4}),
    "컴공휴게3": (1, 5, A, ["원스탑3", "원스탑2"], {"최도윤": 1.3}),   # USB '세린선배'
    "수학휴게1": (1, 5, ex("황기순"), ["원스탑4"], {"황기순": 1.5}),   # 가방 속 몰래 찍은 사진
    "수학휴게2": (1, 5, ex("황기순"), ["원스탑4"], {"한세린": .4}),    # 2020 축제 사진
    # ---- 연쇄: 비품창고 (범인을 가리키는 핵심 경로) ----
    "복도1층1": (1, 3, A, None, {}),                          # 행정실 불 켜짐
    "행정실": (None, 5, A, ["복도1층1"], {}),
    "창고입구": (None, 5, A, ["행정실"], {"이준서": .4}),
    "창고내부": (None, 5, A, ["창고입구"], {"이준서": 1.0}),   # 사다리에 굳지 않은 흙
    # ---- 연쇄: 학생증 성적 조회 ----
    "원스탑1": (None, 2, A, ["복도1층2"], {"이준서": .3}),
    "원스탑2": (None, 2, A, ["복도1층2"], {"한세린": .5}),
    "원스탑3": (None, 2, A, ["복도1층2"], {"최도윤": 1.2}),    # 최근 접속 당일 18:05
    "원스탑4": (None, 2, A, ["복도1층2"], {"황기순": .1}),
    # ---- 연쇄: 전지혜 루머 ----
    "세린6": (None, 2, ["이준서", "최도윤"], ["세린5"], {"한세린": .4, "황기순": .3}),
    "세린7": (None, 2, ["이준서"], ["세린6"], {"한세린": 1.0, "이준서": .2}),
    "세린8": (None, 2, ["황기순"], ["세린5"], {"한세린": .3}),
    "졸업명단": (None, 2, A, ["수학휴게2", "학생회실"], {}),
    "졸업통화1": (None, 2, ex("황기순"), ["졸업명단"], {"황기순": .2}),
    "졸업통화2": (None, 2, ["한세린", "최도윤"], ["졸업통화1"], {"황기순": .8}),
}

# 단서 짝: (필요 단서 집합, 역할, 무게, 이 단계부터)
COMBOS = [
    ({"창고내부", "준서2"}, "이준서", 1.2, 1),        # 사다리 흙 + 공군 정비 경력
    ({"창고내부", "강의실4"}, "이준서", 1.0, 1),       # 사다리 + 열린 창문
    ({"준서1", "복도1_1"}, "이준서", .5, 0),           # 운동화 눈 + 계단 운동화 자국
    ({"기순5", "복도1_1"}, "황기순", .5, 0),           # 구두 눈 + 계단 구두 자국
    ({"발표자료3", "기순4"}, "황기순", .6, 0),         # 세로드립 + 문서 편집 솜씨
    ({"도윤2", "도윤5"}, "최도윤", .8, 1),             # AI 채점 도입 + AI 대필 전력
    ({"도윤2", "원스탑3"}, "최도윤", .9, 1),           # AI 채점 + 당일 18:05 접속
    ({"정통사무실", "수학게시판"}, "이준서", .6, 0),    # 추천 문서 + 채용 공고
    ({"세린7", "졸업통화2"}, "황기순", .5, 1),         # 루머의 출처가 인트라넷 글쓴이
    ({"졸업통화2", "강의실1"}, "황기순", .7, 1),       # 닉네임 '왕' + docking 이메일
    ({"컴공휴게2", "도윤1"}, "최도윤", .5, 1),         # 다이어리 + 울었던 흔적
    ({"정통휴게실", "세린7"}, "이준서", 1.5, 1),       # OT 사진 속 연인 + 루머 유포자
    ({"정통휴게실", "세린6"}, "이준서", .6, 1),        # OT 사진 + 전지혜 자퇴 언급
]

# 증언: (말하는 역할, 대상, 무게, 꺼낼 확률, 필요 단서, 설명)
TESTIMONY = [
    ("한세린", "황기순", .9, .9, set(), "한세린: 18:40~18:50 황기순이 강의실에서 고백했다"),
    ("한세린", "한세린", .4, 1.0, set(), "한세린: 내가 돌아가 발표자 노트 삭제를 처음 봤다"),
    ("한세린", "황기순", .6, .8, {"기순3"}, "한세린: PPT 아이콘 위치가 바뀌어 있었다"),
    ("황기순", "한세린", .8, .8, set(), "황기순: 17:40~17:50 한세린이 강의실로 들어갔다"),
    ("최도윤", "이준서", .8, .6, set(), "최도윤: 18:30~18:40 이준서가 급히 화장실로 들어갔다"),
    ("이준서", "최도윤", .7, .5, set(), "이준서: 18:35~18:40 복도에 최도윤이 서 있었다"),
    ("한세린", "이준서", .3, .7, set(), "한세린: 18:25~18:35 이준서가 휴게실에 왔다"),
    (None, "한세린", .3, 1.0, set(), "공지: 한세린이 단톡에 처음 알렸다"),
]

# 소거 추리: (필요 단서·증언, 빠지는 역할, 빼는 무게)
ELIMINATIONS = [
    ({"도윤4", "복도1_1"}, ["최도윤"], 1.2),       # 신발 깨끗 + 계단 자국은 구두와 운동화
    ({"창고내부", "창고입구"}, ["한세린", "최도윤", "황기순"], 1.2),  # 밖에서 사다리로 올라왔다
    ({"복도3"}, ["한세린"], .5),                   # 자기가 먼저 단톡으로 알렸다
]

# 범인 '고찰' 액션: 남의 동기를 끄집어낸다
ACTIONS = [
    dict(role="이준서", stage=0, name="고찰: 최도윤", ap=1, p=.7, add={"최도윤": .7}),
    dict(role="이준서", stage=0, name="고찰: 한세린", ap=1, p=.7, add={"한세린": .7}),
    dict(role="이준서", stage=0, name="고찰: 황기순", ap=1, p=.7, add={"황기순": .7}),
]

# 전략적 조사: 역할지에 먼저 열 이유가 적힌 단서
STRATEGIC_FIRST = {
    ("이준서", 1): ["복도1층1", "행정실", "창고입구", "창고내부"],   # 범인은 흔적을 먼저 확인하려 한다
    ("최도윤", 0): ["세린1", "세린2"],
    ("황기순", 0): ["세린1", "세린3"],
}
STRATEGIC_P = .8

PATHS = {
    "사다리 침입": ({"창고내부", "준서2"}, False),
    "흙 발자국": ({"복도4", "준서1"}, False),
    "전지혜 동기": ({"정통휴게실", "세린7"}, False),
}

# =====================================================================
# 엔진
# =====================================================================
R = ROLES


def openable(code, stage, known, holder):
    v = CLUES[code]
    if v[0] is not None and v[0] != stage:
        if v[0] is None or v[0] > stage:
            return False
        # 이전 단계 단서는 다음 단계에도 조사 가능
    if v[0] is not None and v[0] > stage:
        return False
    req = v[3]
    if req:
        return any(x in known or x in holder for x in req)
    return v[0] is not None


def run(policy="strategic", noise=0.0, action_scale=1.0, hide_scale=1.0, min_hand=None):
    mh = MIN_HAND if min_hand is None else min_hand
    holder, known, used = {}, set(), set()
    hand = defaultdict(list)          # 아직 공개하지 않고 손에 쥔 것
    got = defaultdict(list)           # 그 단계까지 집은 것 전부
    jit = defaultdict(lambda: random.uniform(1 - noise, 1 + noise)) if noise else None
    said = {i: random.random() < t[3] for i, t in enumerate(TESTIMONY)}
    snaps, peek_hits = [], 0

    def w_self(r, c):
        return CLUES[c][4].get(r, 0)

    def dump_one(r):
        """손이 꽉 찼을 때 한 장 공개한다. 자기에게 덜 불리한 것부터 낸다."""
        if len(hand[r]) <= mh:
            return False
        c = min(hand[r], key=lambda x: w_self(r, x))
        hand[r].remove(c); known.add(c)
        return True

    for si, (_, ap) in enumerate(STAGES):
        apl = {r: ap for r in R}
        peekers = []
        for r in R:
            if random.random() < PEEK_P:
                peekers.append(r); apl[r] -= PEEK_AP
        for a in ACTIONS:
            if a["stage"] == si and random.random() < a["p"] * action_scale and apl[a["role"]] >= a["ap"]:
                used.add(a["name"]); apl[a["role"]] -= a["ap"]
        progress = True
        while progress:
            progress = False
            order = R[:]; random.shuffle(order)
            for r in order:
                if len(hand[r]) >= HAND_LIMIT and not dump_one(r):
                    continue          # 손이 꽉 찼고 낼 수도 없다
                avail = [c for c, v in CLUES.items()
                         if c not in holder and apl[r] >= v[1] and r in v[2]
                         and openable(c, si, known | set(holder), holder)]
                if not avail:
                    continue
                c = None
                pref = [x for x in STRATEGIC_FIRST.get((r, si), []) if x in avail]
                if policy == "strategic" and pref and random.random() < STRATEGIC_P:
                    c = pref[0]
                c = c or random.choice(avail)
                holder[c] = r; got[r].append(c); apl[r] -= CLUES[c][1]
                hp = HIDE_SELF_P_CULPRIT if r == CULPRIT else HIDE_SELF_P
                if w_self(r, c) > 0 and random.random() < hp * hide_scale:
                    hand[r].append(c)          # 쥐고 있는다
                else:
                    known.add(c)
                progress = True
        # 단계 끝: 손에 남은 것 가운데 최소 보유분을 빼고는 토론 압박으로 낼 수 있다
        for r in R:
            keep = sorted(hand[r], key=lambda x: -w_self(r, x))[:mh]
            for c in list(hand[r]):
                if c in keep:
                    continue
                hp = HIDE_SELF_P_CULPRIT if r == CULPRIT else HIDE_SELF_P
                if w_self(r, c) > 0 and random.random() < hp * hide_scale:
                    continue
                hand[r].remove(c); known.add(c)
        for r in peekers:
            cand = [x for who in R if who != r for x in hand[who]]
            if cand:
                x = random.choice(cand)
                if random.random() < PEEK_SHARE_P and len(hand[holder[x]]) > mh:
                    hand[holder[x]].remove(x); known.add(x); peek_hits += 1
        snaps.append(dict(p=pressure(known, si, said, jit, False),
                          pe=pressure(known, si, said, jit, True),
                          unfound=[c for c, v in CLUES.items() if c not in holder and (v[0] == si or v[0] is None)]))
    hidden = {c for r in R for c in hand[r]}
    paths = {n: req <= known for n, (req, _) in PATHS.items()}
    return dict(snaps=snaps, acted=bool(used), paths=paths,
                held={r: len(got[r]) for r in R}, hidden=hidden, peek_hits=peek_hits,
                known=set(known), hand={r: list(hand[r]) for r in R})


def pressure(k, si, said, jit, elim):
    p = {r: 0.0 for r in R}
    J = (lambda key: jit[key]) if jit is not None else (lambda key: 1.0)
    for c in k:
        for r, v in CLUES[c][4].items():
            p[r] += v * J(c)
    for i, (req, r, w, s0) in enumerate(COMBOS):
        if si >= s0 and req <= k:
            p[r] += w * J(("combo", i))
    for i, (_, tgt, w, _, req, _) in enumerate(TESTIMONY):
        if said[i] and req <= k:
            p[tgt] += w * J(("t", i))
    if elim:
        for req, roles, w in ELIMINATIONS:
            if req <= k:
                for r in roles:
                    p[r] -= w
    return p


def top_rates(ps):
    top = Counter()
    for p in ps:
        mx = max(p.values()); t = [r for r in R if p[r] == mx]
        for r in t:
            top[r] += 1 / len(t)
    return top


def report(name, n=20000, **kw):
    res = [run(**kw) for _ in range(n)]
    print(f"\n######## {name} (n={n}) ########")
    for si, (sname, _) in enumerate(STAGES):
        t = top_rates([x["snaps"][si]["p"] for x in res])
        te = top_rates([x["snaps"][si]["pe"] for x in res])
        print(f"[{sname} 끝] 1위: " + "  ".join(f"{r} {t[r]/n*100:4.0f}%" for r in R))
        print(f"{'':>14} 소거 추리 해낸 경우: " + "  ".join(f"{r} {te[r]/n*100:4.0f}%" for r in R))
        mp = {r: st.mean(x["snaps"][si]["p"][r] for x in res) for r in R}
        print(f"{'':>14} 의심 합계 평균: " + "  ".join(f"{r} {mp[r]:4.1f}" for r in R))
        u = Counter(c for x in res for c in x["snaps"][si]["unfound"])
        print(f"{'':>14} 못 본 단서:", [(c, f"{v/n*100:.0f}%") for c, v in u.most_common(6)] or "없음")
    last = [x["snaps"][-1]["p"] for x in res]
    second, close = Counter(), 0
    for p in last:
        o = sorted(((v, r) for r, v in p.items() if r != CULPRIT), reverse=True)
        second[o[0][1]] += 1
        close += (p[CULPRIT] - o[0][0] < 1.0)
    print("범인 다음으로 의심받는 사람: " + "  ".join(f"{r} {second[r]/n*100:.0f}%" for r in R if r != CULPRIT)
          + f"  | 범인과 차이 1점 미만 {close/n*100:.0f}%")
    if ACTIONS:
        a = [x for x in res if x["acted"]]; b = [x for x in res if not x["acted"]]
        ta = top_rates([x["snaps"][-1]["p"] for x in a]) if a else Counter()
        tb = top_rates([x["snaps"][-1]["p"] for x in b]) if b else Counter()
        print(f"고찰 액션 사용 {len(a)/n*100:.0f}% | 마지막 단계 범인 1위: 쓴 판 {ta[CULPRIT]/max(len(a),1)*100:.0f}%, 안 쓴 판 {tb[CULPRIT]/max(len(b),1)*100:.0f}%")
    pr = {k: sum(x["paths"][k] for x in res) / n for k in PATHS}
    print("풀이 경로: " + " / ".join(f"{k} {v*100:.0f}%" for k, v in pr.items())
          + f" | 하나 이상 {sum(any(x['paths'].values()) for x in res)/n*100:.0f}%"
          + f" | 둘 이상 {sum(sum(x['paths'].values())>=2 for x in res)/n*100:.0f}%")
    print("보유 단서 평균: " + "  ".join(f"{r} {st.mean(x['held'][r] for x in res):.1f}" for r in R))
    h = Counter(c for x in res for c in x["hidden"])
    print("끝까지 숨겨진 단서:", [(c, f"{v/n*100:.0f}%") for c, v in h.most_common(6)],
          f"| 엿보기로 드러남 판당 {st.mean(x['peek_hits'] for x in res):.2f}개")


if __name__ == "__main__":
    random.seed(1)
    report("완전 랜덤", policy="random")
    report("전략적", policy="strategic")
    report("전략적, 무게 ±40%", policy="strategic", noise=.4)
    report("고찰 액션을 안 씀", policy="strategic", action_scale=0)
    report("참고: 아무도 숨기지 않음", policy="strategic", hide_scale=0)
    report("최소 보유 1장을 넣으면", policy="strategic", min_hand=1)
    report("최소 보유 2장을 넣으면", policy="strategic", min_hand=2)
