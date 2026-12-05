# 채용공고 모아보기 (Job Radar) — 설계 초안

여러 채용 사이트의 공고를 **매일 자동으로 수집**해서, **한 페이지에서 보기 좋게** 정리하는 개인용 도구입니다.

```
┌──────────────────┐   cron (매일 KST 08:00, 18:00)
│  GitHub Actions  │──────────────────────────────┐
└──────────────────┘                              ▼
                                   ┌──────────────────────────┐
  config.yaml (키워드/지역/제외어) ─▶│  crawler/main.py (Python) │
                                   │  ├ sources/saramin.py    │ ← 사람인 공식 API
                                   │  ├ sources/wanted.py     │ ← 원티드 (비공식 JSON)
                                   │  └ sources/work24.py     │ ← 고용24 공공 API (TODO)
                                   └────────────┬─────────────┘
                                                │ 정규화 · 필터 · 중복제거 · 신규표시
                                                ▼
                                   docs/data/jobs.json  ──git commit──▶ GitHub Pages
                                                                         │
                                                  docs/index.html ◀──────┘
                                                  (검색·필터·D-day·북마크·지원현황)
                                                                         │
                                   (선택) 신규 공고 텔레그램 알림 ◀───────────┘
```

## 1. 핵심 기능 (MVP)

| 구분 | 내용 |
|---|---|
| 수집 | 사람인 공식 API, 원티드, (추후) 고용24·잡코리아 |
| 필터 | 포함 키워드 / 제외 키워드 / 제외 회사 / 지역 / 경력 |
| 정리 | 사이트 간 공통 스키마로 정규화, `source:id` 기준 중복 제거 |
| 신규 표시 | 처음 발견한 시각(`first_seen`) 저장 → 24시간 내 공고에 **NEW** 뱃지 |
| 마감 관리 | 마감일 D-day 표시, 마감 임박순 정렬, 마감 지난 공고 자동 정리 |
| 개인 상태 | ★ 관심 / ✔ 지원함 / ✕ 숨김 — 브라우저 `localStorage`에 저장 |
| 알림(선택) | 새 공고가 생기면 텔레그램 봇으로 요약 전송 |

## 2. 공통 데이터 스키마 (`docs/data/jobs.json`)

```json
{
  "updated_at": "2026-12-05T08:00:00+09:00",
  "jobs": [{
    "id": "saramin:12345678",
    "source": "saramin",
    "title": "마케팅 매니저 (경력 3년↑)",
    "company": "OO주식회사",
    "location": "서울 강남구",
    "career": "경력 3년↑",
    "employment": "정규직",
    "salary": "회사내규",
    "url": "https://...",
    "posted_at": "2026-12-04",
    "deadline": "2026-12-20",
    "tags": ["마케팅", "브랜드"],
    "matched": ["마케팅"],
    "first_seen": "2026-12-05T08:00:00+09:00",
    "last_seen": "2026-12-05T08:00:00+09:00"
  }]
}
```

## 3. 수집 대상별 메모 (중요)

| 사이트 | 방식 | 비고 |
|---|---|---|
| **사람인** | 공식 Open API (`oapi.saramin.co.kr`) | ✅ 가장 안정적. [사람인 API](https://oapi.saramin.co.kr)에서 access-key 발급 → GitHub Secret `SARAMIN_KEY` |
| **알림 메일** | 수집 전용 Gmail(IMAP)로 받은 맞춤 공고 알림 파싱 | ✅ 잡코리아·원티드·링크드인 커버. 사이트가 보내준 메일만 읽음 ([SETUP.md](SETUP.md) 8단계) |
| **원티드 직접** | 웹이 쓰는 JSON 엔드포인트 | ❌ GitHub Actions에서 403 차단 → 꺼둠. 알림 메일로 대체 |
| **고용24(워크넷)** | 공공데이터 Open API | ✅ 합법·안정적. 인증키 신청 필요 (TODO) |
| **잡코리아** | 공개 API 없음 | 크롤링 대신 알림 메일로 수집 |

원칙: **공식 API 우선**, 요청 간 딜레이, 하루 1~2회 정도의 낮은 빈도, robots.txt/약관 준수.

## 4. 레포 구조

```
.
├─ config.yaml                 # 검색 조건 (여자친구분 희망 조건으로 수정)
├─ requirements.txt
├─ crawler/
│  ├─ main.py                  # 실행 진입점: 수집→필터→병합→저장→알림
│  ├─ models.py                # 공통 Job 데이터클래스
│  ├─ notify.py                # 텔레그램 알림 (선택)
│  └─ sources/
│     ├─ saramin.py
│     ├─ wanted.py
│     └─ work24.py             # TODO
├─ docs/                       # GitHub Pages 루트
│  ├─ index.html
│  ├─ app.js
│  ├─ style.css
│  └─ data/jobs.json           # Actions가 갱신
└─ .github/workflows/crawl.yml
```

## 5. 세팅 순서

단계별 상세 설명은 **[SETUP.md](SETUP.md)** 참고.

## 5-1. 관심 직군 (config.yaml의 categories)

| 직군 | 주요 키워드 |
|---|---|
| 일본어 사무 | 일본어, JLPT, JPT, 일본계, 일본 무역, 통번역 |
| 인사·총무 | 인사, HR, 채용담당, 총무, 노무, 급여, 경영지원 |
| 서브컬처 | 애니메이션, 애니메이트, 굿즈, 캐릭터, 피규어, 만화, 웹툰 + 관심 회사 목록 |

두 직군 이상 걸린 공고(예: "일본계 기업 인사총무")는 **딱 맞음** 뱃지와 함께 적합도순 맨 위에 옵니다.
잡코리아·링크드인은 자동 수집 대신 **"다른 사이트에서 바로 검색"** 버튼으로 검색 결과 페이지를 바로 엽니다.

## 6. 고려사항

- **공개 범위**: 무료 계정의 GitHub Pages는 public 레포에서만 동작 → 검색 조건(희망 직무·지역)이 공개됩니다.
  민감하면 ① Pro 계정 + private 레포, 또는 ② Cloudflare Pages + Access(이메일 인증)로 배포.
- **cron은 UTC 기준**: `0 23 * * *` = KST 08:00. GitHub cron은 수 분~수십 분 지연될 수 있음.
- **60일 비활성 시 스케줄 중지**: 공고 데이터가 매일 커밋되므로 보통 문제없음.
- **커밋 히스토리 증가**: jobs.json만 커밋하므로 크게 문제되지 않음. 커지면 `gh-pages` 브랜치 force-push 방식으로 전환.

## 7. 로드맵

- [ ] v0.1 — 사람인 + 웹 목록 (이 초안)
- [ ] v0.2 — 원티드·고용24 추가, 텔레그램 알림
- [ ] v0.3 — 지원 현황을 레포 이슈/Sheets로 저장해 기기 간 동기화
- [ ] v0.4 — 공고 본문 요약·적합도 점수 (LLM API 활용, 이력서 키워드와 매칭)
