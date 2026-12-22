# AI 코디 추천 (S-12) 입력/출력 명세

`POST /api/recommendations/outfits`가 쓰는 AI 쪽 모듈입니다. 담당: 성원(AI) / 서비스·API: 태성.

## 역할
| 담당 | 파일 | 하는 일 |
|---|---|---|
| 성원 | `app/ai/outfit_pick.py` | 후보 세트 풀 만들기, 프롬프트, LLM 호출, 응답 검사, 규칙 대체 |
| 성원 | `app/ai/outfit_input.py` | DB에서 입력(후보, 조건)을 만드는 예시와 실측용 실행 파일 |
| 태성 | outfit service/router | 요청 받기, `pick_outfits` 호출, 응답 모양 만들기, 저장 |

## 동작 순서 (방식 B2: 규칙이 3세트를 정하고, LLM은 베스트 1개와 그 이유만)
1. 슬롯별 후보(빌더와 같은 후보)로 **예산 안에 드는 조합을 코드가 전부 계산**하고, 점수순으로 서로 2칸 이상 다른 **3세트를 규칙이 정한다.**
   (세트 선택과 예산 합계를 LLM에 맡기지 않는다. 작은 모델은 덧셈과 선택을 자주 틀린다.)
2. 세트마다 규칙이 사실 문장(스타일, 색, 합계)을 만든다. 화면에는 3세트를 다 보여 주고, 규칙 문장이 기본 이유다.
3. LLM에는 3세트(와 규칙 문장)를 보여 주고 **베스트 1개의 번호와 이유 한 문장**만 `{"best":번호,"reason":"..."}`로 받는다.
4. 번호(1~3)와 이유를 검사한다. 통과하면 그 세트를 `outfits[0]`(베스트)으로 올리고 이유를 LLM 문장으로 바꾼다
   (`source: "AI"`, `bestBy: "AI"`). 나머지 2세트는 점수순 그대로, 이유는 규칙 문장.
5. LLM 미설정, 시간 초과(기본 20초), 오류, 검사 실패면 **점수 1위가 베스트**이고 이유는 전부 규칙 문장이다
   (`source: "RULE"`, `bestBy: "RULE"`).

세트 구성(상품 id, 합계)은 어느 경우에도 규칙이 정한 그대로다. LLM이 바꿀 수 없다.

## 입력
`pick_outfits(candidates, ctx)` (비동기), 동기 엔드포인트에서는 `pick_outfits_sync(candidates, ctx)`.

```jsonc
// candidates: 슬롯별 후보 (빌더의 CANDIDATES_PER_SLOT개)
{
  "TOP":    [{"id": 12, "name": "Wrangler 네이비 니트", "brand": "Wrangler", "price": 39900,
              "styleTags": ["미니멀", "캐주얼"], "colors": ["NAVY"], "score": 5.2}, ...],
  "BOTTOM": [...],
  "SHOES":  [...]            // include_outer면 "OUTER"도
}
// ctx: 사용자 조건 (모두 선택값. 없으면 빼거나 null)
{
  "occasion": "WORK", "budget": 100000,
  "bodyType": "NORMAL", "personalColor": "SUMMER_COOL",
  "preferredColors": ["NAVY"], "avoidColors": [], "styleTags": ["미니멀", "캐주얼"]
}
```
- `price`는 **최종가**(`sale_price`가 있으면 그 값), `colors`는 재고 있는 색, `score`는 `builder.score` 값.
- DB에서 만드는 예시는 `outfit_input.load_input(db, user_id, occasion, budget, include_outer, gender)`.
- **LLM에 보내지 않는 값**: 이메일, 닉네임, 연락처, 주소, 키, 몸무게, 신발 사이즈. (`ctx`에 넣어도 프롬프트에 쓰지 않는다. 시험으로 확인함)

## 출력
```jsonc
{
  "source": "AI",                      // 또는 "RULE"
  "bestBy": "AI",                      // 베스트(outfits[0])를 누가 골랐나: "AI" 또는 "RULE"(점수 1위)
  "outfits": [                         // 보통 3개, 맨 앞이 베스트. 예산이 빠듯하면 1~2개일 수 있음. 빈 목록이면 예산 안 조합 없음
    {"items": {"TOP": 12, "BOTTOM": 30, "SHOES": 7}, "totalPrice": 87700, "reason": "..."}
  ],
  "note": null,                        // 대체한 이유(로그용). 응답에는 안 내보내도 된다
  "raw": null                          // 검사에 걸린 LLM 원문(디버깅용). 응답에는 내보내지 않는다
}
```
- `outfits`가 빈 목록이면 서비스에서 기존처럼 `BUDGET_TOO_LOW`(400)를 내면 된다.
- `items`의 값은 상품 id이므로, 서비스에서 `to_list_item`으로 상품 정보를 채워 응답한다. 합계는 `totalPrice`를 믿지 말고 저장 전에 서버가 다시 계산해도 된다.

## 응답 검사 규칙 (하나라도 어기면 RULE로 대체)
- JSON을 읽을 수 있을 것. 끝의 닫는 괄호가 빠졌으면 닫아서 읽고, 이유 안의 줄바꿈과 `\'` 같은 잘못된 이스케이프는 고쳐서 읽는다.
  이유 중간에서 끊겼거나 읽을 수 없으면 실패(예외로 터지지 않고 항상 규칙으로 대체).
- `best`가 1~3 안의 정수일 것 (숫자 문자열 `"2"`는 허용)
- 이유는 10~200자, `{ } < > [ ]` 없음
- 금액은 **고른 세트**의 상품 가격, 합계, 예산 중 하나일 것. `55,000원`은 정확히, `5만 5천원`, `9.8만원`처럼 단위로 쓴 금액은 1,000원 오차까지 허용
- 색 이름은 고른 세트에 실제로 있는 색일 것. 긴 이름부터 찾고 지운 뒤 다음을 찾는다("스카이블루" 안의 "블루"를 파랑으로 읽지 않음)
- 다른 세트의 상품 이름이 들어가지 않을 것
- (상품 id와 슬롯, 예산 합계는 LLM이 정하지 않으므로 항상 맞다)

## 공용 상수
- 색 한글 이름: `app/core/colors.py`의 `COLOR_KO` (상품 시드 `scripts/build_catalog.py`, 추천 이유가 같이 씀 → 상품명과 이유의 표기가 같다)
- 슬롯 한글 이름: `app/core/options.py`의 `SLOT_LABELS`
- 사용자가 피하는 색(`avoidColors`)은 이유 문장에서 "잘 맞는 색", "좋아하는 색"으로 말하지 않는다.

## 서비스 연결 예시
```python
from app.ai import outfit_input, outfit_pick

def recommend(db, user, body):
    candidates, ctx = outfit_input.load_input(
        db, user.id if user else None, body.occasion, body.budget, body.include_outer, body.gender
    )
    result = outfit_pick.pick_outfits_sync(candidates, ctx)   # def 엔드포인트용 (async def면 await pick_outfits)
    if not result["outfits"]:
        raise AppError(400, "BUDGET_TOO_LOW", "이 예산으로는 코디를 만들 수 없어요. 예산을 올려 주세요.")
    ...  # items의 상품 id로 상품 조회 후 응답 구성, source는 그대로 내보낸다
```
`load_input`의 후보 고르는 부분은 `outfit/service.build`와 같은 로직이라, 한곳으로 합치는 편이 좋다
(예: `build`에서 후보 수집을 함수로 빼고 둘이 같이 쓰기).

## 실측 (LLM이 실제로 몇 초 걸리는지)
```powershell
python -m app.ai.outfit_input --user-id 2 --occasion WORK --budget 100000 --timeout 60
```
`source`, 베스트를 고른 쪽(`bestBy`), 걸린 시간, 세트와 이유가 출력된다. 검사에 걸린 문장이 있으면 `[LLM 원문]`도 나온다.
실측 결과에 따라 서비스 기본값은 `outfit_pick.LLM_TIMEOUT`(지금 20초)에서 바꾼다.

## 정해야 할 것
1. 세트끼리 **2칸 이상 다르게**(상품이 일부 겹칠 수 있음)로 충분한지, 아니면 **상품이 하나도 안 겹치게** 할지.
2. 타임아웃(지금 20초)과 화면 처리. 코디 추천의 대기 시간은 `LLM_FIRST_TOKEN_TIMEOUT`(챗봇용 10초)이 아니라 `pick_outfits(timeout=...)` 값이 첫 토큰 대기에도 적용된다. CPU 로컬 모델은 수십 초가 걸릴 수 있어서, 먼저 규칙 결과를 보여 주고
   베스트 이유만 나중에 채우는 방식도 가능하다.
3. 화면 구성: 베스트 코디(AI 이유)와 나머지 2개(규칙 문장)를 어떻게 나눠 보여 줄지. 응답에 `source`, `bestBy`, 점수를 내보낼지.
4. 발표 설명: 3세트는 점수 규칙이 정하고, AI(LLM)는 그중 베스트를 고르고 사용자 정보에 맞춘 이유를 쓴다.
   AI의 선택이 틀리거나 느리면 점수 1위로 대신한다.
