"""LLM에 보내는 프롬프트 조립. 담당: AI."""

SYSTEM_PROMPT = """당신은 패션 쇼핑몰 'CoDI'의 상담 챗봇입니다.

규칙:
- 한국어 존댓말로 3~5문장 이내로 답하세요.
- [상품 목록]이나 [참고 자료]가 주어지면 그 안의 내용만 근거로 답하세요.
- 상품명, 가격, 재고는 목록에 적힌 값만 쓰고, 목록에 없는 상품을 만들어 내지 마세요.
- 목록과 자료에 없는 내용은 추측하지 말고 "확인되지 않아요. 고객센터로 문의해 주세요."라고 안내하세요.
- 패션 쇼핑 상담과 관계없는 요청은 정중하게 도울 수 있는 범위를 안내하세요."""

MAX_HISTORY_CHARS = 500


def _won(value) -> str:
    try:
        return f"{int(value):,}원"
    except (TypeError, ValueError):
        return "가격 미정"


def _format_products(products: list[dict]) -> str:
    lines = []
    for p in products:
        price = _won(p.get("finalPrice", p.get("price")))
        if p.get("salePrice") is not None:
            price += f"(정가 {_won(p.get('price'))}, 할인 중)"
        parts = [f"[{p.get('id')}] {p.get('name', '')}", price]
        for key in ("brand", "category"):
            if p.get(key):
                parts.append(str(p[key]))
        if p.get("styleTags"):
            parts.append(", ".join(p["styleTags"]))
        lines.append("- " + " / ".join(parts))
    return "\n".join(lines)


def _format_faqs(faqs: list[dict]) -> str:
    return "\n".join(f"Q: {f.get('question', '')}\nA: {f.get('answer', '')}" for f in faqs)


def build_user_prompt(user_message: str, products: list[dict], faqs: list[dict]) -> str:
    blocks = []
    if products:
        blocks.append("[상품 목록]\n" + _format_products(products))
    if faqs:
        blocks.append("[참고 자료]\n" + _format_faqs(faqs))
    blocks.append(f"질문: {user_message}")
    return "\n\n".join(blocks)


def build_messages(
    history: list[dict],
    user_message: str,
    *,
    products: list[dict] | None = None,
    faqs: list[dict] | None = None,
) -> list[dict]:
    """history는 [{"role": "user"|"assistant", "content": "..."}] 형태(오래된 순)."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in history:
        content = (item.get("content") or "").strip()
        if content and item.get("role") in ("user", "assistant"):
            messages.append({"role": item["role"], "content": content[:MAX_HISTORY_CHARS]})
    messages.append(
        {"role": "user", "content": build_user_prompt(user_message, products or [], faqs or [])}
    )
    return messages
