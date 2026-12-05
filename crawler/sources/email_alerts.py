"""맞춤 공고 알림 메일 → 공고 목록.

잡코리아·원티드·링크드인·사람인에서 보내주는 "맞춤 공고 알림" 메일을
수집 전용 Gmail로 받고, 그 메일함을 IMAP으로 읽어 공고 링크를 뽑아냅니다.
사이트를 직접 크롤링하지 않고, 사이트가 공식적으로 보내준 메일만 읽습니다.

필요한 Secret: GMAIL_USER, GMAIL_APP_PASSWORD (Gmail 앱 비밀번호)

⚠️ 레포가 public이면 Actions 로그도 공개됩니다.
   이 모듈은 로그에 건수만 출력하고, 메일 제목·본문·주소는 절대 출력하지 않습니다.
"""
import email
import imaplib
import os
import re
from datetime import datetime, timedelta
from email.message import Message
from email.utils import parseaddr
from urllib.parse import unquote, urlparse

import requests
from bs4 import BeautifulSoup

from ..models import Job

# (사이트, 공고 URL에서 id를 뽑는 정규식, 정리된 공고 URL)
# 정리된 URL만 저장 → 메일 링크에 붙은 개인 추적 토큰이 공개 레포에 남지 않음
PATTERNS = [
    ("jobkorea", re.compile(r"jobkorea\.co\.kr/Recruit/GI_Read/(\d+)", re.I),
     "https://www.jobkorea.co.kr/Recruit/GI_Read/{}"),
    ("wanted", re.compile(r"wanted\.co\.kr/wd/(\d+)", re.I),
     "https://www.wanted.co.kr/wd/{}"),
    ("linkedin", re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?\s]*-)?(\d{6,})", re.I),
     "https://www.linkedin.com/jobs/view/{}/"),
    ("saramin", re.compile(r"saramin\.co\.kr/\S*?rec_idx=(\d+)", re.I),
     "https://www.saramin.co.kr/zf_user/jobs/view?rec_idx={}"),
]

# 제목 후보에서 빼는 버튼 문구
GENERIC_TEXT = {
    "지원하기", "즉시지원", "자세히 보기", "자세히보기", "공고 보기", "공고보기", "보기",
    "더보기", "바로가기", "view job", "view", "apply", "see job", "see more", "",
}
# 이런 문구가 붙은 링크는 절대 열지 않음 (수신거부 등)
UNSAFE_TEXT = ("수신거부", "수신 거부", "unsubscribe", "설정", "settings", "탈퇴")

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def match_job_url(url: str) -> tuple[str, str, str] | None:
    """URL(또는 리다이렉트 파라미터 안에 숨은 URL)에서 (site, id, 정리된 url)을 찾음"""
    candidates = [url, unquote(url), unquote(unquote(url))]
    for cand in candidates:
        for site, rx, canon in PATTERNS:
            m = rx.search(cand)
            if m:
                return site, m.group(1), canon.format(m.group(1))
    return None


def resolve_redirect(url: str, hosts: list[str], max_hops: int = 4) -> str:
    """추적용 리다이렉트 링크를 따라가 실제 공고 URL을 얻음.

    config의 redirect_hosts에 등록한 호스트만 따라가고,
    공고 URL 형태가 보이는 즉시 멈춤 (공고 페이지 자체는 열지 않음).
    """
    for _ in range(max_hops):
        host = urlparse(url).hostname or ""
        if not any(host == h or host.endswith("." + h) for h in hosts):
            return url
        try:
            r = requests.get(url, allow_redirects=False, timeout=10)
        except requests.RequestException:
            return url
        nxt = r.headers.get("Location")
        if not nxt:
            return url
        url = nxt
        if match_job_url(url):
            return url
    return url


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _company_near(anchor, title: str) -> str:
    """공고 링크 주변 블록에서 회사명으로 보이는 짧은 줄을 고름 (휴리스틱)"""
    node = anchor
    for _ in range(6):
        node = node.parent
        if node is None:
            return ""
        lines = [_clean(s) for s in node.stripped_strings]
        lines = [s for s in lines if s and s != title and s.lower() not in GENERIC_TEXT]
        if len(lines) >= 1 and len(" ".join(lines)) < 400:
            for s in lines:
                if 1 < len(s) <= 40 and not re.search(r"\d{4}[.-]\d{1,2}|D-\d+|마감|~", s):
                    return s.split("·")[0].strip()
    return ""


def parse_html(html: str, redirect_hosts: list[str] | None = None) -> list[Job]:
    """알림 메일 HTML 한 통 → Job 목록"""
    soup = BeautifulSoup(html, "html.parser")
    found: dict[str, dict] = {}  # job id → {site, url, titles, anchor}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = _clean(a.get_text(" "))
        if any(w in text.lower() for w in UNSAFE_TEXT):
            continue
        hit = match_job_url(href)
        if not hit and redirect_hosts:
            hit = match_job_url(resolve_redirect(href, redirect_hosts))
        if not hit:
            continue
        site, jid, url = hit
        key = f"{site}:{jid}"
        item = found.setdefault(key, {"site": site, "url": url, "titles": [], "anchor": a})
        if text.lower() not in GENERIC_TEXT:
            item["titles"].append(text)
            if len(text) >= max((len(t) for t in item["titles"]), default=0):
                item["anchor"] = a

    jobs = []
    for key, it in found.items():
        title = max(it["titles"], key=len) if it["titles"] else "(제목 확인 필요)"
        jobs.append(Job(
            id=key,
            source=it["site"],
            title=title,
            company=_company_near(it["anchor"], title),
            url=it["url"],
            via="mail",
        ))
    return jobs


def html_body(msg: Message) -> str:
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            payload = part.get_payload(decode=True) or b""
            charset = part.get_content_charset() or "utf-8"
            try:
                return payload.decode(charset, errors="replace")
            except LookupError:
                return payload.decode("utf-8", errors="replace")
    return ""


def iter_alert_mails(cfg: dict):
    """조건에 맞는 알림 메일을 (보낸 주소, Message)로 하나씩 돌려줌. 메일은 읽음 처리하지 않음."""
    user = os.environ.get("GMAIL_USER")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not (user and pw):
        return
    senders = [s.lower() for s in cfg.get("senders", [])]
    since = datetime.now() - timedelta(days=cfg.get("lookback_days", 3))
    since_str = f"{since.day:02d}-{MONTHS[since.month - 1]}-{since.year}"

    with imaplib.IMAP4_SSL(cfg.get("imap_host", "imap.gmail.com")) as m:
        m.login(user, pw)
        m.select(cfg.get("mailbox", "INBOX"), readonly=True)
        _, data = m.search(None, "SINCE", since_str)
        for num in data[0].split():
            _, head = m.fetch(num, "(BODY.PEEK[HEADER.FIELDS (FROM)])")
            sender = parseaddr(email.message_from_bytes(head[0][1]).get("From", ""))[1].lower()
            if not any(sender.endswith(s) for s in senders):
                continue
            _, body = m.fetch(num, "(BODY.PEEK[])")
            yield sender, email.message_from_bytes(body[0][1])


def fetch(cfg: dict, keywords: list[str]) -> list[Job]:
    if not (os.environ.get("GMAIL_USER") and os.environ.get("GMAIL_APP_PASSWORD")):
        print("[email] GMAIL_USER / GMAIL_APP_PASSWORD 없음 → 건너뜀")
        return []
    jobs: dict[str, Job] = {}
    n_mail = 0
    for _, msg in iter_alert_mails(cfg):
        n_mail += 1
        for job in parse_html(html_body(msg), cfg.get("redirect_hosts", [])):
            jobs.setdefault(job.id, job)
    print(f"[email] 알림 메일 {n_mail}통에서 공고 {len(jobs)}건")
    return list(jobs.values())
