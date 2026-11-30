"""고용24 Open API(채용정보 목록) 수집기.

파라미터 이름/코드는 config.json의 "work24" 항목에서 바꿀 수 있다.
API가 고용형태 파라미터를 무시하더라도, 응답의 고용형태 코드(empTpCd)로
한 번 더 걸러 정규직만 남긴다.
"""
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from .common import make_job, parse_date


class Work24Error(Exception):
    pass


def _text(el, tag):
    child = el.find(tag)
    return (child.text or "").strip() if child is not None and child.text else ""


def _call(base_url, params, timeout=30):
    url = base_url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "iptv-jobs/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        raise Work24Error(f"XML 해석 실패: {body[:300]!r}") from e
    # 오류 응답 형태: <error>..</error> 또는 <messageCd>..</messageCd><message>..</message>
    err = root.find(".//error")
    if err is not None or root.tag == "error":
        raise Work24Error(f"API 오류: {ET.tostring(root, encoding='unicode')[:300]}")
    msg_cd = root.find(".//messageCd")
    if msg_cd is not None and (msg_cd.text or "").strip() not in ("", "000", "0"):
        raise Work24Error(f"API 오류 {msg_cd.text}: {_text(root, './/message')}")
    return root


def fetch(cfg, api_key):
    if not api_key:
        raise Work24Error("WORK24_API_KEY가 .env에 없습니다.")

    allowed = set(str(c) for c in cfg.get("regular_emp_codes", ["4"]))
    params = {
        "authKey": api_key,
        "callTp": "L",
        "returnType": "XML",
        "display": cfg.get("page_size", 100),
    }
    params.update({k: v for k, v in cfg.get("extra_params", {}).items() if v not in ("", None)})

    jobs = []
    for page in range(1, cfg.get("max_pages", 3) + 1):
        params["startPage"] = page
        root = _call(cfg["base_url"], params)
        items = root.findall(".//wanted")
        for w in items:
            emp_cd = _text(w, "empTpCd")
            if emp_cd and emp_cd not in allowed:
                continue  # 정규직이 아니면 제외
            sal = _text(w, "sal") or _text(w, "salTpNm")
            jobs.append(make_job(
                source="고용24",
                id="w24-" + (_text(w, "wantedAuthNo") or _text(w, "wantedInfoUrl")),
                company=_text(w, "company"),
                title=_text(w, "title"),
                region=_text(w, "region"),
                salary=sal,
                education=_text(w, "minEdubg"),
                career=_text(w, "career"),
                deadline=parse_date(_text(w, "closeDt")),
                url=_text(w, "wantedMobileInfoUrl") or _text(w, "wantedInfoUrl"),
            ))
        total = _text(root, ".//total")
        if not items or (total.isdigit() and page * int(params["display"]) >= int(total)):
            break
    return jobs
