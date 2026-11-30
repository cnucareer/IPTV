"""전남대 취업진로포털 '채용설명회/상담회'(RegProgram5)와 '취업프로그램 신청 및 조회'(RegProgram) 수집기.

- 로그인 세션, Referer, 페이지 이동 방식은 school.py와 같다(같은 school_state.json 사용).
- 두 게시판은 열 구성이 달라서 config의 board별 columns로 열 번호를 지정한다.
- '마감'인 항목, 신청 마감일이 지난 항목은 뺀다. '마감임박'은 아직 신청 가능하므로 남긴다.
"""
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

from .common import parse_date
from .school import SessionExpired, _is_logged_in_board

_EXTRACT_JS = """
([tableId, cols]) => {
  const t = document.getElementById(tableId);
  if (!t) return null;
  const out = [];
  for (const tr of t.querySelectorAll('tbody tr')) {
    const td = tr.children;
    if (td.length < 5) continue;
    const r = {};
    for (const k in cols) {
      const i = cols[k];
      r[k] = (i != null && td[i]) ? td[i].textContent.replace(/\\s+/g, ' ').trim() : '';
    }
    out.push(r);
  }
  return out;
}
"""

WEEKDAYS = "월화수목금토일"
_DT = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})\s*(?:\([^)]*\))?\s*(\d{1,2}:\d{2})?")
_BRACKET = re.compile(r"^\s*\[([^\]]+)\]\s*")
_URL = re.compile(r"https?://\S+")


def _md(y, m, d):
    try:
        wd = WEEKDAYS[date(int(y), int(m), int(d)).weekday()]
    except ValueError:
        return f"{int(m)}/{int(d)}"
    return f"{int(m)}/{int(d)}({wd})"


def format_period(text):
    """'2026-11-24 13:00 ~ 2026-11-24 15:00' → '11/24(화) 13:00~15:00'
    '2026-12-28 (월)13:00 ~2027-01-25 (월)17:00' → '12/28(월) ~ 1/25(월)'"""
    parts = _DT.findall(text or "")
    if not parts:
        return (text or "").strip()
    y1, m1, d1, t1 = parts[0]
    if len(parts) == 1:
        return f"{_md(y1, m1, d1)} {t1}".strip()
    y2, m2, d2, t2 = parts[1]
    if (y1, int(m1), int(d1)) == (y2, int(m2), int(d2)):
        return f"{_md(y1, m1, d1)} {t1}{'~' + t2 if t2 else ''}".strip()
    return f"{_md(y1, m1, d1)} ~ {_md(y2, m2, d2)}"


def period_dates(text):
    """기간 텍스트의 (시작일, 종료일) 'YYYY-MM-DD'. 없으면 ''."""
    parts = _DT.findall(text or "")
    iso = [f"{int(y):04d}-{int(m):02d}-{int(d):02d}" for y, m, d, _ in parts]
    return (iso[0] if iso else "", iso[-1] if iso else "")


def clean_title(title):
    """'공지 [삼양그룹] 런치 채용설명회(* 사전 신청 필수https://...' → ('삼양그룹', '런치 채용설명회')"""
    t = re.sub(r"^\s*공지\s+", "", title or "")
    org = ""
    m = _BRACKET.match(t)
    if m and not m.group(1).startswith(("★", "추가모집", "#")):
        org = m.group(1).strip()
        t = t[m.end():]
    t = _URL.sub("", t)
    t = re.split(r"\s*\(?\s*\*", t, maxsplit=1)[0]  # '*사전신청 필수 ...' 같은 안내 문구 제거
    t = t.strip(" (/-:")
    return org, (t or (title or "").strip())


def _status_base(status):
    return (status or "").split("(")[0].strip()


_POSTER_JS = """() => {
  let best = null, area = 0;
  for (const i of document.querySelectorAll('img[src*="byteToImage"]')) {
    const a = (i.naturalWidth || 0) * (i.naturalHeight || 0);
    if (a > area) { area = a; best = i.getAttribute('src'); }
  }
  return best;
}"""


def _save_poster(page,detail_url, poster_dir, key, max_h):
    """상세 페이지에서 가장 큰 본문 이미지(포스터)를 받아 poster_dir/<key>.jpg로 저장. 파일 이름 반환, 없으면 ''."""
    import io

    from PIL import Image

    page.goto(detail_url, referer=detail_url.split("?")[0], wait_until="load", timeout=60000)
    src = page.evaluate(_POSTER_JS)
    if not src:
        return ""
    # 이미지 주소를 브라우저로 직접 연다 (Playwright API 요청은 학교 인증서 체인을 검증하지 못함)
    resp = page.goto(urljoin(page.url, src), referer=page.url, wait_until="load", timeout=60000)
    if resp is None or not resp.ok:
        return ""
    img = Image.open(io.BytesIO(resp.body()))
    img = img.convert("RGB")
    if img.height > max_h:
        img = img.resize((round(img.width * max_h / img.height), max_h), Image.LANCZOS)
    name = f"{key}.jpg"
    img.save(Path(poster_dir) / name, "JPEG", quality=85, optimize=True)
    return name


def fetch(cfg, state_path, poster_dir=None):
    from playwright.sync_api import sync_playwright

    if not Path(state_path).exists():
        raise SessionExpired("저장된 학교 로그인 세션이 없습니다. school_login_and_update.bat을 실행하세요.")
    boards = cfg.get("boards", [])
    table_id = cfg["table_id"]
    closed = set(cfg.get("closed_status", ["마감"]))
    today = date.today().isoformat()
    items, seen = [], set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(state_path), locale="ko-KR")
        page = ctx.new_page()
        page.on("dialog", lambda d: d.dismiss())
        try:
            for board in boards:
                url = board["url"]
                u = urlparse(url)
                page.goto(url, referer=f"{u.scheme}://{u.netloc}/", wait_until="domcontentloaded", timeout=60000)
                if not _is_logged_in_board(page, u.path.lower(), table_id):
                    raise SessionExpired(f"로그인이 풀렸습니다 (이동된 주소: {page.url})")

                for page_no in range(1, board.get("max_pages", cfg.get("max_pages", 5)) + 1):
                    if page_no > 1:
                        with page.expect_navigation(wait_until="domcontentloaded", timeout=60000):
                            page.evaluate("n => uChangePage(n)", page_no)
                        if not _is_logged_in_board(page, u.path.lower(), table_id):
                            raise SessionExpired(f"페이지 이동 중 로그인이 풀렸습니다 ({page.url})")
                    rows = page.evaluate(_EXTRACT_JS, [table_id, board["columns"]]) or []
                    open_on_page = 0
                    for r in rows:
                        apply_end = parse_date(r.get("apply_end"))
                        if _status_base(r.get("status")) in closed or (apply_end and apply_end < today):
                            continue
                        open_on_page += 1
                        if not r.get("title") or r.get("seq") in seen:
                            continue
                        seen.add(r.get("seq"))
                        org, title = clean_title(r["title"])
                        ev_start, ev_end = period_dates(r.get("event"))
                        cap = (r.get("capacity") or "").strip()
                        applied = (r.get("applied") or "").strip()
                        items.append({
                            "category": board["label"],
                            "kind": (r.get("kind") or "").strip(),
                            "id": f"jnu-p{r.get('seq')}",
                            "org": org,
                            "title": " ".join(title.split()),
                            "when": format_period(r.get("event")),
                            "event_start": ev_start,
                            "event_end": ev_end,
                            "place": " ".join((r.get("place") or "").split()),
                            "apply_start": parse_date(r.get("apply_start")),
                            "apply_end": apply_end,
                            "status": _status_base(r.get("status")),
                            "seats": (f"{applied}/{cap}명" if cap and cap != "0" else
                                      (f"{applied}명 신청" if applied and applied != "0" else "")),
                            "url": f"{url}?Mode=View&Seq={r['seq']}" if r.get("seq") else url,
                        })
                    if not rows or (open_on_page == 0 and page_no > 1):
                        break
            # 항목마다 상세 페이지의 포스터 이미지를 받아 둔다 (한 화면에 1건씩 크게 보여 줌)
            if poster_dir:
                Path(poster_dir).mkdir(parents=True, exist_ok=True)
                for it in items:
                    try:
                        it["poster"] = _save_poster(page, it["url"], poster_dir, it["id"],
                                                    cfg.get("poster_max_height", 1100))
                    except Exception as e:  # noqa: BLE001 - 포스터 하나 실패해도 나머지는 계속
                        # 첫 줄만 출력: Playwright 오류의 'Call log'에는 로그인 쿠키가 들어 있다
                        msg = str(e).splitlines()[0][:150] if str(e) else ""
                        print(f"poster 실패 {it['id']}: {type(e).__name__}: {msg}", flush=True)
                        it["poster"] = ""
            ctx.storage_state(path=str(state_path))
        finally:
            browser.close()
    return items
