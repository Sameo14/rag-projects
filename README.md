# PDF Q&A with RAG (OpenAI + Qdrant)

Ask questions about a PDF in plain English and get answers that point you to the right page, using retrieval-augmented generation (RAG).

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-gpt--4o--mini-412991)
![Qdrant](https://img.shields.io/badge/Qdrant-vector%20DB-DC244C)
![Valkey + RQ](https://img.shields.io/badge/Valkey%20%2B%20RQ-job%20queue-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

This repo holds two projects that share one Qdrant database:

| Project | What it does |
|---|---|
| [`rag/`](rag/) | Turns the PDF into searchable chunks in Qdrant (`index.py`), then answers your questions in the terminal (`chat.py`). |
| [`rag_queue/`](rag_queue/) | The same Q&A as a web API. FastAPI puts each question on a Valkey (Redis) queue and an RQ worker answers it in the background, so the API never waits on OpenAI. |

## How it works

```mermaid
flowchart LR
    PDF["PDF"] -->|"split into chunks + embed"| Qdrant[("Qdrant")]
    Q["Your question"] -->|"embed + similarity search"| Qdrant
    Qdrant -->|"most relevant chunks"| LLM["OpenAI gpt-4o-mini"]
    Q --> LLM
    LLM --> A["Answer with page numbers"]
```

1. **Index (once):** `rag/index.py` splits the PDF into 1,000-character chunks (with 400 characters of overlap), turns each chunk into a vector with OpenAI's `text-embedding-3-large`, and stores the vectors in Qdrant.
2. **Retrieve:** your question is embedded the same way, and Qdrant returns the chunks closest to it.
3. **Generate:** `gpt-4o-mini` answers using only those chunks and tells you which page to read.

## Project structure

```text
.
├── rag/
│   ├── index.py                 # load the PDF, split it, store embeddings in Qdrant
│   ├── chat.py                  # ask questions in the terminal
│   ├── docker-compose.yml       # Qdrant (port 6333)
│   └── PDF-Guide-Node-Andrew-Mead-v3.pdf
├── rag_queue/
│   ├── main.py                  # starts the API server (uvicorn)
│   ├── server.py                # API routes: /, /chat, /result
│   ├── clients/rq_client.py     # connection to the Valkey queue
│   ├── queues/worker.py         # the job: search Qdrant, then ask OpenAI
│   └── docker-compose.yml       # Valkey, a Redis-compatible store (port 6379)
├── requirements.txt
└── .env.example
```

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

This stores the PDF's chunks in a Qdrant collection named `rag`. Run it only once, because running it again stores the same chunks a second time.

To use your own PDF, put it in `rag/` and change the file name on line 8 of `rag/index.py`.

## Usage

### Option 1: ask in the terminal (`rag`)

```bash
python rag/chat.py
```

Type your question when asked. The answer prints right away.

### Option 2: web API with a background worker (`rag_queue`)

```mermaid
sequenceDiagram
    participant You
    participant API as FastAPI server
    participant Queue as Valkey queue
    participant Worker as RQ worker
    You->>API: POST /chat?query=...
    API->>Queue: add a job
    API-->>You: job_id
    Worker->>Queue: take the job
    Note over Worker: search Qdrant, then ask OpenAI
    Worker->>Queue: save the answer
    You->>API: GET /result?job_id=...
    API->>Queue: read the answer
    API-->>You: answer
```

Open two terminals, each in the repo root with the virtual environment activated.

Terminal 1, the API server:

```bash
python -m rag_queue.main
```

Terminal 2, the worker:

```bash
rq worker --worker-class rq.SimpleWorker
```

The server runs at http://127.0.0.1:8000 and has these endpoints:

| Method | Path | What it does |
|---|---|---|
| `GET` | `/` | Health check. Returns `{"server": "running"}`. |
| `POST` | `/chat?query=...` | Queues your question. Returns `{"job_id": "...", "status": "queued"}`. |
| `GET` | `/result?job_id=...` | Returns `{"result": "..."}` with the answer, or `null` while the worker is still busy. |

The easiest way to try them is the interactive page at http://127.0.0.1:8000/docs. Or use curl (on Windows PowerShell, type `curl.exe` instead of `curl`):

```bash
curl -X POST "http://127.0.0.1:8000/chat?query=What%20is%20Node.js"
# {"job_id":"<job_id>","status":"queued"}

curl "http://127.0.0.1:8000/result?job_id=<job_id>"
# {"result":"<the answer>"}
```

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
- **`Connection refused` on port 6333 or 6379**: Docker Desktop isn't running, or the containers aren't started. Repeat setup step 4.

## Credits

The sample PDF, `rag/PDF-Guide-Node-Andrew-Mead-v3.pdf`, is a Node.js guide by Andrew Mead.
