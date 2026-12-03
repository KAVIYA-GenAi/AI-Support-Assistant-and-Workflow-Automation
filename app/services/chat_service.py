import json
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.conversation import ConversationMessage
from app.prompts.support_prompt import build_messages
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.integration_service import IntegrationService
from app.services.knowledge_service import KnowledgeService
from app.services.llm_service import LLMService


class ChatService:
    def __init__(self, db: Session):
        self.db = db
        self.knowledge = KnowledgeService(db)
        self.integration = IntegrationService()
        self.llm = LLMService()

    def _detect_workflow_action(self, message: str, reference_id: str | None) -> str | None:
        lowered = message.lower()
        if any(word in lowered for word in ("refund", "return")):
            return "refund_inquiry"
        if any(word in lowered for word in ("password", "vpn", "login", "access")):
            return "it_access_request"
        if reference_id:
            return "status_lookup"
        return None

    async def process_message(self, payload: ChatRequest) -> ChatResponse:
        articles = self.knowledge.search(payload.message, user_type=payload.user_type)
        context = "\n\n".join(
            f"Category: {article.category}\nTitle: {article.title}\nDetails: {article.content}"
            for article in articles
        )

        reference_id = self.integration.extract_reference_id(payload.message)
        external_data = None
        workflow_str = None
        if reference_id:
            external_data = await self.integration.get_external_status(reference_id)
            if external_data:
                workflow_str = f"Reference {reference_id}: {json.dumps(external_data)}"

        workflow_action = self._detect_workflow_action(payload.message, reference_id)

        previous = self.db.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.session_id == payload.session_id)
            .order_by(ConversationMessage.id.desc())
            .limit(6)
        ).all()
        history = [
            {"role": item.role, "content": item.content}
            for item in reversed(previous)
            if item.role in {"user", "assistant"}
        ]

        messages = build_messages(
            user_type=payload.user_type,
            context=context,
            history=history,
            message=payload.message,
            workflow_data=workflow_str,
        )
        answer, mode = await self.llm.generate(messages)

        self.db.add_all([
            ConversationMessage(session_id=payload.session_id, role="user", content=payload.message),
            ConversationMessage(session_id=payload.session_id, role="assistant", content=answer),
        ])
        self.db.commit()

        return ChatResponse(
            session_id=payload.session_id,
            answer=answer,
            sources=[article.title for article in articles],
            workflow_action=workflow_action,
            external_reference=external_data,
            mode=mode,
        )