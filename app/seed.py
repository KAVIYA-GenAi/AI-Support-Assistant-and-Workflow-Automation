from sqlalchemy import select
from app.core.database import Base, SessionLocal, engine
from app.models.conversation import ConversationMessage  # noqa: F401
from app.models.knowledge import KnowledgeArticle

SAMPLE_ARTICLES = [
    (
        "employee",
        "IT Support",
        "Password reset",
        "Employees can request a password reset through the internal IT service desk. "
        "Identity verification is required before access is restored.",
    ),
    (
        "employee",
        "HR",
        "Leave policy",
        "Employees should submit planned leave requests through the HR portal and obtain "
        "manager approval before the leave begins. Contact HR for policy-specific questions.",
    ),
    (
        "customer",
        "Customer Support",
        "Refund process",
        "Refund requests must include the order reference (e.g., ORD-12345) and reason for "
        "the request. The support team reviews eligibility according to the purchase policy.",
    ),
    (
        "employee",
        "IT Support",
        "VPN access",
        "Employees who need remote network access should raise an IT service request. "
        "The IT team validates the employee account and provides setup instructions.",
    ),
    (
        "all",
        "General Support",
        "Support SLA and escalation",
        "Standard support requests are acknowledged within 4 business hours. Urgent production "
        "incidents are escalated immediately to the on-call engineering team.",
    ),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalars(select(KnowledgeArticle.id).limit(1)).first()
        if existing is None:
            db.add_all([
                KnowledgeArticle(
                    audience=audience,
                    category=category,
                    title=title,
                    content=content,
                )
                for audience, category, title, content in SAMPLE_ARTICLES
            ])
            db.commit()


if __name__ == "__main__":
    seed()