"""알림 메일 파싱 테스트 (실제 메일이 아닌, 비슷한 구조로 만든 예시 HTML).

실행: python -m unittest discover tests
"""
import unittest
from unittest import mock

from crawler.sources import email_alerts as ea

JOBKOREA_LIKE = """
<table>
  <tr><td>
    <p>OO재팬코리아</p>
    <a href="https://www.jobkorea.co.kr/Recruit/GI_Read/45678901?Oem_Code=C1&amp;tracking=abc">
      일본계 기업 인사총무 담당자 (일본어 가능자)</a>
    <p>서울 중구 · 경력 2년↑ · ~12/20</p>
    <a href="https://www.jobkorea.co.kr/Recruit/GI_Read/45678901">지원하기</a>
  </td></tr>
  <tr><td><a href="https://www.jobkorea.co.kr/unsubscribe?u=me">수신거부</a></td></tr>
</table>
"""

LINKEDIN_LIKE = """
<div>
  <a href="https://www.linkedin.com/comm/jobs/view/3987654321/?trackingId=XYZ&amp;refId=1">
    HR Coordinator (Japanese speaker)</a>
  <div>Animate Korea · Seoul</div>
</div>
"""

WRAPPED_LIKE = """
<a href="https://click.example-mail.com/c?u=https%3A%2F%2Fwww.wanted.co.kr%2Fwd%2F123456%3Futm_source%3Dmail">
  굿즈 MD (애니메이션 IP)</a><span>애니플러스</span>
"""


class ParseTest(unittest.TestCase):
    def test_jobkorea(self):
        jobs = ea.parse_html(JOBKOREA_LIKE)
        self.assertEqual(len(jobs), 1)  # 같은 공고 링크 2개 → 1건, 수신거부 링크 무시
        j = jobs[0]
        self.assertEqual(j.id, "jobkorea:45678901")
        self.assertEqual(j.title, "일본계 기업 인사총무 담당자 (일본어 가능자)")
        self.assertEqual(j.company, "OO재팬코리아")
        self.assertEqual(j.url, "https://www.jobkorea.co.kr/Recruit/GI_Read/45678901")  # 추적 파라미터 제거
        self.assertEqual(j.via, "mail")

    def test_linkedin(self):
        j = ea.parse_html(LINKEDIN_LIKE)[0]
        self.assertEqual(j.id, "linkedin:3987654321")
        self.assertEqual(j.url, "https://www.linkedin.com/jobs/view/3987654321/")
        self.assertEqual(j.company, "Animate Korea")

    def test_url_hidden_in_redirect_param(self):
        j = ea.parse_html(WRAPPED_LIKE)[0]
        self.assertEqual(j.id, "wanted:123456")
        self.assertEqual(j.url, "https://www.wanted.co.kr/wd/123456")

    def test_redirect_only_for_listed_hosts(self):
        html = '<a href="https://trk.mailer.com/r/abc">마케팅 매니저</a>'
        self.assertEqual(ea.parse_html(html), [])  # 등록 안 된 호스트는 따라가지 않음

        resp = mock.Mock(headers={"Location": "https://www.wanted.co.kr/wd/777?x=1"})
        with mock.patch.object(ea.requests, "get", return_value=resp) as get:
            jobs = ea.parse_html(html, ["mailer.com"])
        get.assert_called_once()
        self.assertEqual(jobs[0].id, "wanted:777")

    def test_unsubscribe_never_followed(self):
        html = '<a href="https://trk.mailer.com/r/unsub">Unsubscribe</a>'
        with mock.patch.object(ea.requests, "get") as get:
            self.assertEqual(ea.parse_html(html, ["mailer.com"]), [])
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
