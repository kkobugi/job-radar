"""고용24(구 워크넷) 채용정보 Open API — TODO.

1. https://www.work24.go.kr 의 OpenAPI 메뉴에서 '채용정보' API 인증키 신청
2. GitHub Secret `WORK24_KEY` 등록
3. 응답(XML)을 파싱해 Job 리스트로 변환
"""
from ..models import Job


def fetch(cfg: dict, keywords: list[str]) -> list[Job]:
    print("[work24] 아직 구현되지 않음")
    return []
