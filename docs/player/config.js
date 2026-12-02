/* IPTV 플레이어 설정
 *
 * SHEET_ID: 재생목록 구글 시트 주소에서 /d/ 와 /edit 사이의 긴 문자열.
 *   예) https://docs.google.com/spreadsheets/d/【여기】/edit
 *   시트는 [공유] → "링크가 있는 모든 사용자 · 뷰어" 로 열어 두어야 TV가 읽을 수 있다.
 *   비워 두면 같은 폴더의 sample.csv 를 재생목록으로 쓴다.
 * SHEET_NAME: 시트 아래쪽 탭 이름.
 * REFRESH_MINUTES: 시트를 다시 읽는 간격(분). 시트를 고치면 이 시간 안에 TV에 반영된다.
 * FALLBACK: 재생할 항목이 하나도 없을 때 띄울 화면.
 */
window.PLAYER_CONFIG = {
  SHEET_ID: '1wpo30bBgbuQ_glYDtv_XdKQkLmQ3U9XRHCLSneBN-L4',
  SHEET_NAME: '재생목록',
  REFRESH_MINUTES: 5,
  /* 아침 메일 Apps Script를 '웹 앱'으로 배포한 URL (…/exec). 넣으면 5분마다 "정상 재생 중" 신호를 보낸다. */
  HEARTBEAT_URL: '',
  FALLBACK: '채용공고'
};
