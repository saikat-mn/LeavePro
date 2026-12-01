from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.prisma import Prisma, get_db
from app.models.enums import UserRole
from app.utils.file_upload import resolve_attachment_path


router = APIRouter(prefix="/files", tags=["Files"])


@router.get("/leave-requests/{request_id}/attachment")
async def download_leave_attachment(
    request_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    req = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={"employee": True},
    )
    if not req or not req.attachmentPath:
        raise NotFoundError("Attachment not found")

    if current_user.role not in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        is_owner = req.employee and req.employee.userId == current_user.id
        actor_emp = await db.employee.find_unique(where={"userId": current_user.id})
        is_mgr = (
            current_user.role == UserRole.MANAGER
            and actor_emp is not None
            and req.employee is not None
            and req.employee.managerId == actor_emp.id
        )
        if not is_owner and not is_mgr:
            raise ForbiddenError("You do not have permission to download this attachment")

    file_path = resolve_attachment_path(req.attachmentPath)
    return FileResponse(
        path=str(file_path),
        media_type=req.attachmentMimeType or "application/octet-stream",
        filename=req.attachmentOriginalName or file_path.name,
    )
