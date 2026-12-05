"""원티드 — 웹 프론트가 사용하는 JSON 엔드포인트 (비공식).

⚠️ 공식 API가 아니므로 응답 구조/경로가 바뀔 수 있습니다.
   처음 붙일 때 브라우저 개발자도구(Network 탭)에서 실제 요청을 확인해 맞춰주세요.
"""
import time

import requests

from ..models import Job

API = "https://www.wanted.co.kr/api/v4/jobs"
HEADERS = {"User-Agent": "Mozilla/5.0 (personal job-radar; low frequency)"}


def fetch(cfg: dict, keywords: list[str]) -> list[Job]:
    jobs: list[Job] = []
    for kw in keywords:
        params = {
            "country": "kr",
            "job_sort": "job.latest_order",
            "locations": "all",
            "years": -1,
            "limit": cfg.get("limit", 50),
            "query": kw,  # TODO: 실제 검색 파라미터명 확인 필요
        }
        r = requests.get(API, params=params, headers=HEADERS, timeout=20)
        r.raise_for_status()
        for j in r.json().get("data", []):
            addr = j.get("address", {}) or {}
            jobs.append(Job(
                id=f"wanted:{j['id']}",
                source="wanted",
                title=j.get("position", ""),
                company=(j.get("company") or {}).get("name", ""),
                url=f"https://www.wanted.co.kr/wd/{j['id']}",
                location=" ".join(filter(None, [addr.get("location"), addr.get("district")])),
                deadline=(j.get("due_time") or "")[:10],
            ))
        time.sleep(1.5)
    return jobs
