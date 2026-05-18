from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from db.session import AsyncSessionLocal
from models.chat_models import ChatSession
from core.logger import get_logger

logger = get_logger(__name__)

async def purge_old_chats():
    async with AsyncSessionLocal() as db:
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)

            await db.execute(
                delete(ChatSession).where(
                    ChatSession.created_at < cutoff_date
                )
            )
 
            await db.commit()

            logger.info("Deleted chats older than 30 days")

        except Exception as e:
            logger.error(f"Purge failed: {e}", exc_info=True)