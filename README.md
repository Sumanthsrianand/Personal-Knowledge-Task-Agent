# Personal Knowledge & Task Agent

An agentic CLI assistant that combines local RAG-style note search, persistent todo management, and Gemini tool calling with loop protection. It includes fast, offline pytest evaluations for both tool behavior and agent control flow.

## Architecture

```mermaid
flowchart TD
    A[User Prompt] --> B[PersonalAgent]
    B --> C{LLM Decision}
    C -->|Need note context| D[Tool Execution]
    C -->|Need task action| D
    D --> D1[search_notes]
    D --> D2[add_todo / list_todos / complete_todo]
    D1 --> E[Tool result appended to conversation]
    D2 --> E
    E --> C
    C -->|Final response| F[Final Answer]
    C -->|Max steps reached| G[Safe fallback message]
```

## Quickstart

```bash
# 1) Clone and enter the project
git clone  https://github.com/Sumanthsrianand/Personal-Knowledge-Task-Agent
cd Personal-Knowledge-Task-Agent

# 2) Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS/Linux
# source .venv/bin/activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) Configure environment
# Windows (PowerShell)
Copy-Item .env.example .env
# macOS/Linux
# cp .env.example .env
# Then edit .env and set GEMINI_API_KEY

# 5) Run the CLI
python main.py
```

## Sample Terminal Session

```text
Personal Knowledge & Task Agent
Type 'exit' or 'quit' to leave.

You: What do my notes say about building Python REST APIs that return JSON, and add a todo to practice this for interviews?
[TOOL CALL] search_notes(query='Python REST APIs return JSON interview')
[TOOL CALL] add_todo(task='Practice building a Python REST API that returns JSON', due_date='')

Agent: Your notes recommend using requests/httpx to call REST APIs, checking status codes and timeouts, and returning clear JSON payloads. They also suggest designing resource-based endpoints, validating input early, and using json.loads/json.dumps (or json.load/json.dump for files) with stable, readable JSON output. I added a todo to practice building a Python REST API that returns JSON.
(steps: 3, tool_calls: 2)

You: exit
Goodbye!
```

## Automated Evaluation

Run the test suite:

```bash
pytest -v
```

What it validates:
- **Tool unit/edge cases (`src/tools.py`)**: keyword-overlap note retrieval, no-match handling, todo creation/listing/completion, and invalid todo ID behavior.
- **Agent loop logic (`src/agent.py`, mocked)**: the agent executes tool calls, returns structured output (`answer`, `tool_calls`, `steps`), and stops at `max_steps` instead of looping forever.
- **Isolation & speed**: tests use `tmp_path` and `monkeypatch` so real `data/` files are never modified, and no real Gemini API call is made.

## Project Structure

```text
.
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── main.py
├── data/
│   ├── notes/
│   │   ├── interview_prep.md
│   │   └── python_tips.md
│   └── todos.json
├── src/
│   ├── __init__.py
│   ├── agent.py
│   └── tools.py
└── tests/
    └── test_evals.py
```

## Notes

- The agent uses `google-genai` with Gemini function calling and a manual tool-calling loop (`max_steps` default: 5) for predictable control.
- `search_notes` uses simple local keyword-overlap retrieval over markdown chunks to keep the project easy to inspect and extend.
- Set `GEMINI_API_KEY` in `.env` before running the live CLI; tests do not require it.
