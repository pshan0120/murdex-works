"""#나를_좋아하는_사람에게 역할 밸런스 시뮬레이션 (2026-11-17, 같은 날 자기 불리 단서 숨김·엿보기 반영, D2·G2 약하게 조정, N10 추가, 옥상 열린 창 추가, M1 희철이 아들 추가, 박혜수 소거·정준희 짝 보정, 장면 3 허리띠 대사 삭제. 이전 정본 sim_narul_2026-11-17e.py)
2026-11-26 갱신(이전 정본 sim_narul_2026-11-17f.py): 조사 1단계 AP 9→10, D2를 경비원 증언 G10으로 바꿈(누구나 조사, 정형미가 집으면 숨길 수 있음은 그대로),
H3(박혜수 명함)·J2(정형미 서류 가방) 추가, 살해 장소를 불 꺼진 탕비실로 옮김(오살 추리 쉬워짐), 장면 3에 끈을 돌려 던지는 지시문 추가.
같은 날 "~에 대하여" 단서를 불리한 것으로 교체(H3 담뱃갑, J2 회장 알림, P7 젖은 소맷부리, H2 마카롱), D3 화장실 창 두 곳, R-1 열린 창 삭제·화단 돌 추가, 노형철 창은 소리 때문에 엶. 그 전에 J2 문구 약화("2013" 표지, W2와 셋이 모여야 뜻이 섬), A13 화분 조약돌, R-1 열린 창 위치(밸런스_테스트.md 9·10장).

방법: works/역할_밸런스_분석_방법.md
템플릿: works/역할_밸런스_시뮬레이션_템플릿.py 를 바탕으로, 이 작품에 필요한 것을 덧붙였다.
  - 공개 단서(AP 0, 단계 시작에 전원 공개)
  - 잠긴 단서(비밀번호를 풀어야 열림, 푼 확률과 풀 수 있는 역할)
  - AP만 쓰는 행동(엿보기, 경찰 신고)
  - 단계마다 바뀌는 무게(조사 2단계에서 창밖 투척이 드러나면 2층 안의 흔적은 힘이 빠지고, 바깥·뒤쪽 창 흔적은 힘이 세진다)
  - 게시판에서 찾는 사실(AP 없음, 찾을 확률)
  - 소거 추리의 "또는" 조건

2026-12-16 갱신(이전 정본 sim_narul_2026-12-03.py): 단계 구조를 지금 DB에 맞춤(조사 1·2단계 분리, 옥상, 조사 4단계, AP 5/4/0/2),
앞 단계에서 못 본 단서는 뒤에서도 조사, 비밀코드 단서는 AP 0, "○○에 대하여"가 아닌 단서는 본인도 조사,
1.5층#8(M1) 메모에서 "곁에 둔 사람"과 "희철이 아들"을 뺀 것을 반영.

실행: python sim_narul.py            (지금 메모)
      python sim_narul.py 옛M1       (고치기 전 메모, 같은 구조에서 비교용)
"""
import random, sys, statistics as st
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")

# =====================================================================
# 작품별 설정
# =====================================================================
PH, JH, YJ, NH, JJ = "박혜수", "정형미", "유정석", "노형철", "정준희"
ROLES = [PH, JH, YJ, NH, JJ]
CULPRIT = JH

# 조사 단계: (이름, 인당 AP). 조사 2단계(옥상)는 전체 공개 단서만 있다. 장면 3은 조사 2단계와 3단계 사이.
STAGES = [("조사 1단계", 5), ("조사 2단계", 4), ("조사 3단계(옥상)", 0), ("조사 4단계", 2)]   # 옥상 장면(벨트, 채찍)은 조사 4단계 결과에 들어간다
OLD_M1 = "옛M1" in sys.argv

# 단서: 코드 -> (단계, 조사 제한, 공개 단서 여부, {역할: 무게})
#   조사 제한: None / "NOT:역할"("○○에 대하여" 묶음은 본인 조사 불가) / "W"(잠긴 단서, LOCKS 참고)
CLUES = {
    # ---- 조사 1단계: 공개
    "A1": (0, None, True, {}),           # 시신(외형은 박혜수와 닮음, 오살 추리 재료)
    "D4": (0, None, True, {}),           # 층별 안내(진행 단서)
    # ---- 조사 1단계: 장소·사물
    "A2": (0, None, False, {PH: .5}),    # 창틀 꽁초(범행 시각)
    "A3": (0, None, False, {YJ: 1.0, JJ: .7}),   # 하도훈 PC(익명7315, 재입장) + 정준희에게 보내지 않은 메신저 글(2026-11-30)
    "A5": (0, None, False, {PH: 1.0}),   # 하도훈 휴대폰 18:20 수신
    "A6": (0, None, False, {PH: 1.0}),   # 등과 손목 자국(채찍 미끼)
    "B1": (0, None, False, {}), "B2": (0, None, False, {}), "B4": (0, None, False, {}),
    "B7": (0, None, False, {}),          # 문서고 관리 대장: 대장에만 있는 옛 서류 세 건(2026-11-26)
    "F1": (0, None, False, {}), "F2": (0, None, False, {}), "F3": (0, None, False, {}),  # 문서고 건물 도면 1층·2층·옥상(2026-11-27, AP 1, 조사하면 모두에게 공개)
    "C1": (0, None, False, {}),
    "C2": (0, None, False, {JJ: .5}),    # 창업 멤버 사진(정태호 생김새)
    "D1": (0, None, False, {NH: 1.5}),   # 회의실 창문 + 창틀 초록 페인트
    "G10": (0, None, False, {JH: .7, PH: .3}),  # 경비원 증언: 재떨이 꽁초 2개(옛 D2, 2026-11-18 증언으로 바꿈. 누구나 조사)
    "D3": (0, None, False, {JJ: .7, YJ: .5}),   # 1층 화장실 두 곳 창이 늘 조금 열려 있음(2026-11-26: 여자 정준희, 남자 유정석)
    "E1": (0, None, False, {PH: 1.5}),   # 2층 여자화장실 세면대
    "E2": (0, None, False, {}),          # 케이크
    "G6": (0, None, False, {PH: .5}),    # 하도훈 17:50 퇴근, 경비원 저녁
    "G7": (0, None, False, {PH: .5}),    # 퇴근 뒤 2층 불
    "G8": (0, None, False, {}), "G9": (0, None, False, {}),
    # ---- 조사 1단계: ○○에 대하여
    "H1": (0, "NOT:" + PH, False, {PH: 1.5}),
    "W1": (0, "W", False, {PH: 2.0}),
    "H3": (0, "NOT:" + PH, False, {PH: .7}),   # 핸드백 속 뜯지 않은 담뱃갑(2026-11-26 명함에서 바꿈)
    "J1": (0, "NOT:" + JH, False, {JH: 2.0}),
    "J2": (0, "NOT:" + JH, False, {JH: .6}),   # 휴대폰 잠금 화면 "회장님 · 20:21" 알림(2026-11-26 서류 가방에서 바꿈)
    "G2": (0, "NOT:" + JH, False, {JH: .7}),   # 2026-11-17 "한 시간도 안" 삭제, 1.5→0.7
    "A15": (0, "NOT:" + JH, False, {JH: 1.0}),
    "W2": (0, "W", False, {JH: 2.0}),
    "P7": (0, "NOT:" + YJ, False, {YJ: .8}),   # 젖은 소맷부리(2026-11-26 통화 기록에서 바꿈, 박혜수 H1과 겹쳐 보임)
    "A7": (0, "NOT:" + YJ, False, {YJ: 1.0}),
    "A10": (0, "NOT:" + YJ, False, {YJ: 1.5}),
    "A13": (0, "NOT:" + YJ, False, {YJ: 1.0}), # 화분 흙 위 조약돌(둔기 미끼, 2026-11-26 조약돌 추가 .5→1.0, 창밖 투척 뒤에도 유지)
    "G3": (0, "NOT:" + NH, False, {NH: .3}),   # 하도훈이 탕비실 창으로 주차장 쪽에 꽁초를 튕김(2026-11-30, 옛 "유정석 차 15시")
    "W3": (0, "W", False, {YJ: 1.0}),
    "A9": (0, "NOT:" + NH, False, {NH: 1.6}),   # +"단체방 그 글… 22일 조사 때 형철이한테 물어볼까"(2026-11-26)
    "A12": (0, "NOT:" + NH, False, {NH: .5}),  # 텀블러(둔기 미끼)
    "G4": (0, "NOT:" + NH, False, {NH: 1.0}),
    "H2": (0, "NOT:" + NH, False, {NH: .6}),   # 서랍의 리본 묶은 마카롱 상자(2026-11-26 팔꿈치 페인트에서 바꿈)
    "W4": (0, "W", False, {NH: 1.5}),
    "A8": (0, "NOT:" + JJ, False, {JJ: 2.0}),   # +"2008년 영업본부 인사 자료. 정태호 상무 퇴직. 정 씨라서?"(2026-11-26)
    "A11": (0, "NOT:" + JJ, False, {JJ: 1.0}), # 공구상자(둔기 미끼)
    "B6": (0, "NOT:" + JJ, False, {JJ: 1.0}),
    "G5": (0, "NOT:" + JJ, False, {JJ: 1.0}),
    "W5": (0, "W", False, {JJ: 1.5}),
    # ---- 조사 2단계(옥상): 전부 공개
    "R-1": (1, None, True, {}), "R-2": (1, None, True, {}), "R-3": (1, None, True, {}), "R-4": (1, None, True, {}),
    # ---- 조사 3단계
    "M6": (2, None, False, {}), "N2": (2, None, False, {}), "N3": (2, None, False, {}),
    "N4": (2, None, False, {}),
    "M3": (2, None, False, {PH: .3}),
    "N6": (2, None, False, {YJ: .5}),    # 한결안전관리 대표 유희철
    "M1": (2, None, False, {JH: 1.0, YJ: .7}),   # 소방수, 희철이 곁에 둔 한 사람 + "희철이 아들도 재작년에 입사"(2026-11-17)
    "N7": (2, None, False, {PH: .5}),    # "박 실장에게 말함"
    "N8": (2, None, False, {}),
    "N10": (2, None, False, {NH: 1.0}),  # 여문혁의 일지 한 장: 하도훈이 여문혁 서랍을 뒤짐(2026-11-17 추가)
    "M8": (2, None, True, {}),
}

# 단계별 무게 배수: 조사 2단계에서 창밖 투척(R-1)이 드러난 뒤의 해석 변화
STAGE_MULT = {
    2: {"H1": .8, "E1": .8,   # 2026-11-17 보정: 피를 씻은 흔적은 창밖 투척 뒤에도 수상하다
        "A5": .6, "A2": .5, "G6": .5, "G7": .5,
        "A11": 0, "A12": 0,   # A13 조약돌은 "내리친 뒤 창밖으로 떨어뜨렸다"는 착각이 남아 그대로 둔다(2026-11-26)
        "D1": 1.4, "D3": 1.4, "J1": 1.5, "G2": 1.3, "G10": 1.3},
}
STAGE_MULT[3] = STAGE_MULT[2]

# 잠긴 단서: 코드 -> (조사 1단계 안에 번호를 풀 확률, 풀 수 있는 역할)
LOCKS = {
    "W1": (.45, [JH, YJ, NH, JJ]),   # 실마리 "2003 영업본부 워크숍" -> 게시판 R4
    "W2": (.35, [PH, YJ, NH, JJ]),   # "은사님" -> R29, R14/R16, R1/R2
    "W3": (.35, [PH, JH, NH, JJ]),   # 케이크 스티커 -> R7(유희철 득남)
    "W4": (.55, [YJ, JJ]),           # "팀장님 것" -> T1(사료관리팀 전용)
    "W5": (.30, [PH, JH, YJ, NH]),   # "아빠" -> 정태호 -> R1/R2, R4
}

# 숨김(2026-11-17 사용자 지정): 찾은 사람 자신에게 불리한 단서(그 역할 무게 > 0)는 숨길 가능성이 높다.
#   "○○에 대하여"는 본인이 못 집으므로 자연히 공개된다. 이 작품에는 조사 즉시 전원 공개되는 단서가 없다.
HIDE_SELF_P = .8
HIDE_SELF_P_CULPRIT = .9
# 엿보기(어깨너머로 보기): (역할들, 단계, 쓸 확률). AP 1, 남이 숨긴 단서 하나를 보고 PEEK_SHARE_P로 공개.
PEEKS = [([PH, JH, YJ, NH, JJ], 1, .8)]
PEEK_SHARE_P = .8

# AP만 쓰는 행동: (역할들, 단계, 쓸 확률)
AP_SINKS = [
    ([YJ], 0, .5), ([NH], 0, .5), ([JJ], 0, .5),  # 경찰 신고
]

# 게시판에서 찾는 사실: (이름, 대상, 무게, 찾을 확률, 적용 시작 단계)
BOARD = [
    ("R8·R9·R29 정형미의 던지기 이력과 장학생", JH, .5, .7, 2),
    ("R14·R16 유희철 팀으로 옮긴 정형미", JH, .3, .7, 3),   # M1과 합쳐질 때 뜻이 선다(짝에서 셈)
    ("R25 익명7315 뒷담화", YJ, .3, .8, 0),
    ("R31 익명7315 사유서·경찰서 조롱", YJ, .5, .7, 0),   # 2026-11-30 유정석 겉보기 동기 보강
]

# 단서 짝: (필요 단서 집합, 역할, 무게, 이 단계부터)
COMBOS = [
    ({"A5", "W1"}, PH, 1.0, 0),          # 18:20 통화(2026-12-03부터 번호 4125/2916로 맞춤, 하도훈 번호는 사료관리팀 셋이 앎)
    ({"H1", "E1"}, PH, .5, 0),
    ({"A3", "A10"}, YJ, .5, 0),
    ({"A3", "BOARD:R31 익명7315 사유서·경찰서 조롱"}, YJ, .5, 0),   # 하도훈이 쓴 그 글을 유정석이 알았다(2026-11-30)          # 7315 = 하도훈, 유정석이 알고 있었음
    ({"H2", "A8"}, NH, .5, 0),           # 마카롱 + "형철이 말에는 잘 웃는다": 같은 신입에게 마음 쓰던 사이(2026-11-26)
    ({"H3", "G10"}, PH, .3, 0),          # 뜯지 않은 담뱃갑 + 꽁초 두 개(2026-11-26)
    ({"P7", "H1"}, YJ, .3, 0),           # 둘 다 젖은 소매: 누가 피를 씻었나(2026-11-26)
    ({"R-1", "G3"}, NH, .3, 2),          # 하도훈이 노형철 차에 뭔가 던졌다는 오해(2026-11-30, 차 주인 유정석→노형철)
    ({"R-1", "G4"}, NH, .3, 2),          # 차 + 이틀 전 다툼: 홧김에(2026-11-30)
    ({"A1", "A2", "R-1"}, JH, .5, 2),    # 창가의 사람을 박혜수로 착각했을 수 있다(2026-11-26 불 꺼진 탕비실이 장면 1에 공개돼 .3→.5)
    ({"A15", "W2"}, JH, .3, 0),          # 하도훈이 17:50에 본 "고충 상담 기록" + 노트북 2013년 고충 상담 기록(2026-11-26 J2 교체 뒤)
    ({"J1"}, JH, .6, 3),                 # 장면 3: 허리띠 쓸린 자국(지시문에만, 2026-11-17 1.0→0.6) + 마스크 자국
    ({"B6", "N3"}, JJ, .5, 3),           # 2008년 영업본부 인사 자료 = 정태호 퇴직 → 하도훈이 정준희의 정체에 다가감
    ({"B6", "N3", "C2"}, JJ, .3, 3),
    ({"W5", "N3"}, JJ, .3, 3),
    ({"M1", "BOARD:R14·R16 유희철 팀으로 옮긴 정형미"}, JH, 1.0, 3),   # R14·R16(정형미가 그 밑으로 옮김)을 찾은 판
    ({"W1", "M1"}, JH, .5, 3),           # 점검비를 캐는 박혜수 + "그 돈이 어디로 나가는지 캐는 사람이 다음 차례다": 노린 사람은 박혜수(2026-12-03)
    ({"M1", "W3"}, YJ, .8, 3),           # 곁에 둔 사람 = 희철이 아들?
    ({"M1", "A7"}, YJ, .4, 3),
    ({"W3", "N6"}, YJ, .5, 3),           # 아버지가 한결안전관리 대표
    ({"D3"}, JJ, .4, 2),                 # 창밖 투척 뒤: 탕비실 창 가까이 열린 화장실 창(도면, 2026-11-26)
    ({"D3"}, YJ, .3, 2),
    ({"A13", "R-1"}, YJ, .4, 2),         # 안에서 내리친 조약돌을 창밖 화단에 떨어뜨렸다는 가설(2026-11-30 "자기 차" 부분이 빠져 .7→.4)
    ({"N10", "A9"}, NH, .5, 3),          # 하도훈이 수첩과 노형철 서랍을 캐고 다님
    ({"N10", "W4"}, NH, .5, 3),          # 수첩이 지금 노형철 서랍에 있음
    ({"A9", "W4"}, NH, .5, 0),           # 하도훈이 고백글 출처를 조사 자리에서 꺼내려 함 + 서랍 속 수첩(2026-11-26)
    ({"A3", "A8"}, JJ, .5, 0),           # 보내지 않은 트집 글 + 짝사랑 수첩: 들킬까 봐 입을 막았다는 오해(2026-11-30)
    ({"A8", "A5"}, PH, .3, 0),           # 수첩의 "그 사람한테는 그만하자고" + 18:20 통화: 버림받을 처지(2026-11-30)
    ({"A8", "W5"}, JJ, .5, 0),           # 하도훈이 정태호를 짚음 + 사물함의 아버지 사진(2026-11-26)
    ({"A8", "C2"}, JJ, .3, 0),
    ({"B6", "B7"}, JJ, .4, 0),           # 정준희가 찾던 2008년 자료가 대장에만 있는 그 서류(2026-11-26)
    ({"B6", "B7", "N3"}, JJ, .4, 3),     # 1.5층에서 그 원본(정태호 퇴직)이 나옴: 왜 그 서류를 찾았나(2026-11-26)
    ({"D3"}, JJ, .8, 2),                 # 체구가 아주 작은 사람만 드나드는 화장실 창 + 정준희 외형(2026-11-26)
    ({"D3"}, JH, .3, 2),
]

# 역할지 속 증언·공지 사실: (말하는 역할 또는 None, 대상, 무게, 꺼낼 확률, 필요 단서, 적용 시작 단계, 설명)
TESTIMONY = [
    (JH, PH, 1.0, .8, set(), 0, "정형미: 박혜수가 흡연구역에 없었다(왜 찾았는지 되물을 수 있어 0.8)"),
    (None, PH, .3, 1.0, set(), 0, "공지: 박혜수 19:55 '담배' 외출"),
    (None, JH, .3, 1.0, set(), 0, "공지: 정형미 20:00 '담배' 외출"),
    (None, NH, .5, 1.0, set(), 0, "공지: 20:00~20:08 회의실에 노형철 혼자"),
    (None, JJ, .3, 1.0, set(), 0, "공지: 정준희 시신 첫 발견"),
    (None, JJ, .6, 1.0, set(), 0, "공지: 정준희가 올라가고 1~2분 뒤 비명(사무실에 들러 가방을 챙김, 2026-11-26)"),
    (JJ, YJ, .5, 1.0, set(), 0, "정준희: 돌아올 때 계단 쪽이 비어 있었다"),
    (YJ, JH, .8, 1.0, {"G10"}, 0, "유정석: 18:36 정형미와 둘이 피웠다 + G10 꽁초 두 개 → 20:00 담배는 거짓"),
    (YJ, PH, .3, 1.0, {"G10"}, 0, "같은 짝: 박혜수의 19:55 담배도 거짓"),
    (JJ, YJ, .8, 1.0, set(), 0, "정준희 증언 + 유정석 본인의 통화 시각: 20:04~20:08 아무도 못 봄(2026-11-26 통화 기록 단서 삭제)"),
    (NH, NH, .5, .7, set(), 2, "노형철: 소리가 나서 회의실 창을 열고 내다봄, 사건 창 바로 아래(2026-11-26)"),
    (JJ, YJ, -.8, .9, set(), 0, "정준희: 화장실에 있을 때 옆 남자화장실에서 물소리(유정석 이야기를 받쳐 줌, 2026-11-26)"),
    (YJ, NH, 1.0, .9, set(), 2, "유정석: 20:07쯤 회의실 쪽에서 창문 닫히는 소리(여는 소리는 못 들음). 창 밖으로 넘어갔다 왔나(2026-11-26)"),
    (None, PH, 1.0, 1.0, set(), 3, "장면 3: 박혜수 핸드백의 채찍(노형철의 채찍 소리와 이어짐)"),
    (None, JH, .3, 1.0, set(), 3, "장면 3: 정형미 허리띠 가운데의 쓸린 자국(지시문에만, 2026-11-17 0.5→0.3)"),
    (NH, JH, .4, .8, {"J1"}, 3, "장면 3: 끈을 돌려 던지는 소리가 노형철이 들은 채찍 같은 소리와 겹침 + 마스크 자국 → 끈으로 돌을 돌려 던졌다(2026-11-26)"),
]

# 소거 추리: (필요 단서 집합들의 목록 중 하나라도, 빠지는 역할들, 빼는 무게, 적용 시작 단계)
ELIMINATIONS = [
    ([{"R-1", "H1"}, {"R-1", "E1"}], [PH], 1.0, 2),   # 창밖 투척 + 2층에 있었던 흔적(언제 있었는지는 본인이 말하기 전까지 모름, 2026-11-17 2.0→1.0)
]

# 지금 DB의 단계 (0=조사 1단계, 1=조사 2단계, 2=옥상, 3=조사 4단계)
STAGE_OF = {c: 0 for c in CLUES}
for _c in "H1 W1 J1 G2 A15 W2 P7 A10 A13 G3 W3 A12 G4 W4 A11 B6 G5 W5 D4 G7 G9 H2 H3 J2".split():
    STAGE_OF[_c] = 1
for _c in "R-1 R-2 R-3 R-4".split():
    STAGE_OF[_c] = 2
for _c in "M6 N2 N3 N4 M3 N6 M1 N7 N8 M8 N10".split():
    STAGE_OF[_c] = 3
# 본인만 못 보는 단서("○○에 대하여"). 길성중 증언과 하도훈에 대하여는 누구나 조사한다.
SELF_LOCKED = set("H1 H3 J1 J2 P7 A10 A13 A12 H2 A11 B6".split())
for _c, (_s, _own, _pub, _w) in list(CLUES.items()):
    if _own != "W":
        _own = _own if _c in SELF_LOCKED else None
    CLUES[_c] = (STAGE_OF[_c], _own, _pub or _c == "A5", _w)   # A5는 AP 0

if not OLD_M1:
    # 메모만으로는 사람이 드러나지 않는다. 지출 결의서(M3)와 사업자등록증(N6)까지 맞춰야 유희철에 닿는다.
    CLUES["M1"] = (3, None, False, {})
    COMBOS[:] = [c for c in COMBOS if "M1" not in c[0] or c[0] == {"W1", "M1"}]
    COMBOS.append(({"M1", "M3", "N6", "BOARD:R14·R16 유희철 팀으로 옮긴 정형미"}, JH, .6, 3))  # 유희철이 소방수, 정형미는 그 밑
    COMBOS.append(({"M1", "M3", "N6", "W3"}, YJ, .3, 3))                                   # 아버지가 소방수

# 전략적 조사: (역할, 단계) -> 먼저 고르는 단서(역할지에 이유가 있는 것)
STRATEGIC_FIRST = {(YJ, 0): ["C2"], (JJ, 0): ["C2"]}   # 아버지의 흔적
STRATEGIC_P = .8

# 풀이 경로: 이름 -> 필요 단서 집합(게시판 사실은 "BOARD:이름")
PATHS = {
    "투석구(J1+허리띠+R-1)": {"J1", "R-1"},
    "알리바이(G10+G2)": {"G10", "G2"},
    "정체(M1+R14·R16)": {"M1", "BOARD:R14·R16 유희철 팀으로 옮긴 정형미"},
}
if not OLD_M1:
    PATHS["정체(M1+R14·R16)"] = {"M1", "M3", "N6", "BOARD:R14·R16 유희철 팀으로 옮긴 정형미"}

# =====================================================================
# 엔진
# =====================================================================
R = ROLES


def can(code, r, cracked):
    own = CLUES[code][1]
    if own is None:
        return True
    if own == "W":
        return code in cracked and r in cracked[code]
    return r != own.split(":")[1]


def run(policy="strategic", noise=0.0, lock_scale=1.0, hide_scale=1.0):
    holder, known, hidden = {}, set(), set()
    peek_hits = 0
    hand = defaultdict(list)
    jit = defaultdict(lambda: random.uniform(1 - noise, 1 + noise)) if noise else None
    said = [random.random() < t[3] for t in TESTIMONY]
    board = {b[0] for b in BOARD if random.random() < b[3]}
    snaps = []
    cracked_all = {}
    for si, (_, ap) in enumerate(STAGES):
        for c, v in CLUES.items():
            if v[0] == si and v[2]:
                known.add(c)
        # 잠긴 단서: 이 단계에서 언제 누가 푸는지
        crack_round, cracked = {}, dict(cracked_all)
        for w, (p, who) in LOCKS.items():
            if CLUES[w][0] == si and random.random() < min(1, p * lock_scale):
                crack_round[w] = (random.randint(1, max(ap, 1)), who)
        picked = []
        sinks = []
        for roles, s, p in AP_SINKS:
            if s == si:
                for r in roles:
                    if random.random() < p:
                        sinks.append((r, random.randint(1, max(ap, 1))))
        apl = {r: ap for r in R}
        peek_plan = {r: random.randint(1, max(ap, 1)) for roles, s_, p in PEEKS if s_ == si
                     for r in roles if random.random() < p}
        peekers = []
        for rd in range(1, ap + 1):
            for w, (cr, who) in crack_round.items():
                if cr == rd:
                    cracked[w] = cracked_all[w] = who
                    opener = random.choice(who)      # 비밀코드 단서는 AP 0
                    holder[w] = opener; hand[opener].append(w); picked.append(w)
            order = R[:]; random.shuffle(order)
            for r in order:
                if apl[r] <= 0:
                    continue
                if peek_plan.get(r) == rd:
                    peekers.append(r); apl[r] -= 1; continue
                sk = next((x for x in sinks if x[0] == r and x[1] <= rd), None)
                if sk:
                    sinks.remove(sk); apl[r] -= 1; continue
                avail = [c for c, v in CLUES.items() if v[0] <= si and v[1] != "W" and not v[2] and c not in holder and can(c, r, cracked)]
                if not avail:
                    continue
                c = None
                if policy == "strategic":
                    pref = [x for x in STRATEGIC_FIRST.get((r, si), []) if x in avail]
                    if pref and random.random() < STRATEGIC_P:
                        c = pref[0]
                c = c or random.choice(avail)
                holder[c] = r; hand[r].append(c); picked.append(c); apl[r] -= 1
        for c in picked:
            r = holder[c]
            hp = HIDE_SELF_P_CULPRIT if r == CULPRIT else HIDE_SELF_P
            if CLUES[c][3].get(r, 0) > 0 and random.random() < hp * hide_scale:
                hidden.add(c)
            else:
                known.add(c)
        for r in peekers:
            cand = [c for c in hidden if holder[c] != r]
            if cand:
                c = random.choice(cand)
                if random.random() < PEEK_SHARE_P:
                    hidden.discard(c); known.add(c); peek_hits += 1
        snaps.append(dict(p=pressure(known, board, si, said, jit, False),
                          pe=pressure(known, board, si, said, jit, True),
                          unfound=[c for c, v in CLUES.items() if v[0] == si and c not in holder and not v[2]]))
    kb = known | {"BOARD:" + b for b in board}
    paths = {n: req <= kb for n, req in PATHS.items()}
    return dict(snaps=snaps, paths=paths, held={r: len(hand[r]) for r in R}, known=known,
                hidden=set(hidden), holder=dict(holder), peek_hits=peek_hits)


def pressure(k, board, si, said, jit, elim):
    p = {r: 0.0 for r in R}
    J = (lambda key: jit[key]) if jit is not None else (lambda key: 1.0)
    mult = STAGE_MULT.get(si, {})
    kb = k | {"BOARD:" + b for b in board}
    for c in k:
        for r, v in CLUES[c][3].items():
            p[r] += v * mult.get(c, 1) * J(c)
    for i, (req, r, w, s0) in enumerate(COMBOS):
        if si >= s0 and req <= kb:
            p[r] += w * J(("combo", i))
    for i, t in enumerate(TESTIMONY):
        who, tgt, w, prob, req, s0, _ = t
        if si >= s0 and said[i] and req <= k:
            p[tgt] += w * J(("t", i))
    for name, tgt, w, prob, s0 in BOARD:
        if si >= s0 and name in board:
            p[tgt] += w * J(("b", name))
    if elim:
        for alts, roles, w, s0 in ELIMINATIONS:
            if si >= s0 and any(a <= k for a in alts):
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
        avg = {r: st.mean(x["snaps"][si]["p"][r] for x in res) for r in R}
        print(f"[{sname} 끝] 1위: " + " ".join(f"{r} {t[r]/n*100:.0f}%" for r in R)
              + " | 소거 추리 해낸 경우: " + " ".join(f"{r} {te[r]/n*100:.0f}%" for r in R))
        print("   의심 합계 평균: " + " ".join(f"{r} {avg[r]:.1f}" for r in R))
        u = Counter(c for x in res for c in x["snaps"][si]["unfound"])
        print("   못 본 단서:", [(c, f"{v/n*100:.0f}%") for c, v in u.most_common(7)])
    last = [x["snaps"][-1]["pe"] for x in res]
    second = Counter(); close = 0
    for p in last:
        o = sorted(((v, r) for r, v in p.items() if r != CULPRIT), reverse=True)
        second[o[0][1]] += 1
        close += (p[CULPRIT] - o[0][0] < 1.0)
    print("마지막(소거 추리 포함) 범인 다음 후보: " + " ".join(f"{r} {second[r]/n*100:.0f}%" for r in R if r != CULPRIT)
          + f" | 범인과 차이 1점 미만 {close/n*100:.0f}%")
    pr = {k: sum(x["paths"][k] for x in res) / n for k in PATHS}
    anyp = sum(any(x["paths"].values()) for x in res) / n
    two = sum(sum(x["paths"].values()) >= 2 for x in res) / n
    print("풀이 경로: " + " / ".join(f"{k} {v*100:.0f}%" for k, v in pr.items()) + f" | 하나 이상 {anyp*100:.0f}% | 둘 이상 {two*100:.0f}%")
    print("보유 단서 평균: " + " ".join(f"{r} {st.mean(x['held'][r] for x in res):.1f}" for r in R))
    h = Counter(f"{c}({x['holder'][c]})" for x in res for c in x["hidden"])
    print("끝까지 숨겨진 단서(쥔 사람):", [(c, f"{v/n*100:.0f}%") for c, v in h.most_common(10)],
          f"| 엿보기로 드러난 단서 판당 {st.mean(x['peek_hits'] for x in res):.2f}개")
    unf0 = [len([c for c in x["snaps"][0]["unfound"] if CLUES[c][1] != "W"]) for x in res]
    print(f"조사 1단계 잠기지 않은 단서 미조사: 0개 {unf0.count(0)/n*100:.0f}%, 1개 이하 {sum(v<=1 for v in unf0)/n*100:.0f}%")
    return res


def contributions(si, n=5000, policy="strategic"):
    """단계 si 끝에서 역할별 의심을 만드는 단서·증언의 평균 기여"""
    tot = defaultdict(float)
    for _ in range(n):
        x = run(policy)
        k = {c for c in x["known"] if CLUES[c][0] <= si}
        mult = STAGE_MULT.get(si, {})
        for c in k:
            for r, v in CLUES[c][3].items():
                tot[(r, c)] += v * mult.get(c, 1) / n
    return tot


if __name__ == "__main__":
    random.seed(1)
    report("완전 랜덤", policy="random")
    report("전략적", policy="strategic")
    report("전략적, 무게 ±20%", policy="strategic", noise=.2)
    report("전략적, 무게 ±40%", policy="strategic", noise=.4)
    report("번호를 잘 푸는 팀(잠긴 단서 확률 x1.8)", policy="strategic", lock_scale=1.8)
    report("번호를 못 푸는 팀(x0.5)", policy="strategic", lock_scale=.5)
    report("참고: 아무도 숨기지 않음(1장 가정)", policy="strategic", hide_scale=0)
