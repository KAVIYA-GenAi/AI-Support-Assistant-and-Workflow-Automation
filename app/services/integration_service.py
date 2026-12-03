import logging
import re
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

REFERENCE_PATTERN = re.compile(r"\b(?:ORD|TKT|INC|REQ)-[A-Z0-9]{3,12}\b", re.IGNORECASE)


class IntegrationService:
    def extract_reference_id(self, text: str) -> str | None:
        """Extract structured ticket or order reference IDs (e.g., ORD-12345, TKT-901)."""
        match = REFERENCE_PATTERN.search(text)
        return match.group(0).upper() if match else None

    async def get_external_status(self, reference_id: str) -> dict | None:
        """
        Fetch live ticket or order status from an external REST workflow system
        when EXTERNAL_SERVICE_URL is configured.
        """
        if not settings.external_service_url:
            return None

        headers = {"Accept": "application/json"}
        if settings.external_service_token:
            headers["Authorization"] = f"Bearer {settings.external_service_token}"

        url = f"{settings.external_service_url.rstrip('/')}/{reference_id}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "External integration returned HTTP %s for reference %s",
                exc.response.status_code,
                reference_id,
            )
        except (httpx.RequestError, ValueError) as exc:
            logger.warning("External integration lookup failed for %s: %s", reference_id, exc)
        return None