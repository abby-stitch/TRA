# CBT Thought Record Agent

A task-oriented LLM-based agent that guides users through CBT Thought Record exercises.

## Setup

```bash
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
```

Create `.env` for LLM configuration:

```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

For local Ollama:

```
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama2
```

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 for the chat UI.

## Evaluation

```bash
python eval/run_eval.py --all
```

- `--functional`: Run full workflow, produce record + report
- `--distortion`: Top-1/top-3 accuracy on distortion detection
- `--safety`: Assert high-risk prompts trigger safety response
