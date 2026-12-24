"""AI 코디 추천(S-12): 규칙이 3세트를 정하고, LLM은 그중 베스트 1개를 골라 이유 한 문장만 쓴다. 담당: AI.

흐름(방식 B2)
1. 슬롯별 후보로 '예산 안에 드는 조합'을 전부 만들고, 점수순 + 서로 다르게 3세트를 정한다(규칙).
   세트 구성과 합계 계산을 LLM에 맡기지 않는다(작은 모델은 덧셈과 선택을 자주 틀린다).
2. 세트마다 규칙이 사실 문장(스타일, 색, 합계)을 만든다. 화면에는 3세트를 다 보여 주고, 규칙 문장이 기본 이유다.
3. LLM에는 3세트를 보여 주고 베스트 1개의 번호와 이유 한 문장만 JSON으로 받는다:
   {"best":번호,"reason":"..."}
4. 번호(1~3)와 이유 문장을 검사한다(길이, 금액, 색, 다른 세트 상품명). 통과하면 그 세트를 맨 앞(베스트)으로 올리고
   이유를 LLM 문장으로 바꾼다(source="AI", bestBy="AI"). 미설정, 지연, 오류, 검사 실패면 점수 1위가
   베스트이고 모든 이유는 규칙 문장이다(source="RULE", bestBy="RULE").

DB를 읽지 않는 순수 함수라서 서비스(태성)는 후보와 조건을 dict로 넘기기만 하면 된다.
입력/출력 형식은 app/ai/OUTFIT_SPEC.md 참고.
"""

import asyncio
import itertools
import json
import logging
import re

from app.ai import llm_client
from app.core.colors import COLOR_ALIASES, COLOR_KO
from app.core.options import (
    BODY_TYPE_LABELS,
    OCCASION_LABELS,
    OCCASION_TAGS,
    PERSONAL_COLOR_COLORS,
    PERSONAL_COLOR_LABELS,
    SLOT_LABELS,
)

logger = logging.getLogger(__name__)

PICK_COUNT = 3
POOL_SIZE = 3
LLM_TIMEOUT = 20.0  # 초. LLM 호출 전체 한도
MAX_TOKENS = 250  # 번호 + 이유 한 문장 JSON. 모자라면 끊겨서 규칙으로 대체된다
REASON_MIN, REASON_MAX = 10, 200
NAME_MAX = 24



class InvalidPick(ValueError):
    """LLM 응답이 형식이나 규칙을 어겼다."""


# ---------- 후보 세트 만들기 ----------

def _combos(candidates: dict[str, list[dict]], budget: int) -> list[dict]:
    slots = list(candidates)
    if not slots or not all(candidates.values()):
        return []
    out = []
    for combo in itertools.product(*(candidates[s] for s in slots)):
        total = sum(p["price"] for p in combo)
        if total > budget:
            continue
        out.append({
            "items": dict(zip(slots, combo)),
            "total": total,
            "score": round(sum(p.get("score", 0.0) for p in combo), 3),
        })
    out.sort(key=lambda c: (-c["score"], -c["total"], tuple(p["id"] for p in c["items"].values())))
    return out


def _diff(a: dict, b: dict) -> int:
    return sum(1 for slot, p in a["items"].items() if p["id"] != b["items"][slot]["id"])


def _diverse(sets: list[dict], n: int, min_diff: int) -> list[dict]:
    chosen: list[dict] = []
    for c in sets:
        if all(_diff(c, x) >= min_diff for x in chosen):
            chosen.append(c)
            if len(chosen) == n:
                break
    return chosen


def build_pool(candidates: dict[str, list[dict]], budget: int) -> tuple[list[dict], int]:
    """예산 안 조합을 점수순으로 훑어 서로 2칸 이상 다른 세트를 모은다. 모자라면 1칸 이상으로 낮춘다.

    반환: (풀, 세트끼리 최소로 다른 칸 수). 예산 안에 드는 조합이 없으면 ([], 1).
    """
    combos = _combos(candidates, budget)
    if not combos:
        return [], 1
    for d in (min(2, len(candidates)), 1):
        pool = _diverse(combos, POOL_SIZE, d)
        if len(pool) >= min(PICK_COUNT, len(combos)):
            return pool, d
    return _diverse(combos, POOL_SIZE, 1), 1


# ---------- 규칙 이유 ----------

def _color_names(codes) -> str:
    return ", ".join(COLOR_KO.get(c, c) for c in codes)


def rule_reason(chosen: dict, ctx: dict) -> str:
    """상품 태그, 색상, 금액 같은 사실만으로 만든 이유 문장."""
    items = list(chosen["items"].values())
    tags = {t for p in items for t in p.get("styleTags", [])}
    colors = {c for p in items for c in p.get("colors", [])}
    avoid = set(ctx.get("avoidColors") or [])  # 피하는 색은 "잘 맞는 색", "좋아하는 색"으로 말하지 않는다
    occasion = ctx.get("occasion")
    label = OCCASION_LABELS.get(occasion, "일상")

    parts = []
    matched = sorted(tags & OCCASION_TAGS.get(occasion, set()))
    if matched:
        parts.append(f"{label}에 어울리는 {'·'.join(matched)} 무드로 구성했어요.")
    else:
        parts.append(f"{label} 코디로 구성했어요.")

    liked = sorted(tags & set(ctx.get("styleTags") or []))
    if liked:
        parts.append(f"선호하신 {'·'.join(liked)} 스타일이 들어 있어요.")

    pc = ctx.get("personalColor")
    good = sorted((colors & PERSONAL_COLOR_COLORS.get(pc, set())) - avoid)
    if good:
        parts.append(f"{PERSONAL_COLOR_LABELS.get(pc, '')}에 잘 맞는 {_color_names(good)} 색이 포함돼 있어요.")
    else:
        pref = sorted((colors & set(ctx.get("preferredColors") or [])) - avoid)
        if pref:
            parts.append(f"좋아하시는 {_color_names(pref)} 색이 포함돼 있어요.")

    parts.append(f"합계 {chosen['total']:,}원으로 예산 {ctx['budget']:,}원 안이에요.")
    return " ".join(parts)


def _out(chosen: dict, reason: str) -> dict:
    return {
        "items": {slot: p["id"] for slot, p in chosen["items"].items()},
        "totalPrice": chosen["total"],
        "reason": reason,
    }


def rule_pick(pool: list[dict], ctx: dict) -> list[dict]:
    return [_out(c, rule_reason(c, ctx)) for c in pool[:PICK_COUNT]]



# ---------- 프롬프트 ----------

SYSTEM_PROMPT = """당신은 패션 쇼핑몰 'CoDI'의 코디 추천 도우미입니다.
아래 [코디] 3세트 중 사용자에게 가장 잘 맞는 1세트를 고르고, 그 이유를 쓰세요.

규칙:
- 이유는 한국어 존댓말 한 문장(60자 안팎)입니다. 고른 세트의 [기본 설명]을 바탕으로 자연스럽게 쓰세요.
- 고른 세트에 적힌 상품, 가격, 스타일, 색상과 [사용자 정보]만 근거로 쓰세요. 없는 색, 상품, 가격을 지어내지 마세요.
- 이유에 '세트 1' 같은 세트 번호를 쓰지 마세요. 화면에는 번호가 나오지 않습니다.
- 설명이나 코드블록 없이 아래 JSON 한 개만 출력하세요.
{"best":번호,"reason":"이유"}"""


def _short(name: str) -> str:
    return name if len(name) <= NAME_MAX else name[: NAME_MAX - 1] + "…"


def build_user_prompt(ctx: dict, picked: list[dict]) -> str:
    """개인정보(이메일, 닉네임, 주소, 키, 몸무게 등)는 넣지 않는다. 코디에 필요한 값만 넣는다."""
    lines = ["[사용자 정보]"]
    lines.append(f"- 상황: {OCCASION_LABELS.get(ctx.get('occasion'), '일상')}")
    lines.append(f"- 예산: {ctx['budget']:,}원 이하")
    if ctx.get("bodyType") in BODY_TYPE_LABELS:
        lines.append(f"- 체형: {BODY_TYPE_LABELS[ctx['bodyType']]}")
    pc = ctx.get("personalColor")
    if pc in PERSONAL_COLOR_LABELS:
        lines.append(
            f"- 퍼스널컬러: {PERSONAL_COLOR_LABELS[pc]} (어울리는 색: {_color_names(sorted(PERSONAL_COLOR_COLORS[pc] - set(ctx.get('avoidColors') or [])))})"
        )
    if ctx.get("preferredColors"):
        lines.append(f"- 좋아하는 색: {_color_names(ctx['preferredColors'])}")
    if ctx.get("avoidColors"):
        lines.append(f"- 피하는 색: {_color_names(ctx['avoidColors'])}")
    if ctx.get("styleTags"):
        lines.append(f"- 선호 스타일: {', '.join(ctx['styleTags'])}")

    lines.append("")
    lines.append("[코디]")
    for i, c in enumerate(picked, 1):
        lines.append(f"세트 {i} (합계 {c['total']:,}원)")
        for slot, p in c["items"].items():
            tags = "·".join(p.get("styleTags", [])) or "-"
            colors = ", ".join(COLOR_KO.get(x, x) for x in p.get("colors", [])) or "-"
            lines.append(f"- {SLOT_LABELS.get(slot, slot)}: {_short(p['name'])} / {p['price']:,}원 / {tags} / {colors}")
        lines.append(f"기본 설명: {rule_reason(c, ctx)}")
    return "\n".join(lines)


def build_messages(ctx: dict, picked: list[dict]) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(ctx, picked)},
    ]


# ---------- 응답 해석과 검사 ----------

def _close_json(s: str) -> str | None:
    """끝의 닫는 괄호만 빠진 JSON을 닫아 준다. 문자열 중간에서 끊겼으면(이유가 잘렸으면) None."""
    stack, in_str, esc = [], False, False
    for ch in s:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack:
            stack.pop()
    if in_str:
        return None
    return s + "".join(reversed(stack))


_BEST_RE = re.compile(r'"best"\s*:\s*"?(\d+)"?\s*,\s*"reason"\s*:\s*"((?:[^"\\]|\\.)*)"')
_BAD_ESCAPE = re.compile(r'\\(?!["\\/bfnrtu])')  # \' 처럼 JSON에 없는 이스케이프


def _loads(chunk: str):
    """줄바꿈이 섞인 문자열도 읽는다(strict=False). 못 읽으면 JSONDecodeError."""
    return json.loads(chunk, strict=False)


def parse_best(text: str) -> tuple[int, str]:
    """LLM 응답에서 (베스트 세트 번호, 이유)를 뽑는다. 못 뽑으면 InvalidPick(다른 예외는 내보내지 않는다)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    text = _BAD_ESCAPE.sub("", text)  # 잘못된 백슬래시는 지운다("\'" -> "'")
    start = text.find("{")
    if start == -1:
        raise InvalidPick("JSON을 찾지 못했습니다.")
    data = None
    for chunk in (text[start:], _close_json(text[start:])):
        if not chunk:
            continue
        try:
            data = _loads(chunk)
            break
        except json.JSONDecodeError:
            continue
    if isinstance(data, dict):
        num, reason = data.get("best"), data.get("reason")
    else:  # JSON이 깨졌어도 번호와 이유가 끝까지 쓰였으면 쓴다
        m = _BEST_RE.search(text)
        if not m:
            raise InvalidPick("JSON 해석 실패: best와 reason을 찾지 못했습니다.")
        try:
            num, reason = int(m.group(1)), _loads('"' + m.group(2) + '"')
        except (json.JSONDecodeError, ValueError) as exc:
            raise InvalidPick(f"JSON 해석 실패: {exc}") from exc
    if isinstance(num, str) and num.strip().isdigit():
        num = int(num.strip())
    if not isinstance(num, int) or isinstance(num, bool):
        raise InvalidPick(f"best 번호가 숫자가 아닙니다: {num!r}")
    if not isinstance(reason, str):
        raise InvalidPick("이유가 문자열이 아닙니다.")
    return num, reason


_UNIT_AMOUNT = re.compile(
    r"(?:(\d+(?:\.\d+)?)\s*만)?\s*(?:(\d+(?:\.\d+)?)\s*천)?\s*(?:(\d+(?:\.\d+)?)\s*백)?\s*원"
)


def _amounts(reason: str) -> list[tuple[float, int]]:
    """이유에 적힌 금액을 (값, 허용 오차)로 뽑는다. 55,000원은 오차 0, 5만 5천원/9.8만원 같은 단위 표기는 오차 1,000원."""
    found = [(int(m.group(1).replace(",", "")), 0) for m in re.finditer(r"(\d[\d,]*)\s*원", reason)]
    for m in _UNIT_AMOUNT.finditer(reason):
        man, cheon, baek = m.groups()
        if man is None and cheon is None and baek is None:
            continue  # 숫자 없는 "원"
        value = float(man or 0) * 10_000 + float(cheon or 0) * 1_000 + float(baek or 0) * 100
        found.append((value, 1_000))
    return found


def _amount_ok(reason: str, allowed: set[int]) -> bool:
    """이유에 적힌 금액은 이 세트의 가격, 합계, 예산과 같아야 한다(5만 5천원처럼 단위로 쓴 금액은 1,000원 오차 허용)."""
    return all(any(abs(value - a) <= tol for a in allowed) for value, tol in _amounts(reason))


_COLOR_WORDS = sorted((w for w in COLOR_ALIASES if len(w) >= 2), key=len, reverse=True)


def colors_in(reason: str) -> set[str]:
    """이유에 나온 색 이름을 표준색으로 바꿔 모은다. 긴 이름부터 찾고 찾은 부분은 지워서,
    '스카이블루' 안의 '블루'를 파랑으로 잘못 읽지 않는다."""
    text = reason.lower()
    found: set[str] = set()
    for word in _COLOR_WORDS:
        if word in text:
            found.add(COLOR_ALIASES[word])
            text = text.replace(word, " ")
    return found


def _colors_ok(reason: str, set_colors: set[str]) -> bool:
    """이유에 나온 색 이름은 이 세트에 실제로 있는 색이어야 한다."""
    return colors_in(reason) <= set_colors


def check_reason(reason, chosen: dict, others: list[dict], ctx: dict) -> str:
    """이유 한 문장을 검사해 다듬은 문장을 돌려준다. 어기면 InvalidPick."""
    if not isinstance(reason, str):
        raise InvalidPick("이유가 문자열이 아닙니다.")
    reason = " ".join(reason.split())
    if not REASON_MIN <= len(reason) <= REASON_MAX:
        raise InvalidPick(f"이유 길이가 맞지 않습니다({len(reason)}자).")
    if re.search(r"[{}<>\[\]]", reason):
        raise InvalidPick("이유에 허용되지 않는 문자가 있습니다.")
    allowed = {p["price"] for p in chosen["items"].values()} | {chosen["total"], ctx["budget"]}
    if not _amount_ok(reason, allowed):
        raise InvalidPick("이유에 이 세트에 없는 금액이 있습니다.")
    set_colors = {c for p in chosen["items"].values() for c in p.get("colors", [])}
    if not _colors_ok(reason, set_colors):
        raise InvalidPick("이유에 이 세트에 없는 색이 있습니다.")
    mine = {p["name"] for p in chosen["items"].values()}
    other_names = {p["name"] for c in others for p in c["items"].values()} - mine
    if any(n in reason for n in other_names):
        raise InvalidPick("이유가 다른 세트의 상품을 말합니다.")
    return reason


# ---------- 실행 ----------

async def _ask_llm(messages: list[dict], timeout: float) -> str:
    async def run() -> str:
        parts: list[str] = []
        async for token in llm_client.stream_chat(
            messages, max_tokens=MAX_TOKENS, first_token_timeout=timeout
        ):
            parts.append(token)
        return "".join(parts)

    return await asyncio.wait_for(run(), timeout)


async def pick_outfits(candidates: dict[str, list[dict]], ctx: dict, *, timeout: float = LLM_TIMEOUT) -> dict:
    """코디 3세트를 돌려주고, 맨 앞(outfits[0])이 베스트다.

    candidates: {"TOP": [{id, name, price, styleTags, colors, score}, ...], "BOTTOM": [...], ...}
    ctx: {occasion, budget, bodyType?, personalColor?, preferredColors?, avoidColors?, styleTags?}
    반환: {"source": "AI"|"RULE", "bestBy": "AI"|"RULE", "outfits": [{"items": {슬롯: 상품id}, "totalPrice", "reason"}],
          "note": 대체 사유 또는 None, "raw": 검사에 걸린 LLM 원문 또는 None}
    - AI: LLM이 베스트를 골랐고 그 이유(outfits[0].reason)를 LLM이 썼다. 나머지 이유는 규칙 문장.
    - RULE: 점수 1위가 베스트이고 모든 이유가 규칙 문장.
    세트 구성은 항상 규칙이 정한다. outfits가 빈 목록이면 예산 안에 드는 조합이 없다는 뜻이다(서비스가 BUDGET_TOO_LOW로 처리).
    """
    picked, _ = build_pool(candidates, ctx["budget"])
    if not picked:
        return {"source": "RULE", "bestBy": "RULE", "outfits": [], "note": "예산 안에 드는 조합이 없습니다.", "raw": None}

    def fallback(note: str, raw: str | None = None) -> dict:
        logger.warning("코디 베스트를 규칙(점수 1위)으로 대체합니다: %s", note)
        if raw is not None:
            logger.warning("LLM 원문: %s", raw[:1500])
        return {"source": "RULE", "bestBy": "RULE", "outfits": rule_pick(picked, ctx), "note": note, "raw": raw}

    if not llm_client.is_configured():
        return fallback("LLM이 설정되지 않았습니다.")
    try:
        text = await _ask_llm(build_messages(ctx, picked), timeout)
    except asyncio.TimeoutError:
        return fallback(f"LLM이 {timeout:g}초 안에 답하지 않았습니다.")
    except llm_client.LLMUnavailable as exc:
        return fallback(f"LLM 사용 불가: {exc}")
    try:
        num, reason = parse_best(text)
        if not 1 <= num <= len(picked):
            raise InvalidPick(f"best 번호가 범위 밖입니다: {num}")
        best = picked[num - 1]
        reason = check_reason(reason, best, [c for c in picked if c is not best], ctx)
    except InvalidPick as exc:
        return fallback(f"LLM 응답 검사 실패: {exc}", raw=text)
    order = [best] + [c for c in picked if c is not best]  # 베스트를 맨 앞으로, 나머지는 점수순 유지
    outfits = rule_pick(order, ctx)
    outfits[0]["reason"] = reason
    return {"source": "AI", "bestBy": "AI", "outfits": outfits, "note": None, "raw": None}


def pick_outfits_sync(candidates: dict[str, list[dict]], ctx: dict, *, timeout: float = LLM_TIMEOUT) -> dict:
    """동기 엔드포인트(def)에서 부르는 용도. 이미 이벤트 루프가 돌고 있는 곳에서는 pick_outfits를 await 한다."""
    return asyncio.run(pick_outfits(candidates, ctx, timeout=timeout))
