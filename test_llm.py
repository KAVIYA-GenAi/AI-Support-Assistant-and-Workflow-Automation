
import asyncio
import traceback

from app.services.llm_service import LLMService


async def main():
    messages = [
        {
            "role": "system",
            "content": "You are a helpful support assistant."
        },
        {
            "role": "user",
            "content": "Hello. Reply with: LLM connection successful."
        }
    ]

    try:
        service = LLMService()
        answer, mode = await service.generate(messages)

        print("\nLLM RESPONSE:")
        print(answer)
        print("\nMODE:", mode)

    except Exception as error:
        print("\nLLM CONNECTION FAILED:")
        print(type(error).__name__)
        print(str(error))
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
