from . import email_alerts, saramin, wanted, work24

# config.yaml의 키 이름 → 수집 함수
# 순서 중요: 같은 공고가 메일과 API 양쪽에서 오면 뒤에 있는 API 정보(마감일 등)가 덮어씀
SOURCES = {
    "email": email_alerts.fetch,
    "saramin": saramin.fetch,
    "wanted": wanted.fetch,
    "work24": work24.fetch,
}
