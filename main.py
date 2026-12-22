"""CLI entry point for the Personal Knowledge & Task Agent."""

from __future__ import annotations

from src.agent import PersonalAgent


def main() -> None:
    """Run an interactive CLI loop for the agent."""
    agent = PersonalAgent()
    print("Personal Knowledge & Task Agent")
    print("Type 'exit' or 'quit' to leave.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        try:
            result = agent.run(user_input)
        except Exception as exc:
            print(f"\nError: {exc}\n")
            continue

        print(f"\nAgent: {result['answer']}")
        print(
            f"(steps: {result['steps']}, tool_calls: {len(result['tool_calls'])})\n"
        )


if __name__ == "__main__":
    main()
