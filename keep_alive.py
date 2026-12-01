"""학교 로그인 세션 유지용. 작업 스케줄러가 주기적으로 실행한다(setup_scheduler.ps1).

게시판을 한 번 열어 취업포털·통합인증 세션의 유휴 시간을 초기화하고, 갱신된 쿠키를 school_state.json에 저장한다.
취업포털 세션만 끊겼으면 SSO로 자동 재로그인한다. 통합인증까지 끊기면 아무것도 바꾸지 않고 종료 코드 2.
비밀번호는 다루지 않는다.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "school_state.json"
LOG = ROOT / "logs" / "keep_alive.log"


def log(msg):
    LOG.parent.mkdir(exist_ok=True)
    line = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def main():
    from playwright.sync_api import sync_playwright

    from collect.school import SessionExpired, open_board

    if not STATE.exists():
        log("세션 파일 없음")
        return 2
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["school"]
    url = cfg["boards"][0]["url"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(storage_state=str(STATE), locale="ko-KR")
        page = ctx.new_page()
        page.on("dialog", lambda d: d.dismiss())
        try:
            open_board(page, url, cfg["table_id"], cfg.get("login_url"))
            ctx.storage_state(path=str(STATE))
            log("ok")
            return 0
        except SessionExpired as e:
            log(f"만료: {str(e)[:120]}")
            return 2
        except Exception as e:  # noqa: BLE001 - 네트워크 오류 등은 다음 주기에 다시
            log(f"오류: {type(e).__name__}: {(str(e).splitlines() or [''])[0][:120]}")
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
