from typing import Literal
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Alphanumeric session identifier.",
    )
    user_type: Literal["customer", "employee"] = Field(
        default="customer",
        description="Role of the user querying the assistant.",
    )
    message: str = Field(
        min_length=2,
        max_length=4000,
        description="User support query.",
    )


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[str] = Field(default_factory=list)
    workflow_action: str | None = None
    external_reference: dict | None = None
    mode: Literal["llm", "fallback"]


class KnowledgeArticleCreate(BaseModel):
    audience: Literal["customer", "employee", "all"] = "all"
    category: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=10, max_length=10000)


class KnowledgeArticleResponse(BaseModel):
    id: int
    audience: str
    category: str
    title: str
    content: str

    model_config = {"from_attributes": True}