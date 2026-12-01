"""전남대 취업진로포털(capd.jnu.ac.kr) 채용게시판 수집기.

- 통합인증(SSO)은 자동 입력하지 않는다. login_once.py로 사용자가 직접 로그인해
  저장한 세션(school_state.json)을 재사용한다.
- 게시판은 주소를 직접 열면(Referer 없음) 첫 화면으로 돌려보내므로 Referer를 붙여 연다.
- 게시판(추천/일반/인턴)마다 정렬이 달라서, 진행 중 공고가 없는 페이지가 나올 때까지 넘긴다.
  페이지 이동은 사이트의 uChangePage(n) 함수를 그대로 호출한다.
- 게시판 이름(label)이 공고의 category가 되어 화면 색 구분에 쓰인다.
- config의 exclude_keywords에 넣은 단어가 제목에 있으면 제외한다(기본은 비어 있음).
- 세션이 만료되면 SessionExpired를 던지고, build.py는 학교 공고만 지난번 데이터로 대신한다.
"""
import re
from pathlib import Path
from urllib.parse import urlparse

from .common import make_job, parse_date


class SessionExpired(Exception):
    pass


_EXTRACT_JS = """
([tableId, cols]) => {
  const t = document.getElementById(tableId);
  if (!t) return null;
  const out = [];
  for (const tr of t.querySelectorAll('tbody tr')) {
    const td = tr.children;
    const cell = i => (i != null && td[i]) ? td[i].textContent.replace(/\\s+/g, ' ').trim() : '';
    if (td.length < 4) continue;
    out.push({seq: cell(cols.seq), company: cell(cols.company), title: cell(cols.title),
              status: cell(cols.status), deadline: cell(cols.deadline), notice: cell(cols.notice)});
  }
  return out;
}
"""

_BRACKET = re.compile(r"^\s*\[([^\]]+)\]\s*")
_TAIL = re.compile(r"\s*\(\s*~?[^()]*(\([^()]*\))?[^()]*(까지|채용시|상시)[^()]*\)?\s*$")


def _clean(company, title):
    """'[컴투스] 투자전략 담당자 채용(~채용시까지)' → ('컴투스', '투자전략 담당자 채용')"""
    m = _BRACKET.match(title)
    if m:
        if not company.strip():
            company = m.group(1).split("*")[0].strip()
        title = title[m.end():]
    title = _TAIL.sub("", title).strip() or title.strip()
    return company.strip(), title


def _is_logged_in_board(page, board_path, table_id):
    return (urlparse(page.url).path.lower() == board_path
            and page.query_selector(f"#{table_id}") is not None)


DEFAULT_LOGIN_URL = "https://portal.jnu.ac.kr/Common/Login/Login.aspx?rdUrl=http://capd.jnu.ac.kr"


def open_board(page, url, table_id, login_url=None):
    """게시판을 연다. 취업포털 세션만 끊긴 경우엔 포털 로그인 주소를 한 번 거쳐 SSO로 자동 재로그인한다
    (비밀번호 입력 없음: 통합인증 세션 쿠키가 살아 있을 때만 됨). 그래도 안 되면 SessionExpired."""
    u = urlparse(url)
    page.goto(url, referer=f"{u.scheme}://{u.netloc}/", wait_until="domcontentloaded", timeout=60000)
    if _is_logged_in_board(page, u.path.lower(), table_id):
        return
    page.goto(login_url or DEFAULT_LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
    try:
        page.wait_for_url(f"{u.scheme}://{u.netloc}/**", timeout=30000)
    except Exception:  # noqa: BLE001 - 통합인증 로그인 화면에 멈춤 = 비밀번호 필요
        pass
    page.goto(url, referer=f"{u.scheme}://{u.netloc}/", wait_until="domcontentloaded", timeout=60000)
    if not _is_logged_in_board(page, u.path.lower(), table_id):
        raise SessionExpired(f"로그인이 풀렸습니다. 통합인증 세션도 만료됨 (이동된 주소: {page.url.split('?')[0]})")


def fetch(cfg, state_path):
    from playwright.sync_api import sync_playwright

    if not Path(state_path).exists():
        raise SessionExpired("저장된 학교 로그인 세션이 없습니다. school_login_and_update.bat을 실행하세요.")
    boards = cfg.get("boards", [])
    if not boards:
        raise SessionExpired("config.json의 school.boards가 비어 있습니다.")

    table_id, cols = cfg["table_id"], cfg["columns"]
    closed = set(cfg.get("closed_status", ["마감"]))
    exclude = cfg.get("exclude_keywords", [])
    jobs = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(state_path), locale="ko-KR")
        page = ctx.new_page()
        page.on("dialog", lambda d: d.dismiss())  # alert 창이 뜨면 닫기
        try:
            for board in boards:
                url = board["url"]
                u = urlparse(url)
                open_board(page, url, table_id, cfg.get("login_url"))

                board_cols = {**cols, **board.get("columns", {})}
                for page_no in range(1, cfg.get("max_pages", 8) + 1):
                    if page_no > 1:
                        with page.expect_navigation(wait_until="domcontentloaded", timeout=60000):
                            page.evaluate("n => uChangePage(n)", page_no)
                        if not _is_logged_in_board(page, u.path.lower(), table_id):
                            raise SessionExpired(f"페이지 이동 중 로그인이 풀렸습니다 ({page.url})")
                    rows = page.evaluate(_EXTRACT_JS, [table_id, board_cols]) or []
                    open_on_page = 0
                    for r in rows:
                        if r["status"] in closed:
                            continue
                        open_on_page += 1
                        if not r["title"] or any(k in r["title"] for k in exclude):
                            continue
                        # 회사명 없는 고정 공지(예: 취업성공스토리)는 채용공고가 아니므로 제외
                        if r["notice"] == "Y" and not r["company"].strip():
                            continue
                        company, title = _clean(r["company"], r["title"])
                        detail = f"{url}?Mode=View&Seq={r['seq']}" if r["seq"] else url
                        jobs.append(make_job(
                            source="학교",
                            category=board.get("label", ""),
                            id=f"jnu-{r['seq'] or r['title']}",
                            company=company,
                            title=title,
                            deadline=parse_date(r["deadline"]),
                            url=detail if cfg.get("link_to_detail", True) else url,
                        ))
                    # 게시판마다 정렬이 달라서, 진행 중인 공고가 하나도 없는 페이지가 나오면 멈춘다
                    if not rows or (open_on_page == 0 and page_no > 1):
                        break
            # 세션 쿠키가 갱신됐으면 저장해서 다음 주에 재사용
            ctx.storage_state(path=str(state_path))
        finally:
            browser.close()
    return jobs
