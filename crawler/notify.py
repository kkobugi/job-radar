"""새 공고 텔레그램 알림 (선택). Secret이 없으면 아무것도 하지 않음."""
import html
import os

import requests


def send_new_jobs(new_jobs: list[dict], site_url: str = "") -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat_id and new_jobs):
        return

    lines = [f"<b>🆕 새 채용공고 {len(new_jobs)}건</b>"]
    for j in new_jobs[:15]:
        dl = f" · ~{j['deadline'][5:]}" if j.get("deadline") else ""
        lines.append(
            f"• <a href=\"{html.escape(j['url'])}\">{html.escape(j['title'])}</a>"
            f" — {html.escape(j['company'])}{dl}"
        )
    if len(new_jobs) > 15:
        lines.append(f"…외 {len(new_jobs) - 15}건")
    if site_url:
        lines.append(f"\n👉 <a href=\"{site_url}\">전체 보기</a>")

    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": "\n".join(lines),
              "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=20,
    )
