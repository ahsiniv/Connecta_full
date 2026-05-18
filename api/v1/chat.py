from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc
from typing import List
from uuid import UUID
from services.chat_service import chat_service
from db.session import get_db
from models.chat_models import ChatSession, ChatMessage
from schemas.chat_schema import (
    ChatSessionCreate,
    ChatSessionInDB,
    ChatSessionDetail,
    QueryRequest,
    ChatMessageInDB,
    FeedbackRequest
)

# 🔥 USE ORCHESTRATOR (NOT chat_service)
from services.orchestrator_service import orchestrator_service

# 🔹 Logger
from core.logger import get_logger
logger = get_logger(__name__)

router = APIRouter()


# ============================================================
# 🔹 CREATE CHAT
# ============================================================
@router.post("/chat", response_model=ChatSessionDetail)
async def create_chat(payload: ChatSessionCreate, db: AsyncSession = Depends(get_db)):
    try:
        logger.info("Create chat request received")

        # 1. Create session
        new_session = ChatSession(
            title="New Chat",
            query_count=1
        )
        db.add(new_session)
        await db.flush()

        logger.info(f"Session created with ID: {new_session.id}")

        # 2. Save user message
        user_message = ChatMessage(
            session_id=new_session.id,
            role="user",
            content=payload.query
        )
        db.add(user_message)

        # 3. Build context
        context = [{"role": "user", "content": payload.query}]

        # 4. Orchestrator call
        logger.info("Calling orchestrator for AI response")
        ai_content = await orchestrator_service.handle(context)
        if not ai_content:

            ai_content = "No response generated."
        # Generate meaningful title

        meaningful_title = await chat_service.generate_chat_title(
            query=payload.query,
            response=ai_content
        )
        logger.info(f"Generated title: {meaningful_title}")

        # Update session title

        new_session.title = meaningful_title
        await db.commit()

        await db.refresh(new_session)

        # 5. Save AI response
        ai_message = ChatMessage(
            session_id=new_session.id,
            role="assistant",
            content=ai_content
        )
        db.add(ai_message)

        await db.commit()

        await db.refresh(new_session)

        logger.info(f"Chat successfully created: {new_session.id}")

        # Reload with messages
        from sqlalchemy.orm import joinedload
        result = await db.execute(
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .where(ChatSession.id == new_session.id)
        )

        return result.unique().scalar_one()

    except Exception as e:
        logger.error(f"Create chat failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


# ============================================================
# 🔹 LIST HISTORY
# ============================================================
@router.get("/history", response_model=List[ChatSessionInDB])
async def list_history(db: AsyncSession = Depends(get_db)):
    try:
        logger.info("Fetching chat history")

        result = await db.execute(
            select(ChatSession).order_by(desc(ChatSession.created_at))
        )

        sessions = result.scalars().all()

        logger.info(f"Fetched {len(sessions)} chat sessions")

        return sessions

    except Exception as e:
        logger.error(f"Fetch history failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


# ============================================================
# 🔹 GET SINGLE CHAT
# ============================================================
@router.get("/c/{id}", response_model=ChatSessionDetail)
async def get_chat_session(id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        logger.info(f"Fetching chat session: {id}")

        from sqlalchemy.orm import joinedload
        result = await db.execute(
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .where(ChatSession.id == id)
        )

        session = result.unique().scalar_one_or_none()

        if not session:
            logger.warning(f"Chat session not found: {id}")
            raise HTTPException(status_code=404, detail="Chat session not found")

        logger.info(f"Chat session retrieved: {id}")

        return session

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Get chat failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


# ============================================================
# 🔹 ADD MESSAGE (FOLLOW-UP)
# ============================================================
@router.post("/c/{id}", response_model=ChatMessageInDB)
async def add_message_to_chat(
    id: UUID,
    payload: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        logger.info(f"Adding message to chat: {id}")

        # 1. Validate session
        result = await db.execute(select(ChatSession).where(ChatSession.id == id))
        session = result.scalar_one_or_none()

        if not session:
            logger.warning(f"Chat session not found: {id}")
            raise HTTPException(status_code=404, detail="Chat session not found")

        # 1.5 Update query count
        session.query_count = (session.query_count or 0) + 1
        
        # 2. Save user message
        user_message = ChatMessage(
            session_id=id,
            role="user",
            content=payload.query
        )
        db.add(user_message)

        # 🔥 FLUSH so message is included in DB before reading
        await db.flush()

        # 3. Fetch full history
        msg_result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == id)
            .order_by(ChatMessage.created_at.asc())
        )

        messages_in_db = msg_result.scalars().all()

        logger.info(f"Loaded {len(messages_in_db)} messages for context")

        # 4. Build context (NO DUPLICATION)
        context = [
            {"role": m.role, "content": m.content}
            for m in messages_in_db
        ]

        # 5. Orchestrator call
        logger.info("Calling orchestrator for continuation response")
        ai_content = await orchestrator_service.handle(context)

        # 6. Save AI response
        ai_message = ChatMessage(
            session_id=id,
            role="assistant",
            content=ai_content
        )
        db.add(ai_message)

        await db.commit()
        await db.refresh(ai_message)

        logger.info(f"Message added successfully to chat: {id}")

        return ai_message

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Add message failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")

# ============================================================
# 🔹 ADD FEEDBACK (STAR RATING)
# ============================================================
@router.post("/message/{message_id}/feedback", response_model=ChatMessageInDB)
async def add_feedback(
    message_id: UUID,
    payload: FeedbackRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        logger.info(f"Adding feedback for message: {message_id}")

        result = await db.execute(select(ChatMessage).where(ChatMessage.id == message_id))
        message = result.scalar_one_or_none()

        if not message:
            logger.warning(f"Message not found: {message_id}")
            raise HTTPException(status_code=404, detail="Message not found")

        # Update rating
        message.rating = payload.rating
        
        await db.commit()
        await db.refresh(message)

        logger.info(f"Feedback added successfully to message: {message_id}")

        return message

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Add feedback failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")


# ============================================================
# 🔹 DELETE CHAT
# ============================================================
@router.delete("/c/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session(id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        logger.info(f"Deleting chat session: {id}")

        result = await db.execute(select(ChatSession).where(ChatSession.id == id))
        session = result.scalar_one_or_none()

        if not session:
            logger.warning(f"Chat session not found: {id}")
            raise HTTPException(status_code=404, detail="Chat session not found")

        await db.delete(session)
        await db.commit()

        logger.info(f"Chat session deleted: {id}")

        return None

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Delete chat failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")

 



