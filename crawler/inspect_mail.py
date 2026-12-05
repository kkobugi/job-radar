"""알림 메일이 제대로 읽히는지 내 PC에서 확인하는 도구 (GitHub Actions에서는 실행하지 않음).

사용법 (PowerShell):
    $env:GMAIL_USER = "수집용주소@gmail.com"
    $env:GMAIL_APP_PASSWORD = "앱 비밀번호 16자리"
    python -m crawler.inspect_mail

메일마다 뽑힌 공고(제목/회사/링크)와, 공고로 인식되지 않은 링크의 호스트를 보여줍니다.
공고가 0건인데 같은 호스트의 링크가 많이 보이면 → 추적용 주소일 가능성이 높으니
config.yaml의 email.redirect_hosts에 그 호스트를 추가해 보세요.
"""
from collections import Counter
from email.header import decode_header, make_header
from pathlib import Path
from urllib.parse import urlparse

import yaml
from bs4 import BeautifulSoup

from .sources.email_alerts import html_body, iter_alert_mails, match_job_url, parse_html

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")).get("email", {})
    n = 0
    for sender, msg in iter_alert_mails(cfg):
        n += 1
        subject = str(make_header(decode_header(msg.get("Subject", ""))))
        html = html_body(msg)
        jobs = parse_html(html, cfg.get("redirect_hosts", []))
        print(f"\n=== [{sender}] {subject}")
        for j in jobs:
            print(f"  ✔ {j.title}  |  {j.company or '(회사명 못 찾음)'}  |  {j.url}")
        if not jobs:
            print("  (공고 0건)")
        hosts = Counter(
            urlparse(a["href"]).hostname
            for a in BeautifulSoup(html, "html.parser").find_all("a", href=True)
            if not match_job_url(a["href"])
        )
        print("  공고로 인식 안 된 링크 호스트:", dict(hosts.most_common(5)))
    if n == 0:
        print("읽은 알림 메일이 없습니다. GMAIL_USER / GMAIL_APP_PASSWORD, "
              "config.yaml의 senders·lookback_days를 확인하세요.")


if __name__ == "__main__":
    main()
