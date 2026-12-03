"""채용공고 수집 → 합치기 → docs/job/index.html, docs/job/jobs.json 생성 (docs/index.html은 job/으로 넘기는 페이지).

사용법:
  python build.py           # 실제 수집
  python build.py --sample  # 예시 데이터로 화면만 확인

종료 코드: 0 정상, 1 공고 0건(실패),
          2 학교 수집 실패(세션 만료 등 → 지난번 학교 공고 사용), 3 고용24 수집 실패(지난번 데이터 사용)
"""
import argparse
import io
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
CACHE = ROOT / "cache"
STATE = ROOT / "school_state.json"
WEEKDAYS = "월화수목금토일"


def load_env():
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def collect_source(name, fn):
    """수집에 성공하면 캐시에 저장, 실패하면 지난번 캐시를 쓴다. (jobs, ok, error)"""
    CACHE.mkdir(exist_ok=True)
    cache_file = CACHE / f"{name}.json"
    try:
        jobs = fn()
        cache_file.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"{name}: {len(jobs)}건 수집")
        return jobs, True, ""
    except Exception as e:  # noqa: BLE001 - 어떤 오류든 송출은 계속되어야 함
        log(f"{name}: 수집 실패 → {type(e).__name__}: {e}")
        if cache_file.exists():
            jobs = json.loads(cache_file.read_text(encoding="utf-8"))
            log(f"{name}: 지난번 데이터 {len(jobs)}건 사용")
            return jobs, False, str(e)
        return [], False, str(e)


def sample_jobs():
    today = date.today()
    d = lambda n: (today + timedelta(days=n)).isoformat()  # noqa: E731
    rows = [
        ("고용24", "(주)한빛정밀", "CNC 가공 생산직 신입 채용", "경기 화성시", "월 280만원", "고졸", "신입", d(3)),
        ("고용24", "대성전기(주)", "전기설비 유지보수 기능직", "서울 구로구", "연 3,400만원", "고졸", "신입/경력", d(9)),
        ("학교", "현대모비스 협력사", "2026 고졸 공채 (학교 추천)", "", "", "", "", d(5)),
        ("고용24", "그린푸드시스템", "단체급식 조리원 정규직", "인천 남동구", "월 260만원", "학력무관", "관계없음", ""),
        ("고용24", "(주)스마트로지스", "물류센터 관리직 신입", "경기 이천시", "연 3,100만원", "고졸", "신입", d(14)),
        ("고용24", "새한IT", "IT 헬프데스크 엔지니어", "서울 금천구", "월 300만원", "전문대졸", "신입", d(20)),
        ("학교", "삼성전자 협력사", "반도체 장비 오퍼레이터 (학교 공고)", "", "", "", "", d(2)),
        ("고용24", "동아오토텍", "자동차 정비사 정규직", "경기 수원시", "월 290만원", "고졸", "경력 1년", d(11)),
        ("고용24", "(주)미래건설", "건축 현장 관리 보조", "경기 평택시", "연 3,300만원", "고졸", "신입", d(6)),
    ]
    return [dict(source=s, id=f"s{i}", company=c, title=t, region=r, salary=sa,
                 education=e, career=ca, deadline=dl, url="https://www.work24.go.kr/")
            for i, (s, c, t, r, sa, e, ca, dl) in enumerate(rows)]


def qr_svg(url):
    if not url:
        return ""
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return ""
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=1)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode("utf-8")
    return svg[svg.find("<svg"):]


def embed_assets(html):
    """'assets/파일' 참조를 data URI로 바꿔 넣는다.
    IPTV가 html 파일만 복사해 가서 열어도 그림이 깨지지 않게 하기 위함."""
    import base64
    import mimetypes

    for f in sorted((DOCS / "assets").glob("*")):
        ref = f"assets/{f.name}"
        if ref in html:
            mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            uri = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode("ascii")
            html = html.replace(ref, uri)
    return html


# docs/index.html: 사이트 첫 주소로 들어오면 채용공고(job/)로 넘긴다. IE11에서도 되게 meta refresh + ES5.
ROOT_REDIRECT = """<!doctype html>
<html lang="ko">
<head>
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=job/">
<title>채용공고로 이동</title>
<style>html, body { margin: 0; height: 100%; background: #02361c; }</style>
<script>location.replace('job/' + location.search);</script>
</head>
<body></body>
</html>
"""


def list_settings(disp):
    """맨 앞 '전체 목록' 슬라이드 설정 (config.json의 display 항목)."""
    return {"list_rows": disp.get("list_rows", 14), "list_seconds": disp.get("list_seconds", 20)}


# 화면 글꼴: KoPub World 돋움체. TV(미니PC)에는 설치돼 있지 않으므로, 화면에 쓰인 글자만 골라
# 작은 woff로 만들어 페이지 안에 넣는다. fonts/ 폴더는 저장소에 올리지 않는다(.gitignore).
FONT_FAMILY = "KoPubWorldDotum"
FONT_FILES = (("normal", "KoPubWorld Dotum Medium.ttf"), ("bold", "KoPubWorld Dotum Bold.ttf"))


def font_css(text):
    """text에 나오는 글자만 담은 @font-face CSS. 폰트나 fonttools가 없으면 빈 문자열(맑은 고딕으로 표시)."""
    import base64

    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
    except ImportError:
        log("글꼴: fonttools가 없어 기본 글꼴로 표시합니다 (python -m pip install fonttools)")
        return ""
    chars = set(text) | {chr(c) for c in range(0x20, 0x7F)} | set("·…~–—「」『』★※")
    css = []
    for weight, fname in FONT_FILES:
        path = ROOT / "fonts" / fname
        if not path.exists():
            log(f"글꼴: {path} 없음 → 기본 글꼴로 표시")
            return ""
        font = TTFont(str(path))
        opts = subset.Options()
        opts.flavor = "woff"          # IE11이 읽을 수 있는 형식
        opts.layout_features = ["*"]
        opts.name_IDs = ["*"]
        opts.drop_tables += ["FFTM"]  # 쓰지 않는 표 (안 빼면 경고만 출력됨)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)))
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff"
        font.save(buf)
        uri = "data:application/font-woff;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        css.append("@font-face { font-family: '%s'; font-style: normal; font-weight: %s; src: url(%s) format('woff'); }"
                   % (FONT_FAMILY, weight, uri))
    return "\n".join(css)


def render_template(name, data):
    """templates/<name> + 공통 목록 조각(_list.html) + 글꼴 + 그림(data URI) + 데이터 → 완성된 html."""
    tpl = (ROOT / "templates" / name).read_text(encoding="utf-8")
    part = (ROOT / "templates" / "_list.html").read_text(encoding="utf-8")
    tpl = tpl.replace("<!--__LIST__-->", part)
    payload = json.dumps(data, ensure_ascii=False)
    if "/*__FONTS__*/" in tpl:   # 이 자리를 둔 템플릿만 KoPub 글꼴을 쓴다
        tpl = tpl.replace("/*__FONTS__*/", font_css(tpl + payload))
    return embed_assets(tpl).replace("/*__DATA__*/null", payload.replace("</", "<\\/"))


def categories_from(cfg):
    """화면 색 구분/범례용 목록: 학교 게시판들 + 고용24."""
    cats = []
    if cfg["school"].get("enabled"):
        cats += [{"label": b["label"], "color": b.get("color", "#3ec7a5")} for b in cfg["school"]["boards"]]
    if cfg["work24"].get("enabled"):
        cats.append({"label": "고용24", "color": cfg["work24"].get("color", "#b48cff")})
    return cats


def merge(job_lists, max_jobs, categories):
    today = date.today().isoformat()
    seen, merged = set(), []
    for jobs in job_lists:
        for j in jobs:
            if j.get("deadline") and j["deadline"] < today:
                continue  # 마감 지난 공고 제외
            key = (j.get("company", "").replace("(주)", "").replace("주식회사", "").strip(),
                   j.get("title", "").strip())
            if key in seen:
                continue
            seen.add(key)
            merged.append(j)
    # 마감 임박 순(상시채용은 뒤로), 같은 날이면 게시판 순서(추천 → 일반 → 인턴 → 고용24)
    order = {c["label"]: i for i, c in enumerate(categories)}
    merged.sort(key=lambda j: (j.get("deadline") or "9999-12-31",
                               order.get(j.get("category") or j["source"], 99)))
    return merged[:max_jobs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="예시 데이터로 빌드")
    args = ap.parse_args()

    load_env()
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    status = {}
    lists = []

    if args.sample:
        lists.append(sample_jobs())
    else:
        if cfg["school"].get("enabled"):
            from collect import school
            jobs, ok, err = collect_source("school", lambda: school.fetch(cfg["school"], STATE))
            status["school"] = {"ok": ok, "error": err}
            lists.append(jobs)
        if cfg["work24"].get("enabled"):
            from collect import work24
            jobs, ok, err = collect_source(
                "work24", lambda: work24.fetch(cfg["work24"], os.environ.get("WORK24_API_KEY", "")))
            status["work24"] = {"ok": ok, "error": err}
            lists.append(jobs)

    categories = categories_from(cfg)
    jobs = merge(lists, cfg["display"].get("max_jobs", 150), categories)
    for j in jobs:
        j["qr"] = qr_svg(j.get("url"))

    today = date.today()
    data = {
        "updated": f"{today.isoformat()}({WEEKDAYS[today.weekday()]})",
        "title": cfg["display"].get("title", "채용공고"),
        "list_title": cfg["display"].get("list_title", ""),
        "school_name": cfg["display"].get("school_name", ""),
        "cards_per_slide": cfg["display"].get("cards_per_slide", 4),
        "slide_seconds": cfg["display"].get("slide_seconds", 12),
        **list_settings(cfg["display"]),
        "categories": categories,
        "jobs": jobs,
    }

    # 채용공고는 …/IPTV/job/ (공지사항 notices/, 프로그램 programs/와 같은 모양). 2026-12-03 사이트 루트에서 옮김
    out = DOCS / "job"
    out.mkdir(parents=True, exist_ok=True)
    (out / "jobs.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (out / "index.html").write_text(render_template("index.html", data), encoding="utf-8")
    # 사이트 첫 주소(…/IPTV/)는 예전 링크를 위해 job/으로 넘겨 주는 작은 페이지
    (DOCS / "index.html").write_text(ROOT_REDIRECT, encoding="utf-8")
    old_json = DOCS / "jobs.json"
    if old_json.exists():
        old_json.unlink()
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    log(f"완료: 공고 {len(jobs)}건 → {out / 'index.html'}")

    if not jobs:
        return 1
    if status.get("school") and not status["school"]["ok"]:
        return 2
    if status.get("work24") and not status["work24"]["ok"]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
