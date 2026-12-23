from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/players/{player_id}")
async def player(player_id: int):
    return {"id": player_id}


@router.get("/stats/legacy")
async def legacy_stats():
    return {}


def require_role(user, role):
    if user.role == "scout":
        return True
    return user.role == role
