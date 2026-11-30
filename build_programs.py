"""취업프로그램 · 채용설명회 수집 → docs/programs/index.html, docs/programs/programs.json 생성.

송출 주소: https://dogandcatsaveme.github.io/CNUCAREER_iptv1/programs/

사용법:
  python build_programs.py           # 실제 수집
  python build_programs.py --sample  # 예시 데이터로 화면만 확인

종료 코드: 0 정상, 1 항목 0건, 2 수집 실패(세션 만료 등 → 지난번 데이터 사용)
"""
import argparse
import json
import sys
from datetime import date, timedelta

from build import CACHE, DOCS, ROOT, STATE, WEEKDAYS, collect_source, embed_assets, log, qr_svg

OUT = DOCS / "programs"
# 포스터 원본은 cache에 두고, 페이지에는 data URI로 직접 넣는다.
# IPTV(IE11)가 페이지를 어떤 방식으로 열어도 별도 그림 파일 경로 때문에 깨지지 않게 하기 위함.
POSTERS = CACHE / "posters"


def poster_data(path):
    """(data URI, 가로, 세로) — 크기는 IE11에서 max-width 대신 직접 지정하려고 넘긴다."""
    import base64

    from PIL import Image

    with Image.open(path) as im:
        w, h = im.size
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii"), w, h


def sample_items():
    t = date.today()
    d = lambda n: (t + timedelta(days=n)).isoformat()  # noqa: E731
    rows = [
        ("채용설명회", "삼양그룹", "2026년 HR 임원 초청 런치 채용설명회", "12/3(목) 15:00~17:30", "취업강의실1", d(2), "12/31명"),
        ("프로그램", "", "2026학년도 2학기 「CNU 동계 취업에이스+」 취업스터디 모집", "12/28(월) ~ 1/25(월)", "광주캠퍼스 취업강의실2, 온라인(Zoom)", d(0), "20/30명"),
        ("프로그램", "", "2026년 글로컬대학사업 「(특강) 현직자와의 AI 토크토크(3차)」", "12/22(화) 19:00~21:00", "온라인 실시간 강의(ZOOM)", d(20), "1/50명"),
        ("채용설명회", "조선내화", "2026년 조선내화 채용설명회", "12/9(수) 14:00~15:00", "공과대학 6호관 107호", d(8), "15명 신청"),
        ("프로그램", "", "공무원 온라인 솔루션 수강생 모집[해커스 공무원 공통과목, PSAT 지원]", "12/2(수) ~ 2/28(일)", "자체온라인플랫폼", d(17), "6/57명"),
    ]
    return [dict(category=c, kind="", id=f"s{i}", org=o, title=ti, when=w, place=p, apply_end=ae,
                 apply_start="", status="접수중", seats=s, event_start="", event_end="",
                 url="https://capd.jnu.ac.kr/RecrProgram/RegProgram.aspx")
            for i, (c, o, ti, w, p, ae, s) in enumerate(rows)]


def merge(items, max_items, categories):
    today = date.today().isoformat()
    order = {c["label"]: i for i, c in enumerate(categories)}
    live = [x for x in items if not (x.get("apply_end") and x["apply_end"] < today)]
    # 신청 마감 임박 순, 마감일 없는 항목은 뒤로
    live.sort(key=lambda x: (x.get("apply_end") or "9999-12-31", order.get(x.get("category"), 99)))
    return live[:max_items]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="예시 데이터로 빌드")
    args = ap.parse_args()

    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["programs"]
    if not cfg.get("enabled", True):
        log("programs: 꺼져 있음(config.json programs.enabled)")
        return 0
    disp = cfg.get("display", {})
    ok = True
    if args.sample:
        items = sample_items()
    else:
        from collect import programs
        items, ok, _ = collect_source("programs", lambda: programs.fetch(cfg, STATE, POSTERS))

    categories = [{"label": b["label"], "color": b.get("color", "#3ec7a5")} for b in cfg["boards"]]
    items = merge(items, disp.get("max_items", 40), categories)
    used = set()
    for x in items:
        x["qr"] = qr_svg(x.get("url"))
        name = (x.get("poster") or "").split("/")[-1]
        x["poster"], x["pw"], x["ph"] = "", 0, 0
        if name and (POSTERS / name).exists():
            used.add(name)
            x["poster"], x["pw"], x["ph"] = poster_data(POSTERS / name)
    # 화면에서 빠진 항목의 포스터 파일은 지운다
    if not args.sample and POSTERS.exists():
        for f in POSTERS.glob("*.jpg"):
            if f.name not in used:
                f.unlink()

    today = date.today()
    data = {
        "updated": f"{today.isoformat()}({WEEKDAYS[today.weekday()]})",
        "title": disp.get("title", "취업프로그램"),
        "school_name": disp.get("school_name", ""),
        "slide_seconds": disp.get("slide_seconds", 12),
        "categories": categories,
        "items": items,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False)
    (OUT / "programs.json").write_text(payload, encoding="utf-8")
    tpl = (ROOT / "templates" / "programs.html").read_text(encoding="utf-8")
    html = embed_assets(tpl).replace("/*__DATA__*/null", payload.replace("</", "<\\/"))
    (OUT / "index.html").write_text(html, encoding="utf-8")
    log(f"완료: 프로그램 {len(items)}건 → {OUT / 'index.html'}")

    if not items:
        return 1
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
