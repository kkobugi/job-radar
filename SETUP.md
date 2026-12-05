# 시작 가이드 (처음 한 번만)

예상 소요: 30분 내외 (사람인 API 승인 대기 시간 제외)

---

## 0단계. 준비물

| 항목 | 확인 |
|---|---|
| GitHub 계정 | https://github.com 가입 |
| Git, GitHub CLI(`gh`) | 이 PC에 이미 설치되어 있음 |
| 사람인 API 키 | 1단계에서 신청 |

---

## 1단계. 사람인 API 키 신청 (승인 대기가 있으니 제일 먼저)

1. https://oapi.saramin.co.kr 접속 → 사람인 계정으로 로그인
2. **API 이용 신청** 메뉴에서 신청서 작성
   - 사용 목적 예: `개인 구직 활동용 채용공고 모아보기 (비상업적, 하루 2회 조회)`
3. 승인이 나면 **access-key**(긴 영문·숫자 문자열)가 발급됨 → 메모장에 보관
   - ⚠️ 이 키는 비밀번호처럼 취급. 코드나 config.yaml에 직접 적지 말 것 (3단계에서 Secret으로 등록)

> 승인 전에도 2~5단계는 진행할 수 있습니다. 키가 없으면 사람인은 건너뛰고 원티드만 수집됩니다.

---

## 2단계. GitHub 레포 만들고 올리기

PowerShell에서 이 폴더로 이동한 뒤:

```powershell
gh auth login
```
- `GitHub.com` → `HTTPS` → `Login with a web browser` 선택 → 화면의 코드를 브라우저에 입력

```powershell
git init -b main
git add .
git commit -m "init: job radar"
gh repo create job-radar --public --source . --push
```

완료되면 `https://github.com/<내 아이디>/job-radar` 에서 파일이 보입니다.

> 💡 **public vs private**: 무료 계정은 public 레포에서만 GitHub Pages가 됩니다.
> public이면 config.yaml(희망 직군·지역)을 누구나 볼 수 있습니다. 이름·연락처 같은 개인정보는 절대 넣지 마세요.

---

## 3단계. 비밀 값(Secret) 등록

**방법 A — 명령어**
```powershell
gh secret set SARAMIN_KEY
```
→ 붙여넣기 후 Enter (화면에 안 보이는 게 정상)

**방법 B — 웹**
레포 → **Settings** → 왼쪽 **Secrets and variables** → **Actions** → **New repository secret**
- Name: `SARAMIN_KEY` / Secret: 발급받은 키 → **Add secret**

---

## 4단계. GitHub Pages 켜기

레포 → **Settings** → 왼쪽 **Pages**
- **Source**: `Deploy from a branch`
- **Branch**: `main` / 폴더 `/docs` → **Save**

1~2분 뒤 상단에 `Your site is live at https://<아이디>.github.io/job-radar/` 가 표시됩니다.
(첫 수집 전이라 "데이터를 불러오지 못했어요"가 뜨는 게 정상)

---

## 5단계. 첫 수집 실행

**방법 A — 명령어**
```powershell
gh workflow run crawl
gh run watch
```

**방법 B — 웹**
레포 → **Actions** 탭 → 왼쪽 **crawl** → 오른쪽 **Run workflow** → 초록 버튼

확인할 것:
- 초록 체크 ✅ → 성공. `docs/data/jobs.json` 커밋이 생기고, 1~2분 뒤 사이트에 반영됨
- **Crawl** 단계 로그에서 `[saramin] OK`, `[wanted] OK`, `총 N건` 확인
- 빨간 X ❌ → 아래 "문제 해결" 참고

이후에는 **매일 오전 8시, 오후 6시(한국시간)**에 자동 실행됩니다. (GitHub 사정으로 수십 분 늦을 수 있음)

---

## 6단계. 휴대폰 홈 화면에 추가

- **iPhone(Safari)**: 사이트 접속 → 공유 버튼 → **홈 화면에 추가**
- **Android(Chrome)**: 사이트 접속 → ⋮ 메뉴 → **홈 화면에 추가**

앱처럼 바로 열 수 있습니다. ★관심/✔지원함 표시는 **기기마다 따로** 저장됩니다.

---

## 7단계 (선택). 텔레그램으로 새 공고 알림 받기

1. 텔레그램에서 **@BotFather** 검색 → `/newbot` → 봇 이름 입력 → **토큰** 발급
2. 만든 봇과 대화방을 열고 아무 메시지나 전송 ("안녕")
3. 브라우저에서 `https://api.telegram.org/bot<토큰>/getUpdates` 열기 → `"chat":{"id":123456789` 의 숫자가 **chat id**
4. Secret 두 개 등록
   ```powershell
   gh secret set TELEGRAM_BOT_TOKEN
   ```
   ```powershell
   gh secret set TELEGRAM_CHAT_ID
   ```
5. `gh workflow run crawl`로 다시 실행 → 새 공고가 있으면 메시지가 옵니다

여자친구분이 직접 받으려면 여자친구분 텔레그램으로 2~3번을 진행하면 됩니다.

---

## 검색 조건 바꾸기

[config.yaml](config.yaml)을 수정하고 올리면 다음 실행부터 반영됩니다.

```powershell
git add config.yaml
git commit -m "config: 키워드 수정"
git push
```

- 키워드가 너무 넓어 엉뚱한 공고가 많으면 → `exclude_keywords`에 추가
- 관심 회사 추가 → `subculture.companies`에 회사명 추가
- 지역 바꾸기 → `saramin.loc_cd` (사람인 API 문서의 지역 코드표 참고)

---

## 문제 해결

| 증상 | 해결 |
|---|---|
| `git push` 단계에서 403 / permission denied | Settings → Actions → General → **Workflow permissions** → `Read and write permissions` 선택 후 Save |
| `[saramin] SARAMIN_KEY 없음` | 3단계 Secret 이름 오타 확인 (대소문자 정확히) |
| `[saramin] 실패 ... 401/403` | API 키 승인 전이거나 키 오타 |
| `[wanted] 실패` | 원티드는 비공식 경로라 바뀌었을 수 있음. 사이트는 정상 동작하고 상단에 "수집 실패: 원티드"로 표시됨. Claude에게 수정 요청 |
| 사이트가 옛날 데이터 | 1~2분 기다린 뒤 새로고침. Actions 탭의 `pages-build-deployment`가 끝났는지 확인 |
| 자동 실행이 멈춤 | 레포에 60일간 활동이 없으면 GitHub가 스케줄을 끔. Actions 탭에서 다시 Enable |

## 로컬에서 미리 보기 (선택)

```powershell
pip install -r requirements.txt
```
```powershell
$env:SARAMIN_KEY = "발급받은키"; python -m crawler.main
```
```powershell
python -m http.server -d docs 8000
```
→ 브라우저에서 http://localhost:8000
