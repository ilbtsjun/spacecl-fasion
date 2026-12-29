# CoDI

키, 몸무게, 취향, 예산에 맞춰 옷을 추천하는 패션 쇼핑몰입니다. AI 코디 추천과 상담 챗봇을 함께 제공합니다.
3명이 만든 팀 포트폴리오이며, 결제와 배송은 실제로 이루어지지 않습니다.

- 시연 주소: https://codi.flyingfox-hamal.ts.net (시연용 노트북을 켰을 때만 열립니다)
- 직접 실행하려면 [실행 방법](#실행-방법)을 참고하세요.

## 목차

- [주요 기능](#주요-기능)
- [차별점](#차별점)
- [기술 스택과 구조](#기술-스택과-구조)
- [실행 방법](#실행-방법)
- [내 포트폴리오로 사용하기](#내-포트폴리오로-사용하기)
- [한계와 앞으로 할 일](#한계와-앞으로-할-일)
- [팀](#팀)

## 주요 기능

| 구분 | 기능 |
| --- | --- |
| 쇼핑 | 상품 검색과 필터, 사이즈 추천, 장바구니, 주문(모의 결제), 주문 취소 |
| 코디 | 예산 코디, AI 코디 추천, 코디 저장 후 장바구니에 담기 |
| 상담 | 상품과 FAQ를 근거로 답하는 챗봇, 지난 대화 이어 보기 |
| 회원 | 가입, 로그인, 이메일 인증번호로 비밀번호 재설정, 스타일 프로필, 탈퇴 |
| 관리자 | 매출 대시보드, 상품과 재고, 주문, 회원, FAQ, 챗봇 로그 관리 |

## 차별점

**1. AI에게 계산을 맡기지 않습니다**

코드가 예산 안에서 코디 3세트를 만들고, AI는 그중 하나를 골라 이유를 씁니다. 그래서 AI가 없는 상품을 추천하거나 예산을 넘길 수 없습니다.
AI가 쓴 이유도 금액, 색상, 상품명이 실제 코디와 맞는지 검사한 뒤 보여 줍니다.

**2. AI가 멈춰도 서비스는 동작합니다**

AI가 늦거나, 오류가 나거나, 검사에 걸리면 코디 추천은 점수가 가장 높은 코디를, 챗봇은 FAQ 답변이나 추천 질문을 보여 줍니다. API 키가 없어도 실행할 수 있습니다.

**3. 챗봇은 실제 데이터로 답합니다**

판매 중이고 재고가 있는 상품과 등록된 FAQ를 먼저 찾아 AI에 근거로 전달합니다. 쇼핑과 관계없다고 판단한 질문에는 AI를 부르지 않고 안내 문구를 보여 줍니다.

**4. 예산 안에서 직접 코디를 완성합니다**

마음에 드는 부위는 고정하고 나머지만 다시 추천받을 수 있습니다. 상황, 선호 스타일, 퍼스널 컬러를 점수에 반영합니다.

**5. 동시에 주문해도 재고가 맞습니다**

주문할 때 상품 옵션 행을 잠가 재고보다 많이 팔리지 않게 했습니다. 시험용 데이터베이스에서 확인한 결과입니다.

| 상황 | 결과 |
| --- | --- |
| 재고 3개인 상품을 10명이 동시에 주문 | 3건 성공, 7건 거절, 재고 0개 |
| 회원과 관리자가 같은 주문을 동시에 취소 | 1건만 처리, 재고는 한 번만 복구 |
| 챗봇에 20명이 동시에 질문 (AI 응답은 3초 지연으로 대체) | 모두 응답, DB 연결 4개 사용 |

## 기술 스택과 구조

| 구분 | 기술 |
| --- | --- |
| 화면 | Vue 3, TypeScript, Pinia, Vue Router, axios, Vite |
| 서버 | Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| 데이터베이스 | PostgreSQL (테이블 22개) |
| 인증 | JWT 액세스 토큰, 교체형 리프레시 토큰(HttpOnly 쿠키), bcrypt |
| AI | Claude API (`claude-haiku-5-5`), SSE 스트리밍 |

```mermaid
flowchart LR
    U[브라우저] --> V[Vite 서버<br/>화면]
    V -->|/api, /uploads| F[FastAPI]
    F --> D[(PostgreSQL)]
    F --> C[Claude API]
    F --> G[Gmail SMTP]
```

```text
backend/
  app/ai/         질문 분류, 상품과 FAQ 검색, 코디 선택, AI 답변 검사
  app/core/       설정, DB 연결, 보안, 오류 처리, 요청 횟수 제한
  app/domains/    회원, 상품, 장바구니, 주문, 코디, 챗봇, FAQ, 관리자
  alembic/        DB 테이블 변경 기록
  data/           예시 상품 300개와 이미지
  scripts/        예시 데이터 등록
frontend/
  src/views/      화면
  src/components/ 공통 부품, 챗봇, 관리자 화면
  src/stores/     로그인, 주문 상태
```

## 실행 방법

Windows PowerShell 기준입니다. macOS와 Linux에서는 `.venv\Scripts\python.exe`를 `.venv/bin/python`으로, `Copy-Item`을 `cp`로 바꾸면 됩니다.

### 1. 준비물

- Python 3.12
- Node.js 22.18 이상 또는 24.12 이상
- PostgreSQL (18에서 확인)
- 선택: [Claude API 키](https://platform.claude.com), Gmail 앱 비밀번호

### 2. 코드 받기

```powershell
git clone https://github.com/ilbtsjun/spacecl-fasion.git
cd spacecl-fasion
```

### 3. 데이터베이스 만들기

pgAdmin의 Query Tool이나 `psql`에서 실행합니다.

```sql
CREATE DATABASE codi;
```

### 4. 서버 설정

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`backend/.env`를 열어 값을 채웁니다. 이 파일은 커밋하지 않습니다.

| 이름 | 필요 | 설명 |
| --- | --- | --- |
| `DATABASE_URL` | 필수 | `user`와 `pw`를 내 PostgreSQL 계정으로 변경. 비밀번호의 `@`, `/`, `:` 같은 기호는 URL 인코딩(`@`는 `%40`) |
| `JWT_SECRET` | 필수 | 아래 명령으로 만든 임의의 문자열 |
| `SEED_PASSWORD` | 권장 | 예시 계정 4개의 비밀번호. 8자 이상으로 직접 정합니다. 비우면 예시 계정과 주문이 만들어지지 않습니다 |
| `ANTHROPIC_API_KEY` | 선택 | 비우면 AI 대신 기본 추천과 FAQ로 답합니다. 넣으면 사용량만큼 요금이 나옵니다 |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | 선택 | 비우면 비밀번호 재설정 인증번호를 서버 창에 표시합니다 |

```powershell
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 5. 테이블과 예시 데이터 만들기

`backend` 폴더에서 실행합니다.

```powershell
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m scripts.seed
```

상품 300개, FAQ 16개, 회원 4명, 최근 7일 주문 30건이 등록됩니다.

### 6. 서버와 화면 켜기

첫 번째 창 (`backend` 폴더):

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

두 번째 창 (`frontend` 폴더):

```powershell
npm ci
npm run dev
```

- 화면: http://localhost:5173
- API 문서: http://localhost:8000/api/docs
- 서버 상태: http://localhost:8000/api/health (`{"db":"ok"}`가 나오면 정상)

### 7. 예시 계정

비밀번호는 모두 `.env`의 `SEED_PASSWORD`에 넣은 값입니다.

| 이메일 | 용도 |
| --- | --- |
| `user1@example.com` | 키, 몸무게, 취향이 등록된 회원. 사이즈 추천과 AI 코디 확인용 |
| `user2@example.com`, `user3@example.com` | 프로필이 없는 회원 |
| `admin@example.com` | 관리자. `/admin` 화면 확인용 |

### 자주 생기는 문제

| 증상 | 확인할 것 |
| --- | --- |
| 서버가 `ValidationError`로 멈춤 | `backend` 폴더에서 실행했는지, `.env`에 `DATABASE_URL`과 `JWT_SECRET`이 있는지 |
| `/api/health`가 `"db":"down"` | PostgreSQL이 켜져 있는지, `DATABASE_URL`의 계정과 DB 이름이 맞는지 |
| 상품이나 이미지가 보이지 않음 | 5번의 `scripts.seed`를 실행했는지 |
| 로그인이 안 됨 | `SEED_PASSWORD`를 채운 뒤 `scripts.seed`를 다시 실행 (이미 만든 계정의 비밀번호는 바뀌지 않음) |

## 내 포트폴리오로 사용하기

### 팀원

1. **프로필에 고정하기**: GitHub 프로필의 `Customize your pins`에서 이 저장소를 고를 수 있습니다. 최근 1년 안에 기여한 공개 저장소는 복사본 없이도 고정할 수 있습니다.
2. **따로 관리하려면 Fork**: 오른쪽 위 `Fork`를 누르면 커밋 기록이 그대로 유지된 복사본이 생깁니다. 본인 소유라 1년이 지나도 고정할 수 있지만, 복사본에 새로 올린 커밋은 기여 그래프에 표시되지 않습니다. 파일만 새 저장소에 올리면 누가 무엇을 만들었는지 기록이 사라집니다.
3. **내 커밋이 연결됐는지 확인**: 커밋에 적힌 이메일이 GitHub 계정에 등록되어 있고, 그 커밋이 기본 브랜치(`main`)에 있어야 기여 그래프에 표시됩니다. 연결되지 않았다면 GitHub의 `Settings > Emails`에서 그 이메일을 추가합니다.
4. **내 역할 적기**: 팀 프로젝트임을 밝히고, 맡은 기능과 해결한 문제를 [팀](#팀) 표를 바탕으로 씁니다.

### 복사본을 직접 공개할 때 바꿀 것

| 위치 | 바꿀 내용 |
| --- | --- |
| `backend/.env` | DB 계정, `JWT_SECRET`, API 키, 메일 계정을 모두 본인 것으로 새로 발급 |
| `frontend/src/assets/legal/privacy.txt`, `terms.txt` | 문의처, 실제로 쓰는 외부 서비스 |
| `README.md` | 시연 주소 |
| `frontend/vite.config.ts` | `.ts.net`이 아닌 주소를 쓰면 `preview.allowedHosts`에 추가 |

### 내 컴퓨터를 잠시 외부에 공개하기

클라우드 서버 없이 시연할 때 쓰는 방법입니다. [Tailscale](https://tailscale.com)에 가입하고 설치한 뒤 진행합니다.

1. `backend/.env`에서 `COOKIE_SECURE=True`, `API_DOCS=False`로 바꾸고 서버를 켭니다. (`--reload` 없이 실행)
2. `frontend` 폴더에서 화면을 빌드하고 켭니다.

   ```powershell
   npm run build
   npm run preview
   ```

3. 새 창에서 외부 주소를 엽니다. 표시되는 `https://...ts.net` 주소로 접속합니다.

   ```powershell
   tailscale funnel 4173
   ```

컴퓨터를 끄면 주소도 닫힙니다. 화면 코드를 고치면 다시 빌드해야 반영됩니다. 항상 열어 두려면 클라우드 서버에 배포하고, Vite 미리보기 서버 대신 Nginx 같은 웹 서버를 사용하세요.

## 한계와 앞으로 할 일

### 현재 한계

- 노트북 한 대에서 실행합니다. 서버가 꺼지면 접속할 수 없습니다.
- 요청 횟수 제한과 재설정 인증번호를 서버 메모리에 보관합니다. 서버를 여러 대로 늘리면 서로 공유되지 않습니다.
- 새 회원이 장바구니에 처음 담는 요청을 동시에 여러 번 보내면 일부가 500 오류로 실패할 수 있습니다.
- FAQ는 단어가 겹치는 정도로 찾습니다. 표현이 많이 다른 질문은 찾지 못할 수 있습니다.
- 자동 테스트가 없습니다. PC 화면만 지원합니다.

### 추가로 해 볼 수 있는 것

| 분야 | 내용 |
| --- | --- |
| 기능 | 찜, 리뷰, 가입 직후 취향 입력, 가진 옷을 등록하는 내 옷장, 테스트 결제 연동 |
| 서버 | 장바구니 동시 생성 오류 수정, 요청 제한과 인증번호를 Redis로 이동 |
| AI | FAQ를 뜻으로 찾는 벡터 검색(pgvector), 추천 결과에 대한 사용자 평가 수집 |
| 품질 | pytest로 주문과 재고 테스트, 화면 자동 테스트 |
| 배포 | Docker로 실행 환경 통일, 클라우드 배포, GitHub Actions 자동 배포 |
| 화면 | 휴대폰 화면 지원 |

팀원이 각자 이어서 개발한다면 이 표에서 하나를 골라 구현하면 본인의 기여가 분명해집니다.

## 팀

| 이름 | GitHub | 담당 |
| --- | --- | --- |
| 전태성 | [ilbtsjun](https://github.com/ilbtsjun) | PM, 백엔드 API, DB 설계, 인증, 주문과 재고, 예산 코디 로직, AI 코디와 챗봇 화면, 외부 공개 |
| 이다현 | [dahyunnun-sketch](https://github.com/dahyunnun-sketch) | 프론트엔드, UI 디자인, 쇼핑, 회원, 예산 코디, 관리자 화면 |
| 염성원 | [SaltCastle1](https://github.com/SaltCastle1) | AI 챗봇, 질문 분류, 상품과 FAQ 검색, AI 코디 선택과 답변 검사 |

브랜치는 기능별로 만들어 `dev`에 병합하고, 완성된 내용을 `main`에 모읍니다.

## 데이터 출처

상품 정보와 이미지는 Kaggle의 [Fashion Product Images Dataset](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-dataset)을 가공했습니다. 상품 데이터의 라이선스는 [backend/data/LICENSE](backend/data/LICENSE)에 있습니다. 가격은 원화로 바꾸고, 설명과 재고는 시연용으로 만들었습니다.
