

from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class ChatMessageBase(BaseModel):
    role: str
    content: str

class ChatMessageCreate(ChatMessageBase):
    pass ###  

class ChatMessageInDB(ChatMessageBase):
    id: UUID
    session_id: UUID
    rating: Optional[int] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class FeedbackRequest(BaseModel):
    rating: int # 1 to 5

class ChatSessionBase(BaseModel):
    pass

class ChatSessionCreate(ChatSessionBase):
    query: str

class ChatSessionUpdate(BaseModel):
    title: Optional[str] = None

class ChatSessionInDB(ChatSessionBase):
    id: UUID
    title: Optional[str] = None ###
    query_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class ChatSessionDetail(ChatSessionInDB):
    messages: List[ChatMessageInDB] = []

class QueryRequest(BaseModel):
    query: str
 