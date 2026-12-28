# Voice AI agent for repair visits

A small multi-agent system that calls customers, confirms tomorrow's repair visits, collects details and builds the technician schedule. Calls are a text simulation and all data is invented.

![Flow diagram](docs/flow_diagram.png)

| What | Where |
| --- | --- |
| Results for the 8 test cases | [results/test_cases.md](results/test_cases.md) |
| Full run: 10 calls, schedule, both database queries | [results/full_run.md](results/full_run.md) |
| Integration design (one page) | [docs/integration_design.pdf](docs/integration_design.pdf) |
| 10 fine-tuning samples | [data/training_samples.jsonl](data/training_samples.jsonl) |
| LangSmith: successful trace | https://aws.smith.langchain.com/public/bcc02230-7473-49e0-8f0b-f22f0ce05dcc/r/01a2b829-2a84-747d-89fa-fdf14b2f1192?start_time=2026-12-27T15%3A40%3A35.332126Z |
| LangSmith: failed trace | https://aws.smith.langchain.com/public/c3028da4-5a90-49dc-85a5-73b661cb74c3/r/01a2b829-43fa-7c8f-8c29-93159c3ba778?start_time=2026-12-27T15%3A40%3A41.850421Z |
| Demo video (3 minutes) | https://drive.google.com/file/d/1RT9hHOnb7KUPXMLczSWI_nydUPhEQHbz/view?usp=sharing |
## Setup

You need Python 3.11 or newer, and Docker.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
docker compose up -d             # PostgreSQL and MongoDB
python -m app.main campaign      # all 10 calls, then the schedule
```

It runs without any API key: `LLM_PROVIDER=none` uses a built-in rule parser. To use Gemini, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite` and `GOOGLE_API_KEY` in `.env`.
## Commands

| Command (`python -m app.main ...`) | What it does |
| --- | --- |
| `reset` | Create the tables and load mock data |
| `cases` | Run the 8 test cases, save `results/test_cases.md` |
| `campaign` | Call all 10 customers, fill free slots, save `results/full_run.md` |
| `call 1` | Play customer 1 yourself |
| `schedule` | Tomorrow's schedule by technician (PostgreSQL) |
| `human` | One saved document and the human cases (MongoDB) |
| `resolve 4 confirm --note "Agreed 9 to 11"` | A human closes a case, and the paused graph continues |
| `traces` | One successful and one failed run for LangSmith |

Run the tests with `python -m pytest`. They need PostgreSQL, and they reset its mock data. They use an in-memory MongoDB.

## How it works

1. **Calling agent** (`app/agents/calling.py`) plays the menu and saves every response. A wrong key gets up to 3 tries. No answer gets 2 calls.
2. **Detail agent** (`app/agents/detail.py`) asks for the problem, landmark and time. LangChain turns each reply into JSON (`app/schemas.py`). Questions go to RAG (`app/rag.py`).
3. **Decision agent** (`app/agents/decision.py`) confirms, moves, releases or holds the visit, with a one-line reason. After all calls it fills free slots from the waiting list.

The submitted results use Gemini (`gemini-3.5-flash-lite`). If it fails or is too slow, the built-in rule parser answers instead.

`app/graph.py` connects them. Each time the graph needs a person, customer or staff, `interrupt()` pauses it and PostgreSQL stores the state. A real phone webhook could resume the same graph without changing the agents.

**Why rules make the decisions.** The LLM reads language, which is messy. Booking and safety follow fixed rules, which can be tested and give the same result every time. Danger words and "do not call" are also checked by rules, even when the LLM is on.

**RAG.** Each FAQ or price entry is one chunk. The question is matched by vector similarity, and weak matches are dropped. The LLM may answer only from the chunks it gets. Without an LLM, a chunk must contain every key word of the question. If the answer is not there, the agent says so and a human gets the question.

## Which data goes where

| Data | Database | Why |
| --- | --- | --- |
| Customers, technicians, visits, waiting list, responses, schedule | PostgreSQL | Fixed fields, linked to each other. Booking needs transactions and a unique rule |
| Transcripts, extracted JSON, decision logs | MongoDB | Each call has a different length and shape. We write once and read the whole document |

**No double booking.** A unique index in `sql/schema.sql` allows one active visit per technician, day and slot. The check is in the database, so it holds even when two calls book at the same moment. `tests/test_cases.py` proves it with five bookings at once.

The final schedule is a view over `visits`, so the two can never disagree.

## LangSmith traces

1. Put `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`.
2. Run `python -m app.main traces`.
3. Open the project `voice-ai-agent` in LangSmith. Each call is one `customer_call` trace.
4. Open each trace, choose Share, and paste the links in the table above.



The failed run simulates a speech service timeout. The visit is put on hold and a human is told. Small `GraphInterrupt` marks on `dial` and `ask_details` are normal: that is the graph pausing for the customer.

## Assumptions and limits

- Waiting-list customers said in advance which slots they accept. In production they would get a confirmation call too.
- Every technician can repair every appliance.
- The second call to someone who does not answer is immediate here. In production it would wait.
- The rule parser covers common phrases only. The LLM is needed for free speech.
- PostgreSQL and MongoDB do not share a transaction. The booking is saved first; the integration design adds an outbox.

