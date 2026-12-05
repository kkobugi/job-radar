from . import saramin, wanted, work24

# config.yaml의 키 이름 → 수집 함수
SOURCES = {
    "saramin": saramin.fetch,
    "wanted": wanted.fetch,
    "work24": work24.fetch,
}
