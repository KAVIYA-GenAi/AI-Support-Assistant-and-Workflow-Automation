import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_api_key
from app.models.knowledge import KnowledgeArticle
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    KnowledgeArticleCreate,
    KnowledgeArticleResponse,
)
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Support"], dependencies=[Depends(verify_api_key)])


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    try:
        service = ChatService(db)
        return await service.process_message(payload)
    except Exception as exc:
        logger.exception("Unhandled error while processing chat message.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process the request.",
        ) from exc


@router.get("/knowledge", response_model=list[KnowledgeArticleResponse])
def list_knowledge_articles(db: Session = Depends(get_db)) -> list[KnowledgeArticle]:
    return list(db.scalars(select(KnowledgeArticle).order_by(KnowledgeArticle.id)).all())


@router.post(
    "/knowledge",
    response_model=KnowledgeArticleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_article(
    payload: KnowledgeArticleCreate,
    db: Session = Depends(get_db),
) -> KnowledgeArticle:
    article = KnowledgeArticle(
        audience=payload.audience,
        category=payload.category,
        title=payload.title,
        content=payload.content,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return article