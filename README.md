# IPTV 채용공고 사이니지

매주 금요일 07:00에 고용24(정규직)와 학교 채용게시판 공고를 모아 16:9 슬라이드 웹페이지를 만들고 GitHub Pages에 올립니다.
IPTV에는 GitHub Pages 주소 하나만 등록해 두면 됩니다. PC는 업데이트할 때만 켜져 있으면 돼요.

## 새 재생기와 템플릿 (2026-12-16)

- TV는 `docs/player/`(Chrome 키오스크)가 구글 시트 '재생목록' 탭대로 재생하고, 배경·색은 같은 표의 '템플릿' 칸에서 줄마다 고른다(비우면 자동 = 계절).
- 템플릿 8종(목록용·상세용 그림 2장씩): `tools/make_themes.py` + `themes_src/` → `docs/themes/`. 화면은 주소의 `?theme=이름`으로 바뀌고, 없으면 예전 크리스마스 화면(업체 플레이어용).
- 드라이브 백업: `tools/백업_만들기.bat`. 새 PC 준비, TV 설치 파일, 매뉴얼은 저장소가 아니라 백업 zip에 들어 있다.

## 처음 한 번만 하는 설정

1. **패키지 설치**
   ```powershell
   python -m pip install -r requirements.txt
   python -m playwright install chromium
   ```
2. **고용24 인증키** — work24.go.kr 로그인 → OPEN-API → 서비스 신청(채용정보). 받은 키를 `.env.example`을 복사한 `.env`에 넣습니다.
3. **학교 게시판 설정** — 전남대 취업진로포털 일반채용(`RegProgram3.aspx`)이 이미 들어 있어요.
   추천채용(`RegProgram2.aspx`) 등을 더 넣으려면 `config.json`의 `school.boards`에 한 줄 추가하세요(같은 화면 구조일 때).
   제목에 `exclude_keywords`(인턴·계약직 등)가 들어간 공고는 정규직이 아니라고 보고 뺍니다.
4. **학교 로그인** — `school_login_and_update.bat`을 더블클릭 → 열린 창에서 통합인증으로 직접 로그인 → 위쪽에 '로그아웃'이 보이면 콘솔에서 Enter.
   로그인 세션은 `school_state.json`에 저장됩니다. 이 파일이 있으면 그 계정으로 포털에 들어갈 수 있으니 다른 곳에 복사하지 마세요.
   관리자 권한이 없는 일반 계정으로 로그인하는 것을 권장합니다.
5. **GitHub Pages**
   - Git for Windows를 설치하고, GitHub에 저장소를 하나 만듭니다.
   - 이 폴더의 PowerShell에서 `./publish_setup.ps1 https://github.com/<아이디>/<저장소>.git` 실행 (처음 한 번 GitHub 로그인 창이 뜹니다).
   - 저장소 Settings → Pages → Branch: `main`, 폴더 `/docs`.
   - 생성된 주소(`https://<아이디>.github.io/<저장소>/`)를 IPTV에 등록합니다.
6. **자동 실행 등록** — PowerShell에서 `./setup_scheduler.ps1` 실행.

## 평소 운영

- 채용공고는 **평일(월~금) 09:30**에 자동 업데이트됩니다. 그 시간에 PC가 꺼져 있었다면 다음에 켤 때 자동으로 실행됩니다.
- "school login needed" 알림이 뜨면 `school_login_and_update.bat`을 실행해 다시 로그인하세요.
  그 전까지는 고용24 공고와 지난번 학교 공고(마감 안 지난 것)로 송출됩니다.
- 수집이 실패해도 지난번 데이터로 송출하고, 로그는 `logs/`에 남습니다.
- 화면만 미리 보기: `python build.py --sample` 후 `docs/index.html` 열기.

## 두 번째 화면: 취업프로그램 · 채용설명회

- 주소: `https://cnucareer.github.io/IPTV/programs/` (IPTV에는 `IPTV_취업프로그램_바로가기.html` 등록)
- 출처: 채용설명회/상담회(`RegProgram5.aspx`), 취업프로그램 신청 및 조회(`RegProgram.aspx`). 신청이 마감되지 않은 항목만 신청 마감 임박 순으로 보여 줍니다.
- 한 화면에 1건씩: 왼쪽에 상세 페이지 포스터(`docs/programs/posters/`), 오른쪽에 일시·장소·신청기간·인원·QR.
- **평일(월~금) 09:00**에 `run_programs.ps1`이 수집하고 올립니다(작업 이름 "IPTV Programs Daily Update", `setup_scheduler.ps1`이 두 작업을 모두 등록). 로그인 세션은 채용공고와 같은 것을 씁니다.
- 화면만 미리 보기: `python build_programs.py --sample` 후 `docs/programs/index.html` 열기.
- 설정은 `config.json`의 `programs` 항목(게시판 열 번호, 제목, 넘김 간격)에서 바꿉니다.

## 학교 로그인 유지

- "IPTV School Session Keep-Alive" 작업이 PC가 켜져 있는 동안 30분마다 `keep_alive.py`를 실행해 로그인을 살려 둡니다(기록: `logs/keep_alive.log`).
- 취업포털 세션만 끊긴 경우에는 수집할 때 통합인증(SSO)으로 자동 재로그인합니다(비밀번호 입력 없음).
- PC가 절전 상태로 밤을 넘기면 통합인증 세션도 끊길 수 있습니다. 그래서 평일 **08:45**에 "IPTV Morning Login Check"가 로그인 상태를 확인하고,
  끊겼으면 학교 로그인 창을 띄웁니다(살아 있으면 아무것도 안 뜸). 09:00 이후에 로그인을 마치면 프로그램 화면을 바로 갱신합니다.
- 언제든 직접 로그인하려면 `school_login_and_update.bat`을 실행하세요.

## 설정 (`config.json`)

| 항목 | 설명 |
|---|---|
| `display.cards_per_slide` / `slide_seconds` | 한 화면 공고 수, 넘김 간격(초) |
| `display.school_name` | 제목 위에 표시할 학교 이름 |
| `work24.extra_params.region` 등 | 지역/직종 필터(고용24 코드값) |
| `work24.regular_emp_codes` | 정규직으로 인정할 고용형태 코드 |
| `school.link_to_detail` | `false`면 QR이 학교 게시판 주소로 연결(상세는 로그인 필요) |
