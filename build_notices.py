"""취업진로포털 공지사항 수집 → docs/notices/index.html, docs/notices/notices.json 생성.

송출 주소: https://dogandcatsaveme.github.io/CNUCAREER_iptv1/notices/

사용법:
  python build_notices.py           # 실제 수집
  python build_notices.py --sample  # 예시 데이터로 화면만 확인

종료 코드: 0 정상, 1 항목 0건, 2 수집 실패(세션 만료 등 → 지난번 데이터 사용)
"""
import argparse
import json
import sys
from datetime import date, timedelta

from build import CACHE, DOCS, ROOT, STATE, WEEKDAYS, collect_source, embed_assets, log, qr_svg
from build_programs import poster_data

OUT = DOCS / "notices"
# 본문 그림 원본은 cache에 두고 페이지에는 data URI로 넣는다 (IPTV에서 별도 그림 파일이 깨지는 문제 때문)
IMAGES = CACHE / "notice_images"


def sample_items():
    t = date.today()
    d = lambda n: (t + timedelta(days=n)).isoformat()  # noqa: E731
    rows = [
        (True, "재학생 전체", "2026년 전남대학교 진로취업지원 현황조사 참여 요청(~12.11.까지)", "진로취업지원실", d(-21), d(11),
         "전남대학교 진로취업지원실에서는 학생 여러분에게 질 높은 진로·취업 지원 서비스를 제공하기 위해 현황조사를 실시합니다.\n▶ 조사 기간 : 11월 9일(월) ~ 12월 11일(금)"),
        (False, "한국섬진흥원", "2026년도 제4차 신규직원 채용 공고", "취업지원실", d(0), "", ""),
        (False, "인하대학교", "한국생산성본부와 함께하는 \"AI전환(AX) 맞춤형 취업 아카데미\"", "취업지원실", d(0), "",
         "AI 전환 분야 취업을 준비하는 청년을 위한 맞춤형 교육 과정입니다.\n교육비 전액 무료, 수료 후 채용 연계."),
    ]
    return [dict(id=f"s{i}", seq=str(i), pinned=p, org=o, title=ti, full_title=f"[{o}] {ti}", writer=w,
                 date=dt, due=due, body=b, image="", url="https://capd.jnu.ac.kr/Board/Board.aspx?BoardID=2")
            for i, (p, o, ti, w, dt, due, b) in enumerate(rows)]


def select(items, max_items):
    today = date.today().isoformat()
    live = [x for x in items if not (x.get("due") and x["due"] < today)]
    # 고정 공지 먼저, 그다음 최신 글 순
    pinned = [x for x in live if x.get("pinned")]
    rest = sorted((x for x in live if not x.get("pinned")), key=lambda x: (x.get("date") or "", int(x.get("seq") or 0)), reverse=True)
    return (pinned + rest)[:max_items]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="예시 데이터로 빌드")
    args = ap.parse_args()

    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["notices"]
    if not cfg.get("enabled", True):
        log("notices: 꺼져 있음(config.json notices.enabled)")
        return 0
    disp = cfg.get("display", {})
    ok = True
    if args.sample:
        items = sample_items()
    else:
        from collect import notices
        cache_file = CACHE / "notices.json"
        previous = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else []
        items, ok, _ = collect_source("notices", lambda: notices.fetch(cfg, STATE, IMAGES, previous))

    items = select(items, disp.get("max_items", 30))
    used = set()
    for x in items:
        x["qr"] = qr_svg(x.get("url"))
        name = x.get("image") or ""
        x["image"], x["iw"], x["ih"] = "", 0, 0
        if name and (IMAGES / name).exists():
            used.add(name)
            x["image"], x["iw"], x["ih"] = poster_data(IMAGES / name)
    # 화면에서 빠진 글의 그림은 지운다 (캐시에는 남은 글만 있으므로 다시 받을 일 없음)
    # 수집에 실패한 날(세션 만료 등)은 지우지 않는다
    if ok and not args.sample and IMAGES.exists():
        for f in IMAGES.glob("*.jpg"):
            if f.name not in used:
                f.unlink()

    today = date.today()
    data = {
        "updated": f"{today.isoformat()}({WEEKDAYS[today.weekday()]})",
        "title": disp.get("title", "공지사항"),
        "school_name": disp.get("school_name", ""),
        "slide_seconds": disp.get("slide_seconds", 12),
        "items": items,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False)
    (OUT / "notices.json").write_text(payload, encoding="utf-8")
    tpl = (ROOT / "templates" / "notices.html").read_text(encoding="utf-8")
    html = embed_assets(tpl).replace("/*__DATA__*/null", payload.replace("</", "<\\/"))
    (OUT / "index.html").write_text(html, encoding="utf-8")
    log(f"완료: 공지 {len(items)}건 → {OUT / 'index.html'}")

    if not items:
        return 1
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
