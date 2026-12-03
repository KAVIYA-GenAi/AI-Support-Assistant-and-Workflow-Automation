from unittest.mock import AsyncMock, patch
from app.core.config import settings


def test_chat_fallback_customer_refund(client):
    settings.openai_api_key = None
    response = client.post(
        "/api/v1/chat",
        json={
            "session_id": "sess-001",
            "user_type": "customer",
            "message": "How do I request a refund?",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == "sess-001"
    assert body["mode"] == "fallback"
    assert "Refund process" in body["sources"]
    assert body["workflow_action"] == "refund_inquiry"


def test_role_based_knowledge_isolation(client):
    settings.openai_api_key = None
    # Customer should NOT receive employee-only IT password reset instructions
    response = client.post(
        "/api/v1/chat",
        json={
            "session_id": "sess-002",
            "user_type": "customer",
            "message": "How do I reset my employee password?",
        },
    )
    assert response.status_code == 200
    assert "Password reset" not in response.json()["sources"]


def test_chat_with_mocked_llm_and_external_workflow(client):
    settings.openai_api_key = "test-key"
    with (
        patch(
            "app.services.llm_service.LLMService.generate",
            new=AsyncMock(return_value=("Order ORD-9910 is currently in transit.", "llm")),
        ),
        patch(
            "app.services.integration_service.IntegrationService.get_external_status",
            new=AsyncMock(return_value={"order_id": "ORD-9910", "status": "in_transit"}),
        ),
    ):
        response = client.post(
            "/api/v1/chat",
            json={
                "session_id": "sess-003",
                "user_type": "customer",
                "message": "What is the status of order ORD-9910?",
            },
        )
    settings.openai_api_key = None
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "llm"
    assert body["workflow_action"] == "status_lookup"
    assert body["external_reference"] == {"order_id": "ORD-9910", "status": "in_transit"}


def test_api_key_enforcement(client):
    settings.api_key = "secret-corporate-key"
    unauthorized = client.post(
        "/api/v1/chat",
        json={"session_id": "sess-004", "user_type": "customer", "message": "Hello there"},
    )
    assert unauthorized.status_code == 401

    authorized = client.post(
        "/api/v1/chat",
        headers={"X-API-Key": "secret-corporate-key"},
        json={"session_id": "sess-004", "user_type": "customer", "message": "Hello there"},
    )
    settings.api_key = None
    assert authorized.status_code == 200


def test_knowledge_crud_endpoints(client):
    create_resp = client.post(
        "/api/v1/knowledge",
        json={
            "audience": "all",
            "category": "Billing",
            "title": "Invoice download",
            "content": "Invoices can be downloaded directly from the billing settings page.",
        },
    )
    assert create_resp.status_code == 201
    list_resp = client.get("/api/v1/knowledge")
    assert list_resp.status_code == 200
    assert any(item["title"] == "Invoice download" for item in list_resp.json())