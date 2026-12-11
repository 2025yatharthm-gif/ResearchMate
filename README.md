# ResearchMate AI

A conversational academic research assistant built with React 19, Vite, Tailwind CSS 4, Python, Flask, Groq, OpenAlex, Crossref, and Pydantic. Ask a research question in natural language to classify the topic, generate Boolean queries, discover publications, verify available DOI metadata, rank results, and receive a cited research response.

Research responses are grounded in retrieved OpenAlex metadata and abstracts. A second structured Groq pass splits report content into factual claims, classifies each claim as supported, partially supported, insufficiently evidenced, or contradicted, and maps it to retrieved publication IDs. Any displayed evidence excerpt is checked against that publication's abstract. These AI assessments are not proof: full publication texts are not fetched, and users should verify important claims against the linked sources.

## Technology Stack

- **Frontend:** React 19, Vite, Tailwind CSS 4
- **Backend:** Python and Flask
- **Structured validation:** Pydantic
- **AI inference:** Groq
- **Academic discovery:** OpenAlex
- **DOI and metadata verification:** Crossref

## Requirements

- Node.js 18+ and npm
- Python 3.10+ and pip
- A Groq API key

OpenAlex and Crossref are used without API keys. No other AI provider or paid API is required.

## Setup

Copy the backend environment example and set the Groq key:

```bash
cp backend/.env.example backend/.env
```

Keep the key in `backend/.env`; never expose it through frontend configuration or commit environment files.

Install and start the backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Start the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173`. Flask runs at `http://localhost:5001`; Vite proxies `/api` requests to it by default.

## Conversations and API

ResearchMate stores conversations in a local JSON file, defaulting to `backend/instance/research_sessions.json`. The path can be changed with `RESEARCH_SESSION_FILE`. Flask writes the file atomically; it stores session titles and pin state, messages, research input and prompt version, classification, tool recommendations, Boolean queries, publication records with verification and relevance metadata, and generated reports with evidence assessments. This supports reopening conversations after browser refreshes and backend restarts, provided the file remains available. The file is ignored by Git. Back it up to retain history across machines, and use persistent storage when deploying on an environment with an ephemeral filesystem. This file-based store is local to the backend instance.

- `POST /api/sessions` — create a conversation
- `GET /api/sessions?q=<search>` — list/search conversation summaries
- `GET /api/sessions/<id>` — reopen a conversation and its message history
- `PATCH /api/sessions/<id>` — rename or pin/unpin
- `DELETE /api/sessions/<id>` — delete a conversation
- `POST /api/sessions/<id>/messages` — conduct research or ask a follow-up

The first message triggers classification, Boolean query generation, OpenAlex discovery, Crossref checks, relevance ranking, a Groq-generated research report, and claim-level evidence assessment. Follow-up messages retain conversation context and use the session's retrieved sources.

## Case Study 12: Tool Selection and Demonstration

After the first research message, ResearchMate identifies the classified discipline and research type, maps the type to research activities, and ranks the original eight tools. Suitability is a transparent 0–100 weighted score: source availability (15%), citation support (10%), discipline fit (15%), research-type fit (20%), output-format fit (10%), activity coverage (20%), Boolean-query support (5%), and large-paper-set support (5%). The top three include reasons; the expandable comparison matrix shows all eight tools and their capabilities.

The classification panel also offers an on-demand comparison of the Basic, Structured, and Optimized prompts. Each version is run separately against the same saved research brief; this uses three Groq classification requests and does not replace the conversation's saved report.

```mermaid
flowchart LR
    A[Research topic] --> B[Groq classification]
    B --> C[Discipline and research activities]
    B --> D[Three prompt versions available for comparison]
    C --> E[Eight-tool suitability scoring]
    B --> F[Boolean search queries]
    E --> G[Persist session results]
    F --> H[OpenAlex publication discovery]
    H --> I[Crossref DOI and metadata verification]
    I --> J[Keyword relevance ranking]
    J --> K[Grounded report and claim evidence]
    K --> G
    G --> L[React conversation and comparison views]
```

The Flask workflow uses the local JSON session store described above for generated classifications, tool recommendations, Boolean queries, publication records, verification statuses, and reports.

### Five discipline-spanning demonstration topics

| Discipline | Research topic |
| --- | --- |
| Computer Science | Large language models in software engineering |
| Medicine & Health | Machine learning for early detection of diabetic retinopathy |
| Natural Sciences | Urban tree canopy and heat mitigation |
| Business & Economics | Minimum wage effects on employment |
| Education | Spaced repetition and long-term student learning |

These are live demonstration prompts, not prewritten results. Backend unit tests use mocked API responses; live OpenAlex and Crossref outcomes must be reported separately from those tests.
