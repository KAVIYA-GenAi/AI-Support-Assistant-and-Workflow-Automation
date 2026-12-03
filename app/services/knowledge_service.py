import re
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.models.knowledge import KnowledgeArticle

STOP_WORDS = {
    "how", "do", "i", "the", "a", "an", "is", "are", "to", "can", "could",
    "what", "where", "when", "please", "me", "my", "you", "your", "for",
    "of", "in", "on", "and", "or", "with", "about", "need", "help",
}


class KnowledgeService:
    def __init__(self, db: Session):
        self.db = db

    def tokenize(self, text: str) -> set[str]:
        words = re.findall(r"[a-z0-9]+", text.lower())
        return {word for word in words if word not in STOP_WORDS and len(word) > 2}

    def search(
        self,
        query: str,
        user_type: str = "customer",
        limit: int = 3,
    ) -> list[KnowledgeArticle]:
        query_words = self.tokenize(query)
        if not query_words:
            return []

        conditions = []
        for word in query_words:
            pattern = f"%{word}%"
            conditions.extend([
                KnowledgeArticle.title.ilike(pattern),
                KnowledgeArticle.category.ilike(pattern),
                KnowledgeArticle.content.ilike(pattern),
            ])

        statement = (
            select(KnowledgeArticle)
            .where(KnowledgeArticle.audience.in_(["all", user_type]))
            .where(or_(*conditions))
        )
        articles = self.db.scalars(statement).all()

        scored_articles: list[tuple[int, KnowledgeArticle]] = []
        for article in articles:
            title_words = self.tokenize(article.title)
            category_words = self.tokenize(article.category or "")
            content_words = self.tokenize(article.content or "")

            score = (
                len(query_words & title_words) * 3
                + len(query_words & category_words) * 2
                + len(query_words & content_words)
            )
            if score > 0:
                scored_articles.append((score, article))

        scored_articles.sort(key=lambda item: item[0], reverse=True)
        return [article for _, article in scored_articles[:limit]]