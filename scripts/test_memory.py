import asyncio

from app.core.database import init_db, close_db

from app.services.agent_service import (
    run_conversation,
)

from app.memory.conversation import (
    get_history,
    list_conversations,
)


async def main():

    await init_db()

    try:

        print("NEXUS Persistent Memory Test")

        conversations = await list_conversations()

        print("\nExisting conversations:")

        for item in conversations:
            print(item["id"], item["title"])

        conversation_id = input(
            "\nEnter conversation ID "
            "or press Enter for a new session: "
        ).strip() or None

        while True:

            query = input(
                "\nYou: "
            ).strip()

            if query.lower() == "exit":
                break

            if query.lower() == "history":

                if conversation_id:
                    history = await get_history(
                        conversation_id
                    )

                    for item in history:
                        print(
                            f"{item['role']}: "
                            f"{item['content']}"
                        )

                continue

            if not query:
                continue

            print("NEXUS is processing...", flush=True)

            result = await run_conversation(
                query=query,
                conversation_id=conversation_id,
            )

            conversation_id = result[
                "conversation_id"
            ]

            print("\nNEXUS:", result["answer"])

            print(
                "\nConversation ID:",
                conversation_id,
            )

            print("Agents:", result["agents"])
            print("Tool calls:", result["tool_calls"])
            print("Steps:", result["steps"])

    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
