import asyncio
import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    async def generate(self, messages: list[dict[str, str]]) -> tuple[str, str]:
        if not settings.openai_api_key:
            return self.fallback_response(messages)

        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        base_url = (settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": 0.2,
        }

        attempts = max(1, settings.llm_max_retries + 1)
        for attempt in range(1, attempts + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                    response = await client.post(
                        f"{base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    response.raise_for_status()
                    data = response.json()

                answer = data["choices"][0]["message"]["content"].strip()
                return answer, "llm"

            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                logger.warning(
                    "LLM API returned HTTP %s on attempt %d/%d.",
                    status_code,
                    attempt,
                    attempts,
                )
                if status_code < 500 and status_code != 429:
                    break
            except httpx.RequestError as exc:
                logger.warning(
                    "LLM API connection failed on attempt %d/%d: %s",
                    attempt,
                    attempts,
                    exc,
                )
            except (KeyError, IndexError, TypeError, ValueError):
                logger.exception("Malformed LLM API response payload.")
                break

            if attempt < attempts:
                await asyncio.sleep(0.5 * attempt)

        return self.fallback_response(messages)

    def fallback_response(self, messages: list[dict[str, str]]) -> tuple[str, str]:
        system_prompt = messages[0]["content"]
        after_context = system_prompt.split("Business context:", 1)[-1]
        context, _, workflow_section = after_context.partition("Live workflow data:")
        context = context.strip()
        workflow_data = workflow_section.strip()

        has_context = context and context != "No matching knowledge base records found."
        has_workflow = workflow_data and workflow_data != "No live external workflow record queried."

        if not has_context and not has_workflow:
            return (
                "I could not find verified information for that request. "
                "Please share more details or contact the support team.",
                "fallback",
            )

        parts: list[str] = []
        if has_context:
            parts.append(f"Based on our support knowledge base:\n\n{context}")
        if has_workflow:
            parts.append(f"Live workflow status:\n{workflow_data}")

        parts.append("If you need assistance with a specific case, please include your reference ID.")
        return "\n\n".join(parts), "fallback"