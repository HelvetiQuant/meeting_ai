# Meeting AI

> AI-powered meeting intelligence platform — real-time transcription, speaker identification, AI solo conversations, knowledge graph, multi-tenant.

**Author**: Riccardo Gaetti — [riccardo.gaetti@gmail.com](mailto:riccardo.gaetti@gmail.com)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React 19 + Vite + TypeScript + Tailwind v4)      │
│  Live recording · Transcript feed · AI Solo 1:1 · Insights  │
│  Onboarding Wizard · Knowledge Graph · Tasks · Settings     │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST + WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│  FastAPI Backend (/api)                                     │
│  Auth · Meetings · Speakers · Tasks · Insights · AI Gateway │
│  Memory · WebSocket /ws/meetings/{id}/live                  │
└──────┬──────────────────────────┬───────────────────────────┘
       │ Celery tasks             │ Redis Streams
┌──────▼───────┐        ┌────────▼──────────────────────────┐
│  AI Worker   │        │  Event Bus (Redis Streams)        │
│  VAD →       │        │  transcript.completed             │
│  Diarize →   │        │  workflow.triggered               │
│  Transcribe →│        └───────────────────────────────────┘
│  Summarize → │
│  Tasks →     │  ┌──────────────┐  ┌───────────────┐
│  KG build    │  │  Supabase    │  │  Local SQLite │
└──────────────┘  │  (cloud DB)  │◄─►  (offline)    │
       │          └──────────────┘  └───────────────┘
┌──────▼──────────────────────────────────────────────────────┐
│  Neo4j Knowledge Graph · Prometheus · Grafana · Flower      │
└─────────────────────────────────────────────────────────────┘
```

### Live Audio Streaming Pipeline

```
Browser MediaRecorder (WebM/Opus, 1s chunks)
    │
    ▼ WebSocket (binary frames)
Backend VAD Session (accumulates chunks, 3s flush interval)
    │
    ▼ On flush (silence ≥ 500ms or interval elapsed)
Whisper Transcription (openai_api | local_whisper | auto)
    │
    ├──► Broadcast transcript segment (is_final=true)
    │
    └──► If AI Solo meeting → _generate_ai_solo_reply()
              │
              ▼ AIOrchestrator (Mistral → OpenAI → Local LLM)
              │
              ▼ Ethical Gate (PII redaction)
              │
              └──► Send ai_reply to frontend
                       │
                       ▼ Browser TTS (SpeechSynthesis)
```

## Features

- **Real-time transcription** — dual Whisper (OpenAI API + local) with auto-fallback
- **AI Solo 1:1 conversations** — speak naturally, AI responds with voice (server-side trigger)
- **Speaker diarization** — pyannote.audio + SpeechBrain ECAPA-TDNN + FAISS
- **Live AI advisor** — real-time WebSocket advice during meetings
- **Knowledge graph** — Neo4j entities: Person, Organization, Topic, Decision, Task
- **Long-term memory** — semantic recall via embeddings, org-scoped
- **Confidential meetings** — AES-256 envelope encryption with passphrase
- **Multi-tenant isolation** — Supabase Row Level Security per org
- **Integrations** — Gmail OAuth2, Microsoft Graph, Slack
- **Observability** — Prometheus + Grafana, structlog, OpenTelemetry

## Quick Start

### Docker Compose (recommended)

```bash
cp backend/.env.template backend/.env
# Edit backend/.env with your API keys
docker compose up --build
```

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Frontend | http://localhost:5173 |
| Flower | http://localhost:5555 |
| Grafana | http://localhost:3001 |
| Neo4j | http://localhost:7474 |

### Manual

```bash
# Backend
cd backend
cp .env.template .env  # edit with your keys
pip install -r requirements.txt
alembic upgrade head
uvicorn mip.app:app --reload

# Frontend
cd frontend
npm install --legacy-peer-deps
npm run dev
```

## Configuration

See `backend/.env.template` for all environment variables. Key settings:

| Variable | Default | Description |
|---|---|---|
| `DB_MODE` | `supabase` | `supabase` / `local` / `both` |
| `TRANSCRIPTION_BACKEND` | `auto` | `openai_api` / `local_whisper` / `auto` |
| `LOCAL_WHISPER_MODEL` | `base` | `tiny` / `base` / `small` / `medium` / `large-v3` |
| `OPENAI_MODEL_CHAT` | `gpt-4o` | Primary chat model |
| `MISTRAL_MODEL` | `mistral-large-latest` | Mistral chat model |
| `LOCAL_LLM_ENABLED` | `false` | Enable local LLM fallback |

## Tech Stack

**Backend**: Python 3.11, FastAPI, SQLAlchemy, Celery, Redis, Neo4j, Whisper, pyannote.audio  
**Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, Framer Motion, Zustand  
**Infra**: Docker Compose, Prometheus, Grafana, Flower, OpenTelemetry

## Project Structure

```
meeting_ai/
├── backend/
│   ├── mip/
│   │   ├── app.py              # FastAPI factory
│   │   ├── core/               # config, database, security, events
│   │   ├── models/             # SQLAlchemy ORM
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── api/                # REST routers
│   │   ├── ws/                 # WebSocket manager + routes
│   │   ├── engines/            # transcription, speaker, workflow, knowledge
│   │   ├── ai/                 # orchestrator, live_advisor, memory, prompts
│   │   ├── workers/            # Celery tasks
│   │   └── integrations/       # Gmail, Microsoft, Slack
│   ├── alembic/                # DB migrations
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                # AppShell, router
│   │   ├── design-system/      # tokens, ThemeProvider
│   │   ├── components/         # Button, Card, Badge, etc.
│   │   ├── api/                # Axios client
│   │   ├── stores/             # Zustand stores
│   │   └── features/           # auth, dashboard, live, meetings, onboarding, tasks
│   ├── electron/               # Electron main + preload
│   └── Dockerfile
├── infra/                      # Prometheus config
├── docker-compose.yml
├── LICENSE
└── CONTRIBUTING.md
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines, areas needing contribution, and development conventions.

## License

MIT — see [LICENSE](LICENSE)

---

# 🇮🇹 Italiano

## Architettura

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React 19 + Vite + TypeScript + Tailwind v4)      │
│  Registrazione live · Trascrizione · AI Solo 1:1 · Insight  │
│  Onboarding Wizard · Knowledge Graph · Task · Impostazioni  │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST + WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│  Backend FastAPI (/api)                                     │
│  Auth · Meeting · Speaker · Task · Insight · AI Gateway     │
│  Memoria · WebSocket /ws/meetings/{id}/live                 │
└──────┬──────────────────────────┬───────────────────────────┘
       │ Task Celery              │ Redis Streams
┌──────▼───────┐        ┌────────▼──────────────────────────┐
│  AI Worker   │        │  Event Bus (Redis Streams)        │
│  VAD →       │        │  transcript.completed             │
│  Diarizz. →  │        │  workflow.triggered               │
│  Trascriz. → │        └───────────────────────────────────┘
│  Riepilogo → │
│  Task →      │  ┌──────────────┐  ┌───────────────┐
│  KG build    │  │  Supabase    │  │  SQLite local │
└──────────────┘  │  (cloud DB)  │◄─►  (offline)    │
       │          └──────────────┘  └───────────────┘
┌──────▼──────────────────────────────────────────────────────┐
│  Neo4j Knowledge Graph · Prometheus · Grafana · Flower      │
└─────────────────────────────────────────────────────────────┘
```

### Pipeline di Streaming Audio Live

```
Browser MediaRecorder (WebM/Opus, chunk da 1s)
    │
    ▼ WebSocket (frame binari)
Backend VAD Session (accumula chunk, flush ogni 3s)
    │
    ▼ Al flush (silenzio ≥ 500ms o intervallo trascorso)
Trascrizione Whisper (openai_api | local_whisper | auto)
    │
    ├──► Broadcast segmento trascrizione (is_final=true)
    │
    └──► Se meeting AI Solo → _generate_ai_solo_reply()
              │
              ▼ AIOrchestrator (Mistral → OpenAI → LLM locale)
              │
              ▼ Ethical Gate (redazione PII)
              │
              └──► Invia ai_reply al frontend
                       │
                       ▼ TTS del browser (SpeechSynthesis)
```

## Funzionalità

- **Trascrizione real-time** — doppio Whisper (API OpenAI + locale) con auto-fallback
- **Conversazioni AI Solo 1:1** — parla naturalmente, l'AI risponde con voce (trigger server-side)
- **Diarizzazione speaker** — pyannote.audio + SpeechBrain ECAPA-TDNN + FAISS
- **AI advisor live** — consigli in tempo reale via WebSocket durante i meeting
- **Knowledge graph** — entità Neo4j: Persona, Organizzazione, Topic, Decisione, Task
- **Memoria a lungo termine** — richiamo semantico via embeddings, scope per organizzazione
- **Meeting confidenziali** — cifratura AES-256 envelope con passphrase
- **Isolamento multi-tenant** — Supabase Row Level Security per organizzazione
- **Integrazioni** — Gmail OAuth2, Microsoft Graph, Slack
- **Osservabilità** — Prometheus + Grafana, structlog, OpenTelemetry

## Avvio Rapido

### Docker Compose (consigliato)

```bash
cp backend/.env.template backend/.env
# Modifica backend/.env con le tue chiavi API
docker compose up --build
```

### Manuale

```bash
# Backend
cd backend
cp .env.template .env  # modifica con le tue chiavi
pip install -r requirements.txt
alembic upgrade head
uvicorn mip.app:app --reload

# Frontend
cd frontend
npm install --legacy-peer-deps
npm run dev
```

## Licenza

MIT — vedi [LICENSE](LICENSE)

## Contribuire

Vedi [CONTRIBUTING.md](CONTRIBUTING.md) per linee guida e aree di contributo.

---

# 🇩🇪 Deutsch

## Architektur

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React 19 + Vite + TypeScript + Tailwind v4)      │
│  Live-Aufnahme · Transkription · AI Solo 1:1 · Insights     │
│  Onboarding Wizard · Knowledge Graph · Aufgaben · Settings  │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST + WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│  FastAPI Backend (/api)                                     │
│  Auth · Meetings · Speaker · Tasks · Insights · AI Gateway  │
│  Memory · WebSocket /ws/meetings/{id}/live                  │
└──────┬──────────────────────────┬───────────────────────────┘
       │ Celery Tasks             │ Redis Streams
┌──────▼───────┐        ┌────────▼──────────────────────────┐
│  AI Worker   │        │  Event Bus (Redis Streams)        │
│  VAD →       │        │  transcript.completed             │
│  Diaris. →   │        │  workflow.triggered               │
│  Transkr. →  │        └───────────────────────────────────┘
│  Zusammenf. →│
│  Aufgaben →  │  ┌──────────────┐  ┌───────────────┐
│  KG build    │  │  Supabase    │  │  SQLite lokal │
└──────────────┘  │  (Cloud-DB)  │◄─►  (offline)    │
       │          └──────────────┘  └───────────────┘
┌──────▼──────────────────────────────────────────────────────┐
│  Neo4j Knowledge Graph · Prometheus · Grafana · Flower      │
└─────────────────────────────────────────────────────────────┘
```

### Live-Audio-Streaming-Pipeline

```
Browser MediaRecorder (WebM/Opus, 1s-Chunks)
    │
    ▼ WebSocket (binäre Frames)
Backend VAD-Session (sammelt Chunks, 3s Flush-Intervall)
    │
    ▼ Beim Flush (Stille ≥ 500ms oder Intervall abgelaufen)
Whisper-Transkription (openai_api | local_whisper | auto)
    │
    ├──► Transkriptsegment übertragen (is_final=true)
    │
    └──► Bei AI-Solo-Meeting → _generate_ai_solo_reply()
              │
              ▼ AIOrchestrator (Mistral → OpenAI → lokales LLM)
              │
              ▼ Ethical Gate (PII-Redaktion)
              │
              └──► ai_reply an Frontend senden
                       │
                       ▼ Browser-TTS (SpeechSynthesis)
```

## Funktionen

- **Echtzeit-Transkription** — duales Whisper (OpenAI API + lokal) mit Auto-Fallback
- **AI-Solo-1:1-Gespräche** — natürlich sprechen, AI antwortet mit Stimme (serverseitiger Trigger)
- **Speaker-Diarisierung** — pyannote.audio + SpeechBrain ECAPA-TDNN + FAISS
- **Live-AI-Berater** — Echtzeit-WebSocket-Ratschläge während Meetings
- **Knowledge Graph** — Neo4j-Entitäten: Person, Organisation, Thema, Entscheidung, Aufgabe
- **Langzeitgedächtnis** — semantischer Abruf via Embeddings, org-scoped
- **Vertrauliche Meetings** — AES-256-Umschlagverschlüsselung mit Passphrase
- **Multi-Tenant-Isolation** — Supabase Row Level Security pro Organisation
- **Integrationen** — Gmail OAuth2, Microsoft Graph, Slack
- **Observability** — Prometheus + Grafana, structlog, OpenTelemetry

## Schnellstart

### Docker Compose (empfohlen)

```bash
cp backend/.env.template backend/.env
# backend/.env mit API-Schlüsseln bearbeiten
docker compose up --build
```

### Manuell

```bash
# Backend
cd backend
cp .env.template .env  # mit Schlüsseln bearbeiten
pip install -r requirements.txt
alembic upgrade head
uvicorn mip.app:app --reload

# Frontend
cd frontend
npm install --legacy-peer-deps
npm run dev
```

## Lizenz

MIT — siehe [LICENSE](LICENSE)

## Beitragen

Siehe [CONTRIBUTING.md](CONTRIBUTING.md) für Richtlinien und Beitragbereiche.

---

# 🇫🇷 Français

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React 19 + Vite + TypeScript + Tailwind v4)      │
│  Enregistrement live · Transcription · AI Solo 1:1 · Info   │
│  Onboarding Wizard · Knowledge Graph · Tâches · Paramètres  │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST + WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│  Backend FastAPI (/api)                                     │
│  Auth · Réunions · Speakers · Tâches · Insights · AI        │
│  Mémoire · WebSocket /ws/meetings/{id}/live                 │
└──────┬──────────────────────────┬───────────────────────────┘
       │ Tâches Celery            │ Redis Streams
┌──────▼───────┐        ┌────────▼──────────────────────────┐
│  AI Worker   │        │  Event Bus (Redis Streams)        │
│  VAD →       │        │  transcript.completed             │
│  Diaris. →   │        │  workflow.triggered               │
│  Transcr. →  │        └───────────────────────────────────┘
│  Résumé →    │
│  Tâches →    │  ┌──────────────┐  ┌───────────────┐
│  KG build    │  │  Supabase    │  │  SQLite local │
└──────────────┘  │  (cloud DB)  │◄─►  (offline)    │
       │          └──────────────┘  └───────────────┘
┌──────▼──────────────────────────────────────────────────────┐
│  Neo4j Knowledge Graph · Prometheus · Grafana · Flower      │
└─────────────────────────────────────────────────────────────┘
```

### Pipeline de Streaming Audio en Direct

```
Browser MediaRecorder (WebM/Opus, chunks de 1s)
    │
    ▼ WebSocket (trames binaires)
Backend VAD Session (accumule les chunks, flush toutes les 3s)
    │
    ▼ Au flush (silence ≥ 500ms ou intervalle écoulé)
Transcription Whisper (openai_api | local_whisper | auto)
    │
    ├──► Diffusion du segment de transcription (is_final=true)
    │
    └──► Si réunion AI Solo → _generate_ai_solo_reply()
              │
              ▼ AIOrchestrator (Mistral → OpenAI → LLM local)
              │
              ▼ Ethical Gate (censure PII)
              │
              └──► Envoi ai_reply au frontend
                       │
                       ▼ TTS du navigateur (SpeechSynthesis)
```

## Fonctionnalités

- **Transcription en temps réel** — double Whisper (API OpenAI + local) avec auto-fallback
- **Conversations AI Solo 1:1** — parlez naturellement, l'IA répond avec voix (déclenchement côté serveur)
- **Diarisation des locuteurs** — pyannote.audio + SpeechBrain ECAPA-TDNN + FAISS
- **Conseiller IA en direct** — conseils en temps réel via WebSocket pendant les réunions
- **Knowledge graph** — entités Neo4j: Personne, Organisation, Sujet, Décision, Tâche
- **Mémoire à long terme** — rappel sémantique via embeddings, par organisation
- **Réunions confidentielles** — chiffrement AES-256 envelope avec phrase de passe
- **Isolation multi-tenant** — Supabase Row Level Security par organisation
- **Intégrations** — Gmail OAuth2, Microsoft Graph, Slack
- **Observabilité** — Prometheus + Grafana, structlog, OpenTelemetry

## Démarrage Rapide

### Docker Compose (recommandé)

```bash
cp backend/.env.template backend/.env
# Modifier backend/.env avec vos clés API
docker compose up --build
```

### Manuel

```bash
# Backend
cd backend
cp .env.template .env  # modifier avec vos clés
pip install -r requirements.txt
alembic upgrade head
uvicorn mip.app:app --reload

# Frontend
cd frontend
npm install --legacy-peer-deps
npm run dev
```

## Licence

MIT — voir [LICENSE](LICENSE)

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md) pour les directives et les domaines de contribution.
