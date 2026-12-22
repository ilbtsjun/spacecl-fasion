"""OpenAI 호환 chat/completions 스트리밍 클라이언트 (Ollama, llama.cpp 등). 담당: AI.

LLM_BASE_URL, LLM_MODEL이 비어 있거나 연결 실패, 첫 토큰 지연이 생기면 LLMUnavailable을 던진다.
호출하는 쪽(service)이 이 예외를 받아 대체 응답을 내보낸다.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_THINK_OPEN = "<think>"
_THINK_CLOSE = "</think>"


class LLMUnavailable(Exception):
    """LLM 미설정, 연결 실패, 오류 응답, 첫 토큰 지연 등으로 답변을 만들 수 없는 경우."""


def is_configured() -> bool:
    settings = get_settings()
    return bool(settings.LLM_BASE_URL and settings.LLM_MODEL)


class _ThinkFilter:
    """Qwen3 같은 추론 모델이 content에 섞어 보내는 <think>...</think> 구간을 제거한다."""

    def __init__(self) -> None:
        self.inside = False
        self.buf = ""

    @staticmethod
    def _partial_len(text: str, tag: str) -> int:
        """text 끝이 tag의 앞부분과 겹치는 길이(태그가 청크 사이에 잘려 온 경우 대비)."""
        for n in range(min(len(tag) - 1, len(text)), 0, -1):
            if text.endswith(tag[:n]):
                return n
        return 0

    def feed(self, text: str) -> str:
        self.buf += text
        out = ""
        while True:
            if self.inside:
                idx = self.buf.find(_THINK_CLOSE)
                if idx == -1:
                    self.buf = self.buf[-(len(_THINK_CLOSE) - 1):]
                    break
                self.buf = self.buf[idx + len(_THINK_CLOSE):]
                self.inside = False
            else:
                idx = self.buf.find(_THINK_OPEN)
                if idx == -1:
                    keep = self._partial_len(self.buf, _THINK_OPEN)
                    cut = len(self.buf) - keep
                    out += self.buf[:cut]
                    self.buf = self.buf[cut:]
                    break
                out += self.buf[:idx]
                self.buf = self.buf[idx + len(_THINK_OPEN):]
                self.inside = True
        return out

    def flush(self) -> str:
        out = "" if self.inside else self.buf
        self.buf = ""
        return out


async def _raw_stream(
    messages: list[dict], temperature: float, max_tokens: int, read_timeout: float
) -> AsyncIterator[str]:
    settings = get_settings()
    url = settings.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.LLM_MODEL,
        "messages": messages,
        "stream": True,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "reasoning_effort": "none",
    }
    # read_timeout은 청크 사이 대기 한도다(첫 토큰 대기 포함). 전체 길이는 max_tokens로 제한한다.
    timeout = httpx.Timeout(read_timeout, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload) as response:
            if response.status_code != 200:
                await response.aread()
                raise LLMUnavailable(f"LLM 서버가 {response.status_code}를 돌려줬습니다.")
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                text = (choices[0].get("delta") or {}).get("content")
                if text:
                    yield text


async def stream_chat(
    messages: list[dict],
    *,
    temperature: float = 0.2,
    max_tokens: int = 512,
    first_token_timeout: float | None = None,
) -> AsyncIterator[str]:
    """답변 토큰을 하나씩 돌려준다. 실패하면 LLMUnavailable.

    first_token_timeout: 첫 토큰 대기 한도(초). 없으면 설정의 LLM_FIRST_TOKEN_TIMEOUT(챗봇용).
    답이 오래 걸려도 되는 호출(코디 추천)은 자기 한도를 넘긴다.
    """
    if not is_configured():
        raise LLMUnavailable("LLM_BASE_URL 또는 LLM_MODEL이 설정되지 않았습니다.")

    settings = get_settings()
    first_timeout = settings.LLM_FIRST_TOKEN_TIMEOUT if first_token_timeout is None else first_token_timeout
    raw = _raw_stream(messages, temperature, max_tokens, max(settings.LLM_TIMEOUT, first_timeout))
    think = _ThinkFilter()
    try:
        try:
            first = await asyncio.wait_for(raw.__anext__(), timeout=first_timeout)
        except StopAsyncIteration:
            raise LLMUnavailable("LLM이 빈 응답을 보냈습니다.") from None
        except asyncio.TimeoutError:
            raise LLMUnavailable("LLM 첫 토큰이 제한 시간 안에 오지 않았습니다.") from None
        except httpx.HTTPError as exc:
            raise LLMUnavailable(f"LLM 연결 실패: {exc!r}") from exc

        text = think.feed(first)
        if text:
            yield text
        try:
            async for chunk in raw:
                text = think.feed(chunk)
                if text:
                    yield text
        except httpx.HTTPError as exc:
            raise LLMUnavailable(f"LLM 응답이 중간에 끊겼습니다: {exc!r}") from exc
        tail = think.flush()
        if tail:
            yield tail
    finally:
        await raw.aclose()
