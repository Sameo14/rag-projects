# PDF Q&A with RAG (OpenAI + Qdrant)

Ask questions about a PDF and get answers that point you to the right page. This repo has two projects:

| Folder | What it does |
|---|---|
| [`rag/`](rag/) | `index.py` loads the PDF into a Qdrant vector database. `chat.py` answers your questions in the terminal. |
| [`rag_queue/`](rag_queue/) | The same Q&A as a web API. FastAPI puts each question on a Valkey (Redis) queue, and an RQ worker answers it in the background. |

`rag_queue` searches the data that `rag/index.py` stores in Qdrant, so do the indexing step first.

The sample PDF, `rag/PDF-Guide-Node-Andrew-Mead-v3.pdf`, is a Node.js guide by Andrew Mead.

## What you need

- [Python 3.12](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), which runs Qdrant and Valkey
- An [OpenAI API key](https://platform.openai.com/api-keys)

## Setup

Run every command in this README from the repo's root folder (the one containing this file), not from inside `rag/` or `rag_queue/`.

**1. Clone the repo**

```bash
git clone https://github.com/Sameo14/rag-projects.git
cd rag-projects
```

**2. Create a virtual environment and install the packages**

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**3. Add your OpenAI API key**

Copy `.env.example` to `.env` (Windows: `copy .env.example .env`, macOS/Linux: `cp .env.example .env`). Then open `.env` and replace `your-openai-api-key-here` with your key. Git ignores `.env`, so your key is never uploaded.

**4. Start Qdrant and Valkey**

With Docker Desktop running:

```bash
docker compose -f rag/docker-compose.yml up -d
docker compose -f rag_queue/docker-compose.yml up -d
```

**5. Index the PDF (once)**

```bash
python rag/index.py
```

This splits the PDF into chunks, embeds them with OpenAI and stores them in a Qdrant collection named `rag`. Run it only once, because running it again stores the same chunks a second time.

To use your own PDF, put it in `rag/` and change the file name on line 8 of `rag/index.py`.

## Run `rag`: ask in the terminal

```bash
python rag/chat.py
```

## Run `rag_queue`: web API with a background worker

Open two terminals, each in the repo root with the virtual environment activated.

Terminal 1, the API server:

```bash
python -m rag_queue.main
```

Terminal 2, the worker:

```bash
rq worker --worker-class rq.SimpleWorker
```

Then open http://127.0.0.1:8000/docs and try it:

1. `POST /chat` with your question. It returns a `job_id`.
2. `GET /result` with that `job_id`. It returns the answer, or `null` if the worker hasn't finished yet.

Answers are kept for 500 seconds (RQ's default), so fetch them soon after asking.

## Stop everything

Press Ctrl+C in each terminal, then:

```bash
docker compose -f rag/docker-compose.yml down
docker compose -f rag_queue/docker-compose.yml down
```

## Troubleshooting

- **`attempted relative import with no known parent package`** or **`No module named 'rag_queue'`**: start the server with `python -m rag_queue.main` from the repo root. `rag_queue` uses package imports such as `from .server import app`, so `python main.py`, or running from inside `rag_queue/`, won't work.
- **The worker crashes with an error about `os.fork` (Windows)**: start it with `--worker-class rq.SimpleWorker` as shown above. RQ's default worker needs `fork()`, which Windows doesn't have.
