"""
项目 ID 生成器
格式: GS-YYYYMMDD-XXXX
"""
from datetime import datetime
from gamesight_ai.storage.database import get_session
from gamesight_ai.storage.models import GameProject


def generate_project_id() -> str:
    date_str = datetime.utcnow().strftime("%Y%m%d")
    prefix = f"GS-{date_str}-"

    with get_session() as session:
        existing = (
            session.query(GameProject.id)
            .filter(GameProject.id.like(f"{prefix}%"))
            .order_by(GameProject.id.desc())
            .first()
        )
    if existing:
        last_seq = int(existing.id[-4:])
        seq = last_seq + 1
    else:
        seq = 1

    return f"{prefix}{seq:04d}"