"""취업진로포털 공지사항 수집 → docs/notices/index.html, docs/notices/notices.json 생성.

송출 주소: https://dogandcatsaveme.github.io/CNUCAREER_iptv1/notices/

사용법:
  python build_notices.py           # 실제 수집
  python build_notices.py --sample  # 예시 데이터로 화면만 확인

종료 코드: 0 정상, 1 항목 0건, 2 수집 실패(세션 만료 등 → 지난번 데이터 사용)
"""
import argparse
import json
import subprocess
import sys
from datetime import date, timedelta

from build import (CACHE, DOCS, ROOT, STATE, WEEKDAYS, collect_source, list_settings, log,
                   qr_svg, render_template)
from build_programs import poster_data

OUT = DOCS / "notices"
# 본문 그림 원본은 cache에 두고 페이지에는 data URI로 넣는다 (IPTV에서 별도 그림 파일이 깨지는 문제 때문)
IMAGES = CACHE / "notice_images"
# 그림 속 글자를 읽은 결과 (글마다 한 번만 읽는다)
OCR = CACHE / "notice_ocr"


def ocr_text(x):
    """공지 그림을 Windows 한국어 OCR(ocr_image.ps1)로 읽은 글. 실패하면 ''."""
    img = IMAGES / (x.get("image") or "")
    if not img.is_file():
        return ""
    out = OCR / f"{img.stem}.txt"
    if not out.exists():
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                str(ROOT / "ocr_image.ps1"), str(img)],
                               capture_output=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        if r.returncode != 0:
            log(f"notices: OCR 실패 {img.name}")
            return ""
        OCR.mkdir(parents=True, exist_ok=True)
        out.write_bytes(r.stdout)
    return out.read_text(encoding="utf-8-sig", errors="replace")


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


# 제목 대괄호가 기관이 아니라 대상('[재학생 전체]')이면 공지기관은 작성 부서로 쓴다
AUDIENCE_WORDS = ("재학생", "졸업생", "학부생", "대학원생", "신입생", "휴학생", "전체")
ORG_RENAME = {"취업지원실": "진로취업지원실"}


def excluded(x, keywords):
    """config notices.exclude_keywords에 걸리는 글 (띄어쓰기 무시). 예: 취업동문인터뷰"""
    t = "".join(f"{x.get('full_title') or ''}{x.get('title') or ''}".split())
    return any("".join(k.split()) in t for k in keywords if k.strip())


def fix_org(x):
    org = x.get("org") or ""
    if not org or any(w in org for w in AUDIENCE_WORDS):
        org = x.get("writer") or org
    # 게시판 작성자 이름 '취업지원실'은 부서 정식 이름으로
    x["org"] = ORG_RENAME.get(org.strip(), org)


def select(items, max_items):
    today = date.today().isoformat()
    # 마감이 지난 글은 최근 글이어도 뺀다 (게시판 마감일, 본문·그림에서 찾은 기간 모두)
    live = [x for x in items if not ((x.get("due") or x.get("p_to") or "9999") < today)]
    # 고정 공지 먼저, 그다음 최신 글 순
    pinned = [x for x in live if x.get("pinned")]
    rest = sorted((x for x in live if not x.get("pinned")), key=lambda x: (x.get("date") or "", int(x.get("seq") or 0)), reverse=True)
    return (pinned + rest)[:max_items]


def interviews_data(icfg, sample=False):
    """공지사항 맨 끝 'QR코드만' 페이지에 넣을 취업선배 인터뷰 (최근 days일). 실패하면 지난번 데이터."""
    if not icfg.get("enabled", False):
        return [], icfg
    if sample:
        t = date.today().isoformat()
        items = [dict(id="i1", seq="1", date=t, title="[중소기업/기타] 2026년 퍼스트 수학학원",
                      url="https://capd.jnu.ac.kr/Board/Board.aspx?BoardID=25")]
    else:
        from collect import interviews
        items, _, _ = collect_source("interviews", lambda: interviews.fetch(icfg, STATE))
    since = (date.today() - timedelta(days=icfg.get("days", 30))).isoformat()
    items = [x for x in items if (x.get("date") or "") >= since][: icfg.get("max_items", 12)]
    for x in items:
        x["qr"] = qr_svg(x.get("url"))
    return items, icfg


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

    from collect.notices import find_period
    # 수집 실패로 지난번 데이터를 쓸 때도 제외 단어를 다시 적용한다
    items = [x for x in items if not excluded(x, cfg.get("exclude_keywords", []))]
    for x in items:
        fix_org(x)
        # 목록의 '기간' 칸: 게시판 마감일이 없으면 제목·본문, 그다음 그림 속 글자(OCR)에서 찾는다
        x["p_from"], x["p_to"] = find_period(f"{x.get('full_title') or x.get('title')}\n{x.get('body') or ''}", x.get("date"))
        if not x.get("due") and not x["p_to"] and x.get("image"):
            x["p_from"], x["p_to"] = find_period(ocr_text(x), x.get("date"))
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
        for f in OCR.glob("*.txt"):
            if f.stem + ".jpg" not in used:
                f.unlink()

    inter, icfg = interviews_data(cfg.get("interviews", {}), args.sample)

    today = date.today()
    data = {
        "interviews": inter,
        "interview_title": icfg.get("title", "전남대학교 취업동문 인터뷰"),
        "interview_days": icfg.get("days", 30),
        "interview_per_page": icfg.get("per_page", 6),
        "interview_seconds": icfg.get("seconds", 20),
        # 재생목록 플레이어가 한 바퀴 시간에 더하는 값 (공지 뒤 인터뷰 장수 x 초)
        "extra_seconds": -(-len(inter) // icfg.get("per_page", 6)) * icfg.get("seconds", 20),
        "updated": f"{today.isoformat()}({WEEKDAYS[today.weekday()]})",
        "title": disp.get("title", "공지사항"),
        "list_title": disp.get("list_title", ""),
        "school_name": disp.get("school_name", ""),
        "slide_seconds": disp.get("slide_seconds", 12),
        **list_settings(disp),
        "items": items,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notices.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (OUT / "index.html").write_text(render_template("notices.html", data), encoding="utf-8")
    log(f"완료: 공지 {len(items)}건 → {OUT / 'index.html'}")

    if not items:
        return 1
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
