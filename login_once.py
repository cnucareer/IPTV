"""학교 사이트에 사용자가 직접 로그인하고, 그 세션을 school_state.json에 저장한다.

비밀번호/OTP는 이 스크립트가 다루지 않는다. 열린 브라우저 창에서 직접 로그인하면,
'로그아웃' 링크가 보이는 순간 자동으로 세션을 저장하고 창을 닫는다.
기다리는 시간은 --minutes 로 정한다(기본 10분).
"""
import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "school_state.json"


def _logged_in(ctx, site, auth_cookies):
    """SSO·추가인증 화면이 아니라, 학교 포털로 돌아와 포털 로그인 쿠키가 생겼을 때만 True."""
    names = {c["name"] for c in ctx.cookies(site)}
    if not names.intersection(auth_cookies):
        return False
    for page in ctx.pages:
        try:
            if urlparse(page.url).netloc == urlparse(site).netloc and page.query_selector("a[href*='Logout']"):
                return True
        except Exception:  # noqa: BLE001 - 페이지 이동 중이면 다음 확인 때 다시
            pass
    return False


def main():
    from playwright.sync_api import sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, default=10, help="로그인을 기다리는 시간(분)")
    minutes = ap.parse_args().minutes

    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["school"]
    start = cfg.get("login_url") or (cfg.get("boards") or [{}])[0].get("url")
    if not start:
        print("config.json의 school.login_url을 먼저 입력하세요.")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(locale="ko-KR", no_viewport=True)
        page = ctx.new_page()
        page.goto(start)
        print("=" * 60)
        print(" 열린 브라우저 창에서 학교 통합인증 + 추가인증까지 마치세요.")
        print(f" 취업포털 화면으로 돌아오면 자동으로 저장하고 창을 닫습니다. (최대 {minutes}분)")
        print("=" * 60, flush=True)

        site = cfg.get("site", "https://capd.jnu.ac.kr")
        auth_cookies = set(cfg.get("auth_cookies", ["secUserID", "UserNo"]))
        deadline = time.time() + minutes * 60
        while time.time() < deadline:
            if _logged_in(ctx, site, auth_cookies):
                time.sleep(2)  # 쿠키가 모두 저장되도록 잠시 대기
                ctx.storage_state(path=str(STATE))
                browser.close()
                print(f"세션 저장 완료: {STATE}")
                return 0
            if not browser.is_connected() or not ctx.pages:
                print("브라우저 창이 닫혀서 중단했습니다. 다시 실행하세요.")
                return 1
            time.sleep(2)
        browser.close()
    print(f"{minutes}분 안에 로그인이 확인되지 않아 중단했습니다. 다시 실행하세요.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
