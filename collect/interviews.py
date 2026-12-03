"""전남대 취업진로포털 커뮤니티 > 취업성공스토리 > '취업선배 인터뷰'(Board/Board.aspx?BoardID=25) 수집기.

- 웹진형 목록: td.txt_area 안에 <b>[분류] 제목(잘림)</b>, <p>본문 첫머리</p>, <span>작성일 : YYYY-MM-DD</span>.
- 최근 days일 안에 올라온 글만 가져온다 (상단 고정 글 포함).
- 화면 제목은 '[분류] 2026년 기관' (예: [중소기업/기타] 2026년 퍼스트 수학학원).
  기관은 본문의 '따옴표 안 이름' → '취업서포터즈(에서 진행한) ○○ 취업동문' 순서로 찾는다.
"""
import re
from datetime import date, timedelta
from urllib.parse import urljoin, urlparse

from .notices import _Quiet, _first_line
from .school import SessionExpired

_LIST_JS = """() => [...document.querySelectorAll('td.txt_area')].map(td => {
  const a = td.querySelector('a'), b = td.querySelector('b'), p = td.querySelector('p'), s = td.querySelector('span');
  return {href: a ? a.getAttribute('href') : '',
          title: b ? b.textContent.replace(/\\s+/g, ' ').trim() : '',
          body: p ? p.textContent.replace(/\\s+/g, ' ').trim() : '',
          date: s ? ((s.textContent.match(/\\d{4}-\\d{2}-\\d{2}/) || [''])[0]) : ''};
})"""

_CATE = re.compile(r"^\s*\[([^\]]+)\]\s*")
_YEAR = re.compile(r"(20\d{2})\s*년?|'(\d{2})\b")
_QUOTED = re.compile(r"['‘’\"“”]([^'‘’\"“”]{2,40})['‘’\"“”]")
_AFTER_TEAM = re.compile(r"취업서포터즈\s*(?:에서\s*진행한|가\s*제작한|에서|가)?\s+(.+?)\s*취업\s*동문")
_SEQ = re.compile(r"Seq=(\d+)")


def _year(*texts, fallback=""):
    for t in texts:
        m = _YEAR.search(t or "")
        if m:
            return m.group(1) or f"20{m.group(2)}"
    return fallback


def _org(title, body):
    """본문(잘리지 않음) → 제목 순서로 기관 이름을 찾는다."""
    for t in (body, title):
        m = _QUOTED.search(t or "")
        if m:
            return m.group(1).strip()
    m = _AFTER_TEAM.search(body or "")
    if m and len(m.group(1)) <= 40:
        return m.group(1).strip()
    # 마지막 수단: 제목에서 [분류]와 연도를 뺀 나머지
    rest = _CATE.sub("", title or "")
    rest = re.sub(r"^\s*(20\d{2}\s*년?|'\d{2})\s*", "", rest)
    return rest.rstrip(". …").strip()


def short_title(cate, year, org):
    parts = [f"[{cate}]" if cate else "", f"{year}년" if year else "", org]
    return " ".join(p for p in parts if p)


def fetch(cfg, state_path):
    try:
        return _fetch(cfg, state_path)
    except SessionExpired:
        raise
    except Exception as e:  # noqa: BLE001
        raise _Quiet(f"{type(e).__name__}: {_first_line(e)}") from None


def _fetch(cfg, state_path):
    from pathlib import Path

    from playwright.sync_api import sync_playwright

    if not Path(state_path).exists():
        raise SessionExpired("저장된 학교 로그인 세션이 없습니다.")
    url = cfg["url"]
    u = urlparse(url)
    since = (date.today() - timedelta(days=cfg.get("days", 30))).isoformat()
    items, seen = [], set()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(state_path), locale="ko-KR")
        page = ctx.new_page()
        page.on("dialog", lambda d: d.dismiss())
        try:
            for page_no in range(1, cfg.get("max_pages", 3) + 1):
                page.goto(f"{url}&Mode=List&PageNum={page_no}", referer=f"{u.scheme}://{u.netloc}/",
                          wait_until="domcontentloaded", timeout=60000)
                if "로그아웃" not in page.content():
                    raise SessionExpired(f"로그인이 풀렸습니다 (이동된 주소: {page.url.split('?')[0]})")
                rows = page.evaluate(_LIST_JS) or []
                recent = 0
                for r in rows:
                    m = _SEQ.search(r["href"] or "")
                    if not m or m.group(1) in seen or not r["date"] or r["date"] < since:
                        continue
                    seen.add(m.group(1))
                    recent += 1
                    cm = _CATE.match(r["title"])
                    cate = cm.group(1).strip() if cm else ""
                    year = _year(r["title"], r["body"], fallback=r["date"][:4])
                    org = _org(r["title"], r["body"])
                    items.append({
                        "id": f"jnu-i{m.group(1)}", "seq": m.group(1), "date": r["date"], "category": cate,
                        "year": year, "org": org, "title": short_title(cate, year, org),
                        "full_title": r["title"], "url": urljoin(url, f"Board.aspx?BoardID={_board_id(url)}&Mode=View&Seq={m.group(1)}"),
                    })
                if not rows or recent == 0:
                    break
            ctx.storage_state(path=str(state_path))
        finally:
            browser.close()
    items.sort(key=lambda x: (x["date"], int(x["seq"])), reverse=True)
    return items


def _board_id(url):
    m = re.search(r"BoardID=(\d+)", url, re.I)
    return m.group(1) if m else "25"
