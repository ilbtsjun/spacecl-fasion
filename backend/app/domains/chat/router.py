"""챗봇 API (/api/chat). 담당: AI.

구현할 엔드포인트(구현 명세서 AI·챗봇 탭):
- POST /api/chat/sessions
- GET  /api/chat/sessions/{sessionId}/messages
- POST /api/chat/sessions/{sessionId}/messages  (SSE)
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/chat", tags=["chat"])
