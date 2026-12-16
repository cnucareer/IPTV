"""드라이브에 올릴 파일 만들기 → backup/IPTV_백업_날짜.zip, backup/TV설치.zip

백업에는 아래 목록에 있는 것만 넣는다. 학교 로그인 정보(school_state.json), .env, 로그, 매일 만드는 화면은 넣지 않는다.
실행: tools/백업_만들기.bat 더블클릭, 또는 python tools/make_backup.py
"""
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "backup"
FILES = ["*.py", "*.ps1", "*.bat", "*.html", "README.md", "config.json", "requirements.txt", ".env.example", ".gitignore",
         "docs/sw.js", "docs/assets/*", "docs/player/*", "docs/themes/**/*", "collect/*.py", "templates/*", "tools/*",
         "themes_src/*", "템플릿 모음.pptx", "fonts/*", "kiosk/*", "mail_report/*", "newpc/*.bat", "newpc/*.ps1", "manual/*"]
NEED = ["build.py", "login_once.py", "collect/school.py", "docs/themes/themes.json", "fonts/KoPubWorld Dotum Medium.ttf",
        "kiosk/setup_kiosk.ps1", "mail_report/Code.gs", "newpc/setup_pc.ps1", "manual/IPTV_사용매뉴얼.pdf", "manual/IPTV_설치매뉴얼.pdf"]
BAD_NAME = re.compile(r"school_state|(^|/)\.env$|\.log$|cookie|credential|__pycache__", re.I)
SECRET = re.compile(rb"AIza[\w-]{30}|gh[pousr]_\w{30}|github_pat_\w{20}|-----BEGIN [A-Z ]*PRIVATE KEY|\"storage_?state\"|\"cookies\"\s*:\s*\[")


def write(zpath, items):
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for name, f in items:
            z.write(f, name)
    print(f"{zpath.name}: 파일 {len(items)}개, {zpath.stat().st_size / 1e6:.1f} MB")


def main():
    found = {f.relative_to(ROOT).as_posix(): f for pat in FILES for f in ROOT.glob(pat) if f.is_file()}
    found = {n: f for n, f in found.items() if not Path(n).name.startswith("~$") and "__pycache__" not in n}
    missing = [n for n in NEED if n not in found]
    bad = [n for n, f in found.items() if BAD_NAME.search(n) or SECRET.search(f.read_bytes())]
    if missing or bad:
        print("백업을 만들지 않았습니다.", "없는 파일:" if missing else "", missing or "", "로그인 정보로 보이는 파일:" if bad else "", bad or "")
        return 1
    OUT.mkdir(exist_ok=True)
    write(OUT / f"IPTV_백업_{date.today():%Y%m%d}.zip", sorted(found.items()))
    write(OUT / "TV설치.zip", [(f"TV설치/{f.name}", f) for f in sorted((ROOT / "kiosk").iterdir()) if f.suffix in (".bat", ".ps1")])
    print(f"위치: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
