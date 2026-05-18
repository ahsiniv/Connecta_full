from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from fastapi.responses import JSONResponse
from db.session import get_db
from services.export_service import export_service
from services.blob_service import blob_service
from purge import purge_old_chats
from blob_purge import purge_old_blobs

router = APIRouter()


# 🔹 EXPORT PDF
@router.get("/export/pdf/{session_id}")
async def export_pdf(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    try:
        file_buffer = await export_service.export_pdf(session_id, db)
        file_name = f"chat_{session_id}.pdf"
        blob_url = await blob_service.upload_file(
            file_data=file_buffer.getvalue(),
            file_name=file_name,
            content_type="application/pdf"
        )
        return {
            "session_id": str(session_id),
            "download_url": blob_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 🔹 EXPORT DOCX

@router.get("/export/docx/{session_id}")
async def export_docx(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    try:
        file_buffer = await export_service.export_docx(session_id, db)
        file_name = f"chat_{session_id}.docx"
        blob_url = await blob_service.upload_file(
            file_data=file_buffer.getvalue(),
            file_name=file_name,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        return {
            "session_id": str(session_id),
            "download_url": blob_url
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
 
# 🔹 COPY CHAT (MARKDOWN)
@router.get("/copy/{session_id}")
async def copy_chat(session_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        content = await export_service.get_chat_markdown(session_id, db)

        return JSONResponse(
            content={
                "session_id": str(session_id),
                "copied_text": content
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

@router.delete("/purge/chats")
async def purge_chats():

    await purge_old_chats()

    return {
        "message": "Old chats deleted successfully"
    }



@router.delete("/purge/blobs")

async def purge_blobs():

    await purge_old_blobs()

    return {

        "message": "Old blobs deleted successfully"

    }