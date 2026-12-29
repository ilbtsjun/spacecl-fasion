"""FastAPI 실행 진입점.

실행: uvicorn app.main:app --reload  (backend 폴더에서)
운영: uvicorn app.main:app --proxy-headers --forwarded-allow-ips="*"
"""

import mimetypes

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.domains.admin.router import router as admin_router
from app.domains.auth.router import router as auth_router
from app.domains.cart.router import router as cart_router
from app.domains.chat.admin_router import router as admin_chat_router
from app.domains.chat.router import router as chat_router
from app.domains.faq.admin_router import router as admin_faq_router
from app.domains.faq.router import router as faq_router
from app.domains.order.admin_router import router as admin_order_router
from app.domains.order.router import router as order_router
from app.domains.outfit.router import router as outfit_router
from app.domains.product.admin_router import option_router as admin_option_router
from app.domains.product.admin_router import router as admin_product_router
from app.domains.product.router import router as product_router
from app.domains.recommendation.router import router as recommendation_router
from app.domains.user.admin_router import router as admin_user_router
from app.domains.user.router import router as user_router


def create_app() -> FastAPI:
    settings = get_settings()

    mimetypes.add_type("image/webp", ".webp")

    # 문서 주소도 /api 아래에 두어 Nginx 설정을 단순하게 한다.
    app = FastAPI(
        title="CoDI API",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json" if settings.API_DOCS else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,  # 리프레시 쿠키
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # 도메인 라우터 등록 자리. 각 router가 자기 prefix(/api/...)를 가진다.
    # 순서: auth, users, products, outfits, shared, closet, cart, orders, wishlist,
    #       notifications, reviews, faqs, chat, recommendations, 그다음 admin 라우터들.
    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(product_router)
    app.include_router(outfit_router)
    app.include_router(cart_router)
    app.include_router(order_router)
    app.include_router(faq_router)
    app.include_router(chat_router)
    app.include_router(recommendation_router)
    app.include_router(admin_router)
    app.include_router(admin_order_router)
    app.include_router(admin_user_router)
    app.include_router(admin_faq_router)
    app.include_router(admin_product_router)
    app.include_router(admin_option_router)
    app.include_router(admin_chat_router)

    # 시드·업로드 이미지. 폴더가 아직 없어도 서버가 뜨게 check_dir=False.
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR, check_dir=False), name="uploads")

    @app.get("/api/health", tags=["health"])
    def health(db: Session = Depends(get_db)) -> dict:
        """하나가 down이어도 200으로 상태만 보여준다(배포 직후 확인용)."""
        try:
            db.execute(text("SELECT 1"))
            db_status = "ok"
        except Exception:
            db_status = "down"
        return {"db": db_status}

    return app


app = create_app()
