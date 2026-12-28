"""챗봇 API (/api/chat). 담당: AI.

- POST /api/chat/sessions
- GET  /api/chat/sessions  (회원 본인의 최근 7일 대화)
- GET  /api/chat/sessions/{sessionId}/messages
- POST /api/chat/sessions/{sessionId}/messages  (SSE)

sessionId는 chat_sessions.session_key(UUID 문자열)다.
로그인한 사용자가 만든 세션은 그 사용자만 읽고 쓸 수 있고, 비회원 세션은 sessionId를 아는 사람이 쓴다.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.deps import CurrentUser, DbSession, OptionalUser
from app.core.rate_limit import rate_limit
from app.domains.chat import service
from app.domains.chat.schemas import (
    MessageCreateRequest,
    MessageResponse,
    SessionListItem,
    SessionResponse,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=201,
    dependencies=[Depends(rate_limit(20))],
)
def create_session(db: DbSession, user: OptionalUser):
    return service.create_session(db, user)


@router.get("/sessions", response_model=list[SessionListItem])
def list_sessions(db: DbSession, user: CurrentUser):
    return service.list_sessions(db, user)


@router.get("/sessions/{session_id}/messages", response_model=list[MessageResponse])
def list_messages(session_id: str, db: DbSession, user: OptionalUser):
    return service.list_messages(db, session_id, user)


# async가 아닌 일반 함수로 둔다: DB 작업이 스레드풀에서 돌아 이벤트 루프를 막지 않는다.
@router.post("/sessions/{session_id}/messages", dependencies=[Depends(rate_limit(20))])
def send_message(
    session_id: str, body: MessageCreateRequest, db: DbSession, user: OptionalUser
):
    turn = service.prepare_turn(db, session_id, body.content, user)
    return StreamingResponse(
        service.stream_turn(turn),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Nginx가 스트림을 모아서 보내지 않게 한다.
        },
    )
