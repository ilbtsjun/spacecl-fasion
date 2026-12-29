"""Claude API 스트리밍 클라이언트. 담당: AI.

ANTHROPIC_API_KEY가 비어 있거나 연결 실패, 답변 거절, 첫 토큰 지연이 생기면 LLMUnavailable을 던진다.
호출하는 쪽(service)이 이 예외를 받아 대체 응답을 내보낸다.
"""

import asyncio
from collections.abc import AsyncIterator

import anthropic

from app.core.config import get_settings


class LLMUnavailable(Exception):
    """LLM 미설정, 연결 실패, 오류 응답, 답변 거절, 첫 토큰 지연 등으로 답변을 만들 수 없는 경우."""


def is_configured() -> bool:
    return bool(get_settings().ANTHROPIC_API_KEY)


async def _raw_stream(
    messages: list[dict], max_tokens: int, read_timeout: float
) -> AsyncIterator[str]:
    settings = get_settings()
    # 코디 추천은 요청마다 이벤트 루프를 새로 만들어서 클라이언트를 공유할 수 없다.
    async with anthropic.AsyncAnthropic(
        api_key=settings.ANTHROPIC_API_KEY, timeout=read_timeout
    ) as client:
        async with client.messages.stream(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system="\n\n".join(m["content"] for m in messages if m["role"] == "system"),
            messages=[m for m in messages if m["role"] != "system"],
            thinking={"type": "disabled"},
        ) as stream:
            async for text in stream.text_stream:
                yield text
            if (await stream.get_final_message()).stop_reason == "refusal":
                raise LLMUnavailable("Claude가 답변을 거절했습니다.")


async def stream_chat(
    messages: list[dict],
    *,
    max_tokens: int = 512,
    first_token_timeout: float | None = None,
) -> AsyncIterator[str]:
    """답변 토큰을 하나씩 돌려준다. 실패하면 LLMUnavailable.

    first_token_timeout: 첫 토큰 대기 한도(초). 없으면 설정의 LLM_FIRST_TOKEN_TIMEOUT(챗봇용).
    답이 오래 걸려도 되는 호출(코디 추천)은 자기 한도를 넘긴다.
    """
    if not is_configured():
        raise LLMUnavailable("ANTHROPIC_API_KEY가 설정되지 않았습니다.")

    settings = get_settings()
    first_timeout = settings.LLM_FIRST_TOKEN_TIMEOUT if first_token_timeout is None else first_token_timeout
    raw = _raw_stream(messages, max_tokens, max(settings.LLM_TIMEOUT, first_timeout))
    try:
        yield await asyncio.wait_for(anext(raw), timeout=first_timeout)
        async for text in raw:
            yield text
    except StopAsyncIteration:
        raise LLMUnavailable("LLM이 빈 응답을 보냈습니다.") from None
    except asyncio.TimeoutError:
        raise LLMUnavailable("LLM 첫 토큰이 제한 시간 안에 오지 않았습니다.") from None
    except anthropic.APIError as exc:
        raise LLMUnavailable(f"Claude API 오류: {exc!r}") from exc
    finally:
        await raw.aclose()
