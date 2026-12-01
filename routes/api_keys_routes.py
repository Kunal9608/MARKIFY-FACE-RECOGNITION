import re
from fastapi import APIRouter, Body, Path, Depends
from models.api_key_model import ApiKeyModel
from routes.staff_routes import verify_admin
from utils.response import success_response, error_response

router = APIRouter(prefix="/api/clients", tags=["Admin API Clients"])

VALID_SCOPES = {"mark", "attendance:read", "staff:read", "staff:write", "reports:read"}


@router.get("")
async def list_clients(admin=Depends(verify_admin)):
    clients = await ApiKeyModel.list_clients()
    return success_response(data=clients)


@router.post("")
async def create_client(data: dict = Body(...), admin=Depends(verify_admin)):
    client_name = str(data.get("client_name", "")).strip()
    if len(client_name) < 2 or len(client_name) > 80:
        return error_response("Client name must be 2–80 characters.", 422)

    office_time = str(data.get("office_time", "09:00")).strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", office_time):
        return error_response("Invalid office_time format (HH:MM).", 422)

    raw_scopes = data.get("scopes")
    if isinstance(raw_scopes, list) and raw_scopes:
        scopes = [s for s in raw_scopes if s in VALID_SCOPES]
        if not scopes:
            return error_response("Select at least one valid permission scope.", 422)
    else:
        scopes = sorted(VALID_SCOPES)

    created = await ApiKeyModel.create_client(client_name=client_name, scopes=scopes, office_time=office_time)
    return success_response(data=created, message="API client created. Copy your API key now — it won't be shown again.")


@router.patch("/{key_id}")
async def update_client(key_id: int = Path(..., ge=1), data: dict = Body(...), admin=Depends(verify_admin)):
    is_active = data.get("is_active") if "is_active" in data else None
    server_status = data.get("server_status") if "server_status" in data else None
    office_time = data.get("office_time") if "office_time" in data else None

    ok = await ApiKeyModel.update_client(
        key_id, is_active=is_active, server_status=server_status, office_time=office_time
    )
    if not ok:
        return error_response("Nothing valid to update.", 400)
    return success_response(message="Client settings updated.")


@router.post("/{key_id}/rotate")
async def rotate_client_key(key_id: int = Path(..., ge=1), admin=Depends(verify_admin)):
    rotated = await ApiKeyModel.rotate_key(key_id)
    if not rotated:
        return error_response("Client not found.", 404)
    return success_response(data=rotated, message="API key rotated. Previous key is now invalid.")


@router.delete("/{key_id}")
async def delete_client(key_id: int = Path(..., ge=1), admin=Depends(verify_admin)):
    ok = await ApiKeyModel.delete_client(key_id)
    if not ok:
        return error_response("Client not found.", 404)
    return success_response(message="Client and all associated tenant data deleted.")
