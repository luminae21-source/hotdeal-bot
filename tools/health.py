"""매일 이상 점검(봇) — 12/13 진우 '자동화하고 꼭 필요한 것만 토큰 사용'.
예전 Claude 07:00 이상 점검 · 09:00/22:30 정기 점검이 하던 숫자 비교를 코드로. 이상이 있으면 관리봇 DM + 실행 실패(빨간 X)로 끝남
-> Claude는 이 워크플로 마지막 실행이 실패일 때만 고치러 감(성공이면 토큰 0).
쓰는 것: metrics.json · cp_fail.json · events.json 크기 · hotdeal.yml 최근 24시간 실행 · 토스 쉐어링크 공지 날짜. 저장소에 아무것도 커밋하지 않음."""
import json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
TOSS_NOTICE, TOSS_NOTICE_SEEN = "https://sharelink-docs.toss.im/notice.md", "2026-12-23"  # 마지막으로 본 공지 날짜(새 공지면 진우에게)
EVENTS_MAX = 1_600_000  # 넘으면 봇이 events_old로 옮김 — 알림만


def get(url, token=None):
    h = {"User-Agent": "hotdeal-health", "Accept": "application/vnd.github+json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode()


def day_stats(day):
    """하루 metrics -> {('ch', tg): (글 수, 조회), ('shop', coupang): (글 수, 0)}. Threads 재게시(repost)는 뺌."""
    out = {}
    for r in day.get("rows", []):
        if r.get("ch") == "th" and r.get("kind") == "repost":
            continue
        for key in (("ch", r.get("ch")), ("shop", r.get("shop"))):
            n, v = out.get(key, (0, 0))
            out[key] = (n + 1, v + (r.get("views") or 0))
    return out


def check_metrics(m):
    """가장 최근 날 vs 그 전 7일 평균. 글 수·조회가 0이 되거나 절반 밑 = 이상. 토스 몰은 12/9부터 캡처 있는 날만이라 뺌."""
    days = sorted(m)[::-1]
    if len(days) < 4:
        return [], [f"metrics 날짜 {len(days)}개 — 비교 안 함"]
    d, prev = days[0], days[1:8]
    cur, past = day_stats(m[d]), [day_stats(m[x]) for x in prev]
    bad, info = [], [f"기준 날 {d} (비교 {prev[-1]}~{prev[0]})"]
    for key in sorted({k for p in past for k in p} | set(cur)):
        if key == ("shop", "toss") or not key[1]:
            continue
        n, v = cur.get(key, (0, 0))
        an = sum(p.get(key, (0, 0))[0] for p in past) / len(past)
        av = sum(p.get(key, (0, 0))[1] for p in past) / len(past)
        name = f"{key[1]} 글"
        if an >= 2 and (n == 0 or n < an / 2):
            bad.append(f"{name} {n}개 (7일 평균 {an:.1f})")
        if key[0] == "ch" and av >= 20 and v < av / 2:
            bad.append(f"{key[1]} 조회 {v} (7일 평균 {av:.0f})")
    if m[d].get("miss"):
        bad.append(f"miss {json.dumps(m[d]['miss'], ensure_ascii=False)[:200]}")
    x = [k for k, s in (m[d].get("igd") or {}).items() if str(s).startswith("❌")]
    (bad if len(x) >= 3 else info).append(f"인스타 못 나간 칸 {len(x)}개: {', '.join(x)}" if x else "인스타 칸 다 나감")
    info.append(f"팔로워 Threads {m[d].get('thf')} · 인스타 {m[d].get('igf')}")
    return bad, info


def check_runs(runs, now):
    """hotdeal.yml 최근 24시간: 실행 수(보통 ~96) · 실패 · 가장 긴 빈틈(tick 사슬 끊김)."""
    t = sorted(datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) for r in runs)
    t = [x for x in t if now - x <= timedelta(hours=24)]
    fail = sum(1 for r in runs if r.get("conclusion") == "failure" and now - datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) <= timedelta(hours=24))
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(t, t[1:])] + ([(now - t[-1]).total_seconds() / 60] if t else [])
    gap = max(gaps, default=24 * 60)
    bad = ([f"봇 실행 실패 {fail}번"] if fail >= 3 else []) + ([f"봇 실행 빈틈 최대 {gap:.0f}분(사슬 끊김?)"] if gap > 45 else []) \
        + ([f"봇 실행 24시간 {len(t)}번(보통 90번대)"] if len(t) < 60 else [])
    return bad, [f"봇 실행 24시간 {len(t)}번 · 실패 {fail} · 최대 빈틈 {gap:.0f}분"]


def check_cp_fail(cp, today):
    """어제 변환 실패 수 vs 지난주 같은 요일(목·금은 봇이 옛 실패를 몰아 다시 시도해서 원래 70~80개)."""
    cnt = lambda d: sum(1 for x in cp if d.isoformat() in x.get("f", []))
    y = today - timedelta(days=1)
    n, w = cnt(y), cnt(y - timedelta(days=7))
    return ([f"쿠팡 링크 변환 실패 어제 {n}개 (지난주 같은 요일 {w})"] if n > max(20, 2 * w) else []), [f"cp_fail 어제 {n} · 지난주 같은 요일 {w} · 전체 {len(cp)}"]


AI_PRICE = (3, 15)  # Sonnet 백만 토큰당 입력·출력 달러(어림 — hotdeal.AI_PRICE와 같게)


def check_ai(u, today):
    """어제 Claude API 호출·토큰(ai_use.json — 봇이 실행마다 더함): 합계·어림 달러·많이 쓴 곳 3개. 지난 7일 평균의 2배 넘으면 이상."""
    cost = lambda t: sum(i * AI_PRICE[0] + o * AI_PRICE[1] for _, i, o in t.values()) / 1e6
    y = (today - timedelta(days=1)).isoformat()
    if y not in u:
        return [], ["ai use 어제 기록 없음(12/13부터 모음)"]
    t = u[y]
    past = [cost(u[d]) for d in sorted(u) if d < y][-7:]
    top = sorted(t.items(), key=lambda kv: -(kv[1][1] * AI_PRICE[0] + kv[1][2] * AI_PRICE[1]))[:3]
    line = f"Claude API 어제 {sum(v[0] for v in t.values())}회 · 약 ${cost(t):.2f} · 많이 쓴 곳 " + ", ".join(f"{k} {v[0]}회" for k, v in top)
    avg = sum(past) / len(past) if len(past) >= 3 else 0
    return ([f"{line} (7일 평균 ${avg:.2f}의 2배↑)"] if avg and cost(t) > 2 * avg else []), [line]


def check_notice(text):
    ds = re.findall(r'update date="(\d{4}-\d{2}-\d{2})"', text)
    new = sorted(d for d in ds if d > TOSS_NOTICE_SEEN)
    return ([f"토스 쉐어링크 새 공지 {', '.join(new)} — {TOSS_NOTICE}"] if new else []), []


def selftest():
    row = lambda ch, shop, v=10, kind="deal": {"ch": ch, "shop": shop, "views": v, "kind": kind}
    norm = {"rows": [row("tg", "coupang")] * 6 + [row("th", "coupang", 30)] * 4}
    m = {f"2026-12-0{i}": norm for i in range(1, 9)} | {"2026-12-09": {"rows": [row("tg", "coupang")] * 6 + [row("th", "coupang", 30, "repost")] * 4, "miss": {}}}
    bad, _ = check_metrics(m)
    assert any(b.startswith("th 글 0개") for b in bad) and not any(b.startswith("tg") for b in bad), bad
    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    runs = [{"created_at": (now - timedelta(minutes=15 * i)).isoformat(), "conclusion": "success"} for i in range(96)]
    assert check_runs(runs, now)[0] == [], check_runs(runs, now)
    assert any("빈틈" in b for b in check_runs([r for i, r in enumerate(runs) if not 10 < i < 20], now)[0])
    cp = [{"f": ["2026-12-01"]}] * 70 + [{"f": ["2026-12-08"]}] * 72
    assert check_cp_fail(cp, datetime(2026, 12, 9).date())[0] == [] and check_cp_fail(cp[:5] + [{"f": ["2026-12-08"]}] * 30, datetime(2026, 12, 9).date())[0]
    assert check_notice('update date="2026-12-02"')[0] == [] and check_notice('update date="2027-01-05"')[0]
    u = {f"2026-12-0{i}": {"ai_pick": [90, 900000, 90000]} for i in range(1, 8)} | {"2026-12-08": {"ai_pick": [90, 900000, 90000], "ai_json_x": [400, 9000000, 900000]}}
    assert check_ai(u, datetime(2026, 12, 9).date())[0] and not check_ai(u, datetime(2026, 12, 8).date())[0]
    print("health selftest OK")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    now = datetime.now(timezone.utc)
    bad, info = [], []
    for name, fn in (("metrics", lambda: check_metrics(json.load(open("metrics.json")))),
                     ("cp_fail", lambda: check_cp_fail(json.load(open("cp_fail.json")), now.astimezone(KST).date())),
                     ("runs", lambda: check_runs(json.loads(get(f"https://api.github.com/repos/{os.environ.get('GITHUB_REPOSITORY', 'luminae21-source/hotdeal-bot')}/actions/workflows/hotdeal.yml/runs?per_page=100", os.environ.get("GH_TOKEN")))["workflow_runs"], now)),
                     ("ai", lambda: check_ai(json.load(open("ai_use.json")) if os.path.exists("ai_use.json") else {}, now.astimezone(KST).date())),
                     ("notice", lambda: check_notice(get(TOSS_NOTICE)))):
        try:
            b, i = fn()
            bad += b
            info += i
        except Exception as e:  # 한 칸이 못 읽혀도 나머지는 봄 — 못 읽은 것도 이상으로(조용히 넘어가지 않게)
            bad.append(f"{name} 확인 못 함: {type(e).__name__} {str(e)[:120]}")
    size = os.path.getsize("events.json")
    info.append(f"events.json {size / 1e6:.2f}MB" + (" (1.6MB 넘음 — 봇이 events_old로 옮길 차례)" if size > EVENTS_MAX else ""))
    head = f"🩺 이상 점검 {now.astimezone(KST):%m/%d %H:%M} — " + (f"이상 {len(bad)}개" if bad else "이상 없음")
    msg = "\n".join([head] + [f"❗ {b}" for b in bad] + [f"· {i}" for i in info])
    print(msg)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(msg.replace("\n", "  \n") + "\n")
    if bad and os.environ.get("TG_TOKEN") and os.environ.get("TG_ADMIN_ID"):
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/sendMessage",
                                   urllib.parse.urlencode({"chat_id": os.environ["TG_ADMIN_ID"], "text": msg[:4000]}).encode(), timeout=30)
        except Exception as e:
            print(f"관리봇 DM 실패 {type(e).__name__}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
