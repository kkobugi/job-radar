"""사람인 공식 Open API — https://oapi.saramin.co.kr/guide/job-search"""
import os
import time
from datetime import datetime, timezone, timedelta

import requests

from ..models import Job

API = "https://oapi.saramin.co.kr/job-search"
KST = timezone(timedelta(hours=9))


def _date(ts) -> str:
    try:
        return datetime.fromtimestamp(int(ts), KST).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return ""


def fetch(cfg: dict, keywords: list[str]) -> list[Job]:
    key = os.environ.get("SARAMIN_KEY")
    if not key:
        print("[saramin] SARAMIN_KEY 없음 → 건너뜀")
        return []

    jobs: list[Job] = []
    for kw in keywords:
        params = {
            "access-key": key,
            "keywords": kw,
            "loc_cd": ",".join(cfg.get("loc_cd", [])),
            "count": cfg.get("count", 110),
            "sort": "pd",  # 게시일 역순
            "fields": "posting-date,expiration-date,keyword-code",
        }
        r = requests.get(API, params=params, headers={"Accept": "application/json"}, timeout=20)
        r.raise_for_status()
        for j in r.json().get("jobs", {}).get("job", []):
            pos = j.get("position", {})
            # 상시채용 등은 마감 timestamp가 아주 먼 미래로 오는 경우가 있음
            deadline = _date(j.get("expiration-timestamp"))
            if j.get("close-type", {}).get("code") in ("3", "4"):  # 3=상시, 4=채용시
                deadline = ""
            jobs.append(Job(
                id=f"saramin:{j['id']}",
                source="saramin",
                title=pos.get("title", ""),
                company=j.get("company", {}).get("detail", {}).get("name", ""),
                url=j.get("url", ""),
                location=pos.get("location", {}).get("name", "").replace("&gt;", ">"),
                career=pos.get("experience-level", {}).get("name", ""),
                employment=pos.get("job-type", {}).get("name", ""),
                salary=j.get("salary", {}).get("name", ""),
                posted_at=_date(j.get("posting-timestamp")),
                deadline=deadline,
                tags=[t.strip() for t in j.get("keyword", "").split(",") if t.strip()],
            ))
        time.sleep(1)  # API 예의상 딜레이
    return jobs
