"""공통 유틸: 공고 표준 형식, 날짜 파싱."""
import re
from datetime import date

# 모든 수집기는 아래 키를 가진 dict 리스트를 반환한다.
JOB_KEYS = ("source", "category", "id", "company", "title", "region", "salary",
            "education", "career", "deadline", "url")


def make_job(**kw):
    job = {k: (kw.get(k) or "") for k in JOB_KEYS}
    for k in JOB_KEYS:
        if isinstance(job[k], str):
            job[k] = " ".join(job[k].split())  # 줄바꿈/중복 공백 정리
    return job


_DATE_RE = re.compile(r"(\d{2,4})[-./](\d{1,2})[-./](\d{1,2})")


def parse_date(text):
    """'25-01-15', '2025.01.15', '채용시까지 25-01-15' 등에서 날짜를 뽑아 'YYYY-MM-DD'로. 없으면 ''."""
    if not text:
        return ""
    m = _DATE_RE.search(str(text))
    if not m:
        return ""
    y, mo, d = (int(x) for x in m.groups())
    if y < 100:
        y += 2000
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return ""
