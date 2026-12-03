"""전남대 취업진로포털 '공지사항'(Board/Board.aspx?BoardID=2) 수집기.

- 로그인 세션은 school.py와 같은 school_state.json을 쓴다.
- 목록 열: 0 글번호(Seq), 2 제목(잘림), 3 작성자, 4 작성일, 6 공지여부(True/False), 11 전체 제목.
- 페이지 이동은 주소의 PageNum=n (채용 게시판의 uChangePage와 다름).
- 상단 고정 공지(공지여부 True)는 항상, 일반 글은 최근 days일 안에 올라온 것만 가져온다.
- 상세 페이지 #boardContent에서 가장 큰 그림(ByteToImage.aspx)을 받아 두고, 그림이 없으면 본문 글을 쓴다.
  지난번에 받은 글(같은 Seq)은 상세 페이지를 다시 열지 않는다.
"""
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urljoin, urlparse

from .school import SessionExpired

_LIST_JS = """
(tableId) => {
  const t = document.getElementById(tableId);
  if (!t) return null;
  const out = [];
  for (const tr of t.querySelectorAll('tbody tr')) {
    const td = tr.children;
    if (td.length < 12) continue;
    const c = i => td[i].textContent.replace(/\\s+/g, ' ').trim();
    out.push({seq: c(0), short: c(2), writer: c(3), date: c(4), pinned: c(6), title: c(11)});
  }
  return out;
}
"""

_DETAIL_JS = """() => {
  const c = document.getElementById('boardContent');
  if (!c) return null;
  let best = null, area = 0;
  for (const i of c.querySelectorAll('img[src*="ByteToImage"], img[src*="byteToImage"]')) {
    const a = (i.naturalWidth || 0) * (i.naturalHeight || 0);
    if (a > area) { area = a; best = i.getAttribute('src'); }
  }
  return {img: best, text: c.innerText};
}"""

_BRACKET = re.compile(r"^\s*\[([^\]]+)\]\s*")
_ISO = re.compile(r"^\s*\d{4}-\d{2}-\d{2}\s*$")
_DUE = re.compile(r"~\s*(\d{1,2})\s*[./]\s*(\d{1,2})")


class _Quiet(Exception):
    """Playwright 오류의 'Call log'에는 로그인 쿠키가 들어 있어서, 첫 줄만 남긴 오류로 바꿔 던진다."""


def _first_line(e):
    s = str(e)
    return s.splitlines()[0][:150] if s else type(e).__name__


def split_title(title):
    """'[한국섬진흥원] 2026년도 제4차 신규직원 채용 공고' → ('한국섬진흥원', '2026년도 제4차 신규직원 채용 공고')"""
    t = (title or "").strip()
    m = _BRACKET.match(t)
    if m:
        rest = t[m.end():].strip()
        if rest:
            return m.group(1).strip(), rest
    return "", t


def due_date(title, posted):
    """제목의 '(~12.11.까지)' 같은 마감일 → 'YYYY-MM-DD'. 게시일보다 앞 달이면 다음 해로 본다."""
    m = _DUE.search(title or "")
    if not m:
        return ""
    mo, d = int(m.group(1)), int(m.group(2))
    try:
        y = int(posted[:4]) if posted else date.today().year
        out = date(y, mo, d)
        if posted and out.isoformat() < posted:
            out = date(y + 1, mo, d)
        return out.isoformat()
    except ValueError:
        return ""


_D = r"(?:(20\d{2})\s*[.년]\s*)?(\d{1,2})\s*[.월/]\s*(\d{1,2})\s*일?\.?(?:\s*\([^)]{1,3}\))?"
_RANGE = re.compile(_D + r"\s*[~∼～\-]\s*" + _D)
_UNTIL = re.compile(r"(?:(?:[~∼～]|(?:공고일|게시일|즉시|현재)\s*[\-]|마감\S*\s*[:.]?)\s*" + _D + r"|" + _D + r"\s*까지)")
_PERIOD_WORDS = ("기간", "마감", "접수", "모집", "신청", "기한", "까지", "일정")
# 지원 기간이 아닌 날짜 (계약·근무·교육 기간 등)
_NOT_PERIOD = ("계약", "근무", "임용", "운영기간", "교육기간", "활동기간", "행사", "발표")


def _mk(y, mo, d, posted):
    base = int(posted[:4]) if posted else date.today().year
    try:
        out = date(int(y) if y else base, int(mo), int(d))
    except ValueError:
        return None
    # 연도가 안 적혔는데 게시일보다 한참 앞이면 다음 해 날짜다 (12월 글의 '1.15.')
    if not y and posted and (date.fromisoformat(posted) - out).days > 60:
        out = date(out.year + 1, out.month, out.day)
    return out.isoformat()


def find_period(text, posted):
    """제목·본문에서 기간/마감일을 찾는다 → (시작, 끝) 'YYYY-MM-DD' (없으면 '').
    '기간·마감·접수·까지' 같은 말이 있는 줄만 본다 (행사 날짜를 마감으로 잘못 읽지 않게)."""
    # OCR은 점을 '•'로 읽기도 한다
    raw = [x.replace("•", ".").replace("·", ".") for x in (text or "").splitlines()]
    # 표나 포스터에서는 '접수기간' 다음 줄에 날짜가 오기도 해서 바로 앞 줄의 말도 본다
    lines = []
    for i, x in enumerate(raw):
        ctx = (raw[i - 1] if i else "") + " " + x
        if any(w in ctx for w in _PERIOD_WORDS) and not any(w in x for w in _NOT_PERIOD):
            lines.append(x)
    # '시작 ~ 끝' 기간을 먼저 찾고, 없으면 '~끝' / '끝까지' / '마감: 끝'
    for line in lines:
        m = _RANGE.search(line)
        if m:
            y1, m1, d1, y2, m2, d2 = m.groups()
            a, b = _mk(y1, m1, d1, posted), _mk(y2 or y1, m2, d2, posted)
            if a and b and a <= b:
                return a, b
    for line in lines:
        m = _UNTIL.search(line)
        if m:
            g = m.groups()
            y, mo, d = g[0:3] if g[1] else g[3:6]
            b = _mk(y, mo, d, posted)
            if b:
                return "", b
    return "", ""


def body_text(raw, title):
    """#boardContent 글에서 제목·작성자·첨부파일·버튼 줄을 빼고 본문만 남긴다."""
    lines = [" ".join(x.split()) for x in (raw or "").replace("\xa0", " ").splitlines()]
    lines = [x for x in lines if x]
    # 머리말(제목, 작성자, 조회수, 글번호, 날짜)은 날짜 줄까지
    for i, x in enumerate(lines[:8]):
        if _ISO.match(x):
            lines = lines[i + 1:]
            break
    out = []
    for x in lines:
        if x.startswith("첨부파일") or "[ 다운로드 :" in x or x in ("목록 답변", "목록", "답변"):
            continue
        if x == title:
            continue
        out.append(x)
    return "\n".join(out)[:600]


def _save_image(page, src, img_dir, key, max_h):
    import io

    from PIL import Image

    # 그림 주소를 브라우저로 직접 연다 (Playwright API 요청은 학교 인증서 체인을 검증하지 못함)
    resp = page.goto(urljoin(page.url, src), referer=page.url, wait_until="load", timeout=60000)
    if resp is None or not resp.ok:
        return ""
    img = Image.open(io.BytesIO(resp.body()))
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")
    if img.height > max_h:
        img = img.resize((round(img.width * max_h / img.height), max_h), Image.LANCZOS)
    if img.width > 1200:
        img = img.resize((1200, round(img.height * 1200 / img.width)), Image.LANCZOS)
    name = f"{key}.jpg"
    img.save(Path(img_dir) / name, "JPEG", quality=85, optimize=True)
    return name


def fetch(cfg, state_path, img_dir, previous=None):
    try:
        return _fetch(cfg, state_path, img_dir, previous or [])
    except SessionExpired:
        raise
    except Exception as e:  # noqa: BLE001
        raise _Quiet(f"{type(e).__name__}: {_first_line(e)}") from None


def _fetch(cfg, state_path, img_dir, previous):
    from playwright.sync_api import sync_playwright

    if not Path(state_path).exists():
        raise SessionExpired("저장된 학교 로그인 세션이 없습니다. school_login_and_update.bat을 실행하세요.")
    url = cfg["url"]
    table_id = cfg["table_id"]
    since = (date.today() - timedelta(days=cfg.get("days", 7))).isoformat()
    exclude = cfg.get("exclude_keywords", [])
    old = {x["id"]: x for x in previous}
    u = urlparse(url)
    img_dir = Path(img_dir)
    img_dir.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(state_path), locale="ko-KR")
        page = ctx.new_page()
        page.on("dialog", lambda d: d.dismiss())
        try:
            for page_no in range(1, cfg.get("max_pages", 5) + 1):
                list_url = url if page_no == 1 else f"{url}&Mode=List&PageNum={page_no}"
                page.goto(list_url, referer=f"{u.scheme}://{u.netloc}/", wait_until="domcontentloaded", timeout=60000)
                got = page.evaluate(_LIST_JS, table_id)
                # 로그인된 화면에만 상단 '로그아웃' 메뉴가 있다
                if got is None or "로그아웃" not in page.content():
                    raise SessionExpired(f"로그인이 풀렸습니다 (이동된 주소: {page.url})")
                recent = 0
                for r in got:
                    if r["seq"] in seen:
                        continue
                    pinned = r["pinned"] == "True"
                    if not pinned and r["date"] < since:
                        continue
                    if not pinned:
                        recent += 1
                    seen.add(r["seq"])
                    rows.append(dict(r, pinned=pinned))
                if not got or recent == 0:
                    break

            items = []
            for r in rows:
                title = r["title"] or r["short"]
                if any(k in title for k in exclude):
                    continue
                nid = f"jnu-n{r['seq']}"
                org, short = split_title(title)
                detail = f"{url}&Mode=View&Seq={r['seq']}"
                it = {
                    "id": nid, "seq": r["seq"], "pinned": r["pinned"], "org": org, "title": short,
                    "full_title": title, "writer": r["writer"], "date": r["date"],
                    "due": due_date(title, r["date"]), "url": detail, "image": "", "body": "",
                }
                prev = old.get(nid)
                if prev and (not prev.get("image") or (img_dir / prev["image"]).exists()):
                    it["image"], it["body"] = prev.get("image", ""), prev.get("body", "")
                else:
                    try:
                        page.goto(detail, referer=url, wait_until="load", timeout=60000)
                        d = page.evaluate(_DETAIL_JS) or {}
                        it["body"] = body_text(d.get("text"), title)
                        if d.get("img"):
                            it["image"] = _save_image(page, d["img"], img_dir, nid, cfg.get("image_max_height", 1200))
                    except Exception as e:  # noqa: BLE001 - 하나 실패해도 나머지는 계속
                        print(f"notice 상세 실패 {nid}: {type(e).__name__}: {_first_line(e)}", flush=True)
                items.append(it)
            ctx.storage_state(path=str(state_path))
        finally:
            browser.close()
    return items
