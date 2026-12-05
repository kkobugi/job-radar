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

## 8단계 (추천). 맞춤 공고 알림 메일로 잡코리아·원티드·링크드인 모으기

잡코리아·원티드처럼 자동 수집이 막힌 사이트는, **사이트가 보내주는 맞춤 공고 알림 메일**을
수집 전용 Gmail로 받고 그 메일을 읽어서 목록에 합칩니다.

### 8-1. 수집 전용 Gmail 만들기
- 새 Gmail 계정을 하나 만듭니다 (예: `xxx.jobs@gmail.com`).
  여자친구분 개인 메일 대신 **전용 계정**을 쓰는 이유: 이 계정의 앱 비밀번호를 GitHub에 맡기기 때문.

### 8-2. 앱 비밀번호 발급
1. 그 계정으로 https://myaccount.google.com → **보안** → **2단계 인증** 켜기 (앱 비밀번호의 필수 조건)
2. https://myaccount.google.com/apppasswords 접속 → 앱 이름 `job-radar` 입력 → **만들기**
3. 나오는 **16자리 비밀번호**를 메모 (한 번만 보여줌)
4. Gmail 설정(⚙ → 모든 설정 보기) → **전달 및 POP/IMAP**에서 IMAP이 사용 중인지 확인
   (메뉴에 IMAP 켜기 옵션이 없으면 이미 켜져 있는 것)

### 8-3. 각 사이트에서 알림 신청 (전용 Gmail로 가입 또는 수신 메일 변경)
메뉴 이름은 사이트 개편에 따라 다를 수 있어요. "맞춤", "알림", "이메일 수신" 메뉴를 찾으면 됩니다.

| 사이트 | 설정 방법 | 추천 조건 |
|---|---|---|
| 잡코리아 | 원하는 조건으로 검색 → **검색조건 저장/알림** 또는 **맞춤채용정보** 설정 → 이메일 수신 동의 | 일본어 사무, 인사총무, 애니메이트 |
| 원티드 | 프로필의 관심 직무·키워드 설정 → **이메일 수신 설정**에서 포지션 추천 메일 켜기 | 인사, 일본어 |
| 링크드인 | 채용공고 검색 → **알림 설정(Set alert)** 켜기 → 빈도 "매일", 이메일 수신 | `Japanese HR`, `일본어`, `Animate` |
| 사람인(선택) | **맞춤공고 알림** 설정 → 이메일 수신 | API와 중복되면 자동으로 합쳐짐 |

### 8-4. Secret 등록
```powershell
gh secret set GMAIL_USER
```
→ 전용 Gmail 주소 입력
```powershell
gh secret set GMAIL_APP_PASSWORD
```
→ 16자리 앱 비밀번호 입력 (띄어쓰기 없이)

### 8-5. 내 PC에서 제대로 읽히는지 확인 (알림 메일이 몇 통 온 뒤)
```powershell
pip install -r requirements.txt
```
```powershell
$env:GMAIL_USER = "전용주소@gmail.com"; $env:GMAIL_APP_PASSWORD = "앱비밀번호"; python -m crawler.inspect_mail
```
메일마다 뽑힌 공고(제목 | 회사 | 링크)가 출력됩니다.
- 공고가 잘 나오면 → 끝. 다음 자동 실행부터 사이트에 합쳐집니다 (출처 뱃지에 ✉ 표시)
- **공고 0건**이고 "인식 안 된 링크 호스트"에 같은 주소가 많으면 → 추적용 링크라는 뜻.
  그 호스트를 `config.yaml`의 `email.redirect_hosts`에 추가 후 다시 확인
- 제목·회사명이 이상하게 뽑히면 → 출력 결과를 Claude에게 보여주고 파싱 보정 요청

> 🔒 레포가 public이라 Actions 로그도 공개됩니다. 수집 코드는 로그에 **건수만** 남기고,
> 저장하는 링크에서도 메일 속 개인 추적 토큰을 제거합니다. `inspect_mail`은 내 PC에서만 실행하세요.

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
| `[email] ... 건너뜀` | `GMAIL_USER`, `GMAIL_APP_PASSWORD` Secret 확인 |
| `[email] 실패 ... AUTHENTICATIONFAILED` | 앱 비밀번호 오타, 또는 2단계 인증이 꺼져 앱 비밀번호가 무효화됨 → 재발급 |
| `[email] 알림 메일 0통` | 아직 알림 메일이 안 왔거나, 보낸 주소가 `email.senders`에 없음 |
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
