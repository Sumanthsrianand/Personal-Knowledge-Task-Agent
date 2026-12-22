"""PersonalAgent: a small tool-calling agent using the google-genai SDK."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.tools import TOOL_FUNCTIONS, add_todo, complete_todo, list_todos, search_notes

SYSTEM_INSTRUCTION = (
    "You are a helpful Personal Knowledge & Task Agent. "
    "Use search_notes to answer questions from the user's notes before answering. "
    "Use add_todo, list_todos, and complete_todo to manage tasks."
)


class PersonalAgent:
    """A minimal Gemini-powered agent with a manual tool-calling loop."""

    def __init__(self, client: Any = None, max_steps: int = 5):
        """Initialize the agent.

        Args:
            client: Optional injected Gemini client (useful for tests/mocking).
            max_steps: Maximum number of model-tool loop iterations.
        """
        load_dotenv()
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
        self.max_steps = max_steps
        self.client = client or genai.Client(api_key=self.api_key)
        self.tools = [search_notes, add_todo, list_todos, complete_todo]

    def run(self, user_prompt: str) -> dict:
        """Run the agent on a user prompt.

        The agent sends the prompt to Gemini, executes requested tools in a
        manual loop, and returns the final answer with trace metadata.

        Args:
            user_prompt: The user's request.

        Returns:
            A dictionary with keys:
            - answer: final text response (or a max-steps message)
            - tool_calls: list of executed tool call records
            - steps: number of model iterations performed
        """
        contents: list[types.Content] = [
            types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])
        ]
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=self.tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

        tool_calls: list[dict[str, Any]] = []
        steps = 0

        for _ in range(self.max_steps):
            steps += 1
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config,
            )

            candidate = response.candidates[0]
            content = candidate.content
            parts = list(content.parts or [])
            function_call_parts = [part for part in parts if getattr(part, "function_call", None)]

            if not function_call_parts:
                answer = self._extract_text(response, parts)
                return {"answer": answer, "tool_calls": tool_calls, "steps": steps}

            # Keep the model's tool-call message in the conversation history.
            contents.append(content)

            response_parts: list[types.Part] = []
            for part in function_call_parts:
                function_call = part.function_call
                name = function_call.name
                raw_args = getattr(function_call, "args", None) or {}
                args = dict(raw_args)
                print(f"[TOOL CALL] {name}({self._format_args(args)})")
                tool_calls.append({"name": name, "args": args})

                tool = TOOL_FUNCTIONS.get(name)
                if tool is None:
                    result = f"Error: unknown tool '{name}'."
                else:
                    try:
                        result = tool(**args)
                    except Exception as exc:  # Defensive: tools should return errors as strings.
                        result = f"Error executing {name}: {exc}"

                response_parts.append(
                    types.Part.from_function_response(
                        name=name,
                        response={"result": result},
                    )
                )

            contents.append(types.Content(role="user", parts=response_parts))

        return {
            "answer": "Reached maximum tool-calling steps without a final answer.",
            "tool_calls": tool_calls,
            "steps": steps,
        }

    @staticmethod
    def _format_args(args: dict[str, Any]) -> str:
        """Format tool arguments for trace logging."""
        return ", ".join(f"{key}={value!r}" for key, value in args.items())

    @staticmethod
    def _extract_text(response: Any, parts: list[Any]) -> str:
        """Extract text from a response, falling back to part inspection."""
        text = getattr(response, "text", None)
        if isinstance(text, str) and text.strip():
            return text

        texts: list[str] = []
        for part in parts:
            part_text = getattr(part, "text", None)
            if isinstance(part_text, str) and part_text:
                texts.append(part_text)
        return "\n".join(texts).strip()
