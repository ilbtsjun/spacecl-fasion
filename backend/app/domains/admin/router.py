from fastapi import APIRouter, Depends

from app.core.deps import DbSession, get_admin_user
from app.domains.admin import service
from app.domains.admin.schemas import DashboardOut

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(db: DbSession):
    return service.get_dashboard(db)
