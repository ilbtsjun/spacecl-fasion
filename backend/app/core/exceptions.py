"""공통 오류. 모든 오류 응답은 {"code": ..., "message": ...} 형식이다."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

_LOC_SKIP = {"body", "query", "path", "header", "cookie"}

HTTP_STATUS_CODES = {
    400: "BAD_REQUEST",
    401: "INVALID_TOKEN",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    429: "TOO_MANY_REQUESTS",
}


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def not_found(resource: str = "리소스") -> AppError:
    """사용: raise not_found("주문")"""
    return AppError(404, "NOT_FOUND", f"{resource}을(를) 찾을 수 없습니다.")


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code": code, "message": message})


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        return _error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        if errors:
            first = errors[0]
            # 직접 던진 ValueError만 ctx.error가 있다. 그 밖의 기본 오류는 필드명을 붙인다.
            ctx_error = first.get("ctx", {}).get("error")
            if ctx_error is not None:
                message = str(ctx_error)
            elif first.get("type") == "value_error" and first.get("loc", ())[-1:] == ("email",):
                message = "올바른 이메일 형식이 아닙니다."
            else:
                field = ".".join(
                    str(p)
                    for p in first.get("loc", [])
                    if p not in _LOC_SKIP and not isinstance(p, int)
                )
                msg = first.get("msg", "")
                message = f"{field}: {msg}" if field else msg
        else:
            message = "요청 값이 올바르지 않습니다."
        return _error(422, "VALIDATION_ERROR", message)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException):
        code = HTTP_STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
        return _error(exc.status_code, code, str(exc.detail))

    @app.exception_handler(DataError)
    async def handle_data_error(request: Request, exc: DataError):
        logger.warning("DB data error: %s %s", request.method, request.url.path, exc_info=exc)
        return _error(400, "BAD_REQUEST", "요청 값이 올바르지 않습니다.")

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        # 내부 내용은 로그에만 남기고 응답에는 노출하지 않는다.
        logger.exception("Unhandled error: %s %s", request.method, request.url.path)
        return _error(500, "INTERNAL_ERROR", "잠시 후 다시 시도해 주세요.")
