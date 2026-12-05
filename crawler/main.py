"""수집 → 필터 → 기존 데이터와 병합 → docs/data/jobs.json 저장 → (선택) 알림"""
import json
import os
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from .notify import send_new_jobs
from .sources import SOURCES

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data" / "jobs.json"
KST = timezone(timedelta(hours=9))
ETC_CATEGORY = {"id": "etc", "name": "기타 알림", "quick_search": []}


def load_existing() -> dict[str, dict]:
    if not DATA.exists():
        return {}
    return {j["id"]: j for j in json.loads(DATA.read_text(encoding="utf-8")).get("jobs", [])}


def passes(job: dict, cfg: dict) -> bool:
    title = job["title"]
    if any(x in title for x in cfg.get("exclude_keywords", [])):
        return False
    if any(x and x in job["company"] for x in cfg.get("exclude_companies", [])):
        return False
    return True


def categorize(job: dict, categories: list[dict]) -> tuple[list[str], list[str]]:
    """공고가 걸린 직군 id 목록과, 걸리게 만든 키워드 목록을 반환"""
    hay = (job["title"] + " " + " ".join(job.get("tags", []))).lower()
    cats, matched = [], []
    for c in categories:
        hits = [k for k in c.get("keywords", []) if k.lower() in hay]
        hits += [co for co in c.get("companies", []) if co.lower() in job["company"].lower()]
        if hits:
            cats.append(c["id"])
            matched += [h for h in hits if h not in matched]
    return cats, matched


def search_terms(categories: list[dict]) -> list[str]:
    """사이트에 넣을 검색어 = 모든 직군의 키워드 + 관심 회사명 (중복 제거)"""
    terms: list[str] = []
    for c in categories:
        for t in c.get("keywords", []) + c.get("companies", []):
            if t not in terms:
                terms.append(t)
    return terms


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    categories = cfg.get("categories", [])
    keywords = search_terms(categories)
    keep_mail_unmatched = cfg.get("email", {}).get("keep_unmatched", True)
    now = datetime.now(KST)
    now_iso = now.isoformat(timespec="seconds")
    today = now.strftime("%Y-%m-%d")

    # 1) 수집 — 한 사이트가 실패해도 나머지는 계속
    fetched: dict[str, dict] = {}
    failed: list[str] = []
    for name, fetch in SOURCES.items():
        src_cfg = cfg.get(name, {})
        if not src_cfg.get("enabled"):
            continue
        try:
            for job in fetch(src_cfg, keywords):
                fetched[job.id] = job.to_dict()
            print(f"[{name}] OK")
        except Exception:
            failed.append(name)
            print(f"[{name}] 실패\n{traceback.format_exc()}")

    # 2) 필터 — 제외 조건 + 어느 직군에도 안 걸리면 버림
    kept: dict[str, dict] = {}
    for jid, job in fetched.items():
        if not passes(job, cfg):
            continue
        job["categories"], job["matched"] = categorize(job, categories)
        # 알림 메일은 이미 원하는 조건으로 받은 공고 → 키워드가 안 걸려도 "기타 알림"으로 보관
        if not job["categories"] and job.get("via") == "mail" and keep_mail_unmatched:
            job["categories"] = [ETC_CATEGORY["id"]]
        if job["categories"]:
            kept[jid] = job
    fetched = kept

    # 3) 병합 — first_seen 유지, last_seen 갱신
    existing = load_existing()
    new_jobs = []
    for jid, job in fetched.items():
        prev = existing.get(jid)
        if prev:  # 메일에는 마감일 등이 없으니, 예전에 API로 받아둔 정보가 있으면 유지
            for k in ("company", "location", "career", "employment", "salary", "posted_at", "deadline"):
                if not job.get(k) and prev.get(k):
                    job[k] = prev[k]
        job["first_seen"] = prev["first_seen"] if prev else now_iso
        job["last_seen"] = now_iso
        if not prev:
            new_jobs.append(job)
        existing[jid] = job

    # 4) 정리 — 마감 지난 지 오래된 것 / 오래 안 보인 것 제거
    expired_cut = (now - timedelta(days=cfg.get("keep_expired_days", 3))).strftime("%Y-%m-%d")
    unseen_cut = (now - timedelta(days=cfg.get("keep_unseen_days", 14))).isoformat()
    jobs = [
        j for j in existing.values()
        if not (j.get("deadline") and j["deadline"] < expired_cut)
        and j["last_seen"] >= unseen_cut
    ]
    jobs.sort(key=lambda j: j["first_seen"], reverse=True)

    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        "updated_at": now_iso,
        "failed_sources": failed,
        "categories": [
            {"id": c["id"], "name": c["name"], "quick_search": c.get("quick_search", [])}
            for c in categories
        ] + ([ETC_CATEGORY] if any(ETC_CATEGORY["id"] in j["categories"] for j in jobs) else []),
        "jobs": jobs,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"총 {len(jobs)}건 (신규 {len(new_jobs)}건, 기준일 {today})")

    send_new_jobs(new_jobs, os.environ.get("SITE_URL", ""))


if __name__ == "__main__":
    main()
