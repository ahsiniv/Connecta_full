import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from main import app


# ============================================================
# SHARED CLIENT
# ============================================================

transport = ASGITransport(app=app)


# ============================================================
# TEST CREATE CHAT
# ============================================================

@pytest.mark.asyncio
async def test_create_chat_success():

    with patch(
        "services.orchestrator_service.orchestrator_service.handle",
        new_callable=AsyncMock
    ) as mock_handle:

        mock_handle.return_value = "AI response"

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as ac:

            response = await ac.post(
                "/api/v1/chat",
                json={
                    "query": "Hello AI"
                }
            )

    assert response.status_code == 200

    data = response.json()

    assert "id" in data
    assert "messages" in data


# ============================================================
# TEST LIST HISTORY
# ============================================================

@pytest.mark.asyncio
async def test_list_history():

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.get("/api/v1/history")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ============================================================
# TEST GET SINGLE CHAT
# ============================================================

@pytest.mark.asyncio
async def test_get_chat_session():

    fake_id = str(uuid4())

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.get(f"/api/v1/c/{fake_id}")

    assert response.status_code in [200, 404]


# ============================================================
# TEST ADD MESSAGE
# ============================================================

@pytest.mark.asyncio
async def test_add_message_to_chat():

    fake_session_id = str(uuid4())

    with patch(
        "services.orchestrator_service.orchestrator_service.handle",
        new_callable=AsyncMock
    ) as mock_handle:

        mock_handle.return_value = "Continuation response"

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as ac:

            response = await ac.post(
                f"/api/v1/c/{fake_session_id}",
                json={
                    "query": "Tell me more"
                }
            )

    assert response.status_code in [200, 404]


# ============================================================
# TEST ADD FEEDBACK
# ============================================================

@pytest.mark.asyncio
async def test_add_feedback():

    fake_message_id = str(uuid4())

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.post(
            f"/api/v1/message/{fake_message_id}/feedback",
            json={
                "rating": 5
            }
        )

    assert response.status_code in [200, 404]


# ============================================================
# TEST DELETE CHAT
# ============================================================

@pytest.mark.asyncio
async def test_delete_chat_session():

    fake_session_id = str(uuid4())

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.delete(
            f"/api/v1/c/{fake_session_id}"
        )

    assert response.status_code in [204, 404]


# ============================================================
# TEST CREATE CHAT VALIDATION ERROR
# ============================================================

@pytest.mark.asyncio
async def test_create_chat_validation_error():

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.post(
            "/api/v1/chat",
            json={}
        )

    assert response.status_code == 422


# ============================================================
# TEST ADD MESSAGE VALIDATION ERROR
# ============================================================

@pytest.mark.asyncio
async def test_add_message_validation_error():

    fake_session_id = str(uuid4())

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.post(
            f"/api/v1/c/{fake_session_id}",
            json={}
        )

    assert response.status_code == 422


# ============================================================
# TEST FEEDBACK VALIDATION ERROR
# ============================================================

@pytest.mark.asyncio
async def test_feedback_validation_error():

    fake_message_id = str(uuid4())

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as ac:

        response = await ac.post(
            f"/api/v1/message/{fake_message_id}/feedback",
            json={}
        )

    assert response.status_code == 422
 