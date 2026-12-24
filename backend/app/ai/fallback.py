"""LLM 없이 내보내는 고정 응답. 근거가 없을 때 LLM이 지어내지 못하게 막는다. 담당: AI."""

from app.ai.intent import Intent

GREETING = (
    "안녕하세요! CoDI 코디 상담 챗봇이에요. "
    "예산, 스타일, 입을 상황을 알려주시면 어울리는 상품을 찾아드릴게요."
)
NO_RECOMMEND = (
    "조건에 맞는 상품을 찾지 못했어요. "
    "예산, 스타일, 카테고리를 바꿔서 다시 말씀해 주시겠어요?"
)
NO_PRODUCT = "말씀하신 상품 정보를 찾지 못했어요. 상품명이나 카테고리를 조금 더 알려주세요."
NO_POLICY = "해당 내용은 확인되지 않아요. 정확한 안내는 고객센터로 문의해 주세요."
OFF_TOPIC = (
    "저는 상품과 코디 추천, 주문·배송 안내를 도와드리고 있어요. "
    "찾으시는 상품이나 예산, 입을 상황을 알려주세요."
)
LLM_DOWN = "지금은 답변을 만들 수 없어요. 잠시 후 다시 시도해 주세요."
LLM_DOWN_WITH_PRODUCTS = "지금은 상담 답변을 만들 수 없어서, 조건에 맞는 상품만 보여드려요."


def fixed_reply(intent: Intent, *, has_products: bool, has_faqs: bool) -> str | None:
    """LLM을 부르지 않고 답해야 하는 경우의 문장. LLM이 필요하면 None."""
    if intent is Intent.GREETING:
        return GREETING
    if intent is Intent.RECOMMEND and not has_products:
        return NO_RECOMMEND
    if intent is Intent.PRODUCT and not has_products:
        return NO_PRODUCT
    if intent is Intent.POLICY and not has_faqs:
        return NO_POLICY
    if intent is Intent.OTHER:
        return OFF_TOPIC
    return None


def llm_unavailable_reply(*, has_products: bool, faqs: list[dict]) -> str:
    """LLM이 꺼져 있거나 응답이 늦을 때의 대체 문장. 맞는 FAQ가 있으면 그 답을 그대로 쓴다."""
    if faqs:
        return faqs[0]["answer"]
    return LLM_DOWN_WITH_PRODUCTS if has_products else LLM_DOWN
