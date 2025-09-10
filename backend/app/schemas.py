from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Any
from datetime import datetime
import uuid

# Base Schemas (for creation)
class AgentBase(BaseModel):
    id: str = Field(..., description="A unique identifier for the agent, e.g., 'ocr' or 'custom-123'")
    name: str
    description: Optional[str] = None
    avatar: Optional[str] = None
    model_name: Optional[str] = "gpt-4-turbo"
    specialty: Optional[str] = None
    task: Optional[str] = None
    api: Optional[dict] = None
    mcp_servers: List[Any] = []
    api_key: Optional[str] = None
    is_custom: bool = False
    connected_db: Optional[str] = None
    connected_vdb: Optional[str] = None
    connected_crm: Optional[str] = None
    multimodal_capabilities: bool = False
    table_name: Optional[str] = None

class AgentCreate(AgentBase):
    pass

class SessionBase(BaseModel):
    name: str

class MessageBase(BaseModel):
    content: str

class MessageCreate(MessageBase):
    sender_type: str
    agent_ids: Optional[List[str]] = None
    attached_files: Optional[List[str]] = None


class FileBase(BaseModel):
    name: str
    size_bytes: int
    mime_type: str

class ConnectionBase(BaseModel):
    name: str
    type: str
    provider: str
    credentials: dict

# Response Schemas (for reading data)
class Agent(AgentBase):
    id: str

    class Config:
        orm_mode = True

class Message(BaseModel):
    id: int
    content: str
    sender_type: str
    agent_id: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True

class Session(SessionBase):
    id: str
    user_id: str
    last_active: datetime
    created_at: datetime

    class Config:
        from_attributes = True
        
class SessionDetail(Session):
    messages: List[Message] = []

class File(FileBase):
    id: str
    user_id: str
    uploaded_at: datetime

    class Config:
        from_attributes = True

class Connection(ConnectionBase):
    id: str
    user_id: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class User(BaseModel):
    id: str
    name: str
    email: EmailStr
    plan: str
    avatar_url: Optional[str] = None
    
    class Config:
        from_attributes = True

class StatusResponse(BaseModel):
    status: str
    message: str

class SQLQueryRequest(BaseModel):
    query: str
    session_id: str

class SQLQueryResponse(BaseModel):
    sql_query: str
    result: str
    natural_language_response: str

class MartechQueryRequest(BaseModel):
    query: str
    session_id: str

class MartechQueryResponseItem(BaseModel):
    type: str # 'text' or 'image'
    content: str
    format: Optional[str] = None # e.g., 'base64' for images

class MartechQueryResponse(BaseModel):
    result: List[MartechQueryResponseItem]

class CSVUploadResponse(BaseModel):
    message: str
    table_name: str
    rows_inserted: int