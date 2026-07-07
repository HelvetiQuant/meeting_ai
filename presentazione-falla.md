# Presentazione — MeetingAI Enterprise

## Slide 1: Titolo

**MeetingAI Enterprise**
*Piattaforma AI per l'intelligence delle riunioni aziendali*

Trasformazione vocale → conoscenza strutturata → azione automatica.

---

## Slide 2: Il Problema

**Ogni giorno, milioni di riunioni. Nessuna memoria.**

- 60% delle decisioni prese in riunione vengono perse o dimenticate
- 40% del tempo speso in follow-up manuali (email, task, riepiloghi)
- Speaker identification manuale: errori, tempo perso
- Nessuna knowledge graph delle relazioni inter-personali e aziendali
- dati sensibili non protetti in registrazioni cloud

**Costo stimato**: 20+ ore/sette per manager in follow-up e recupero informazioni.

---

## Slide 3: La Soluzione

**MeetingAI Enterprise — pipeline completa:**

1. **Registrazione** → Electron desktop app con audio recording locale
2. **Trascrizione** → Dual Whisper (OpenAI API + local offline fallback)
3. **Diarizzazione** → pyannote.audio 3.1 + SpeechBrain ECAPA-TDNN embeddings
4. **Identificazione speaker** → FAISS vector index, match automatico
5. **AI orchestration** → GPT-4o: summary, insights, tasks, emails, knowledge graph
6. **Live advisor** → suggerimenti in tempo reale durante la riunione
7. **Long-term memory** → semantic recall con embeddings, org-scoped
8. **Knowledge graph** → Neo4j: Person, Organization, Topic, Decision, Task, Product

---

## Slide 4: Architettura Tecnica

```
Electron Desktop (React 19 + Vite + TypeScript)
        │ REST + WebSocket
FastAPI Backend (Python 3.11)
  ├── Auth (JWT + RBAC)
  ├── Meetings CRUD + audio upload
  ├── AI Gateway (summarize, extract, generate, classify)
  ├── Memory API (semantic recall)
  ├── WebSocket live (transcript + advice)
  └── Integrations (Gmail, Outlook, Slack)
        │ Celery tasks
AI Worker Pipeline
  VAD → Diarize → Transcribe → Identify → Summarize → Tasks → Email → KG
        │
Neo4j · Redis · Supabase (Postgres) · SQLite (offline)
```

**Stack**: FastAPI, Celery, Redis, Neo4j, Supabase, OpenAI GPT-4o, Whisper, React 19, Electron, Tailwind CSS v4, Zustand, React Query, Framer Motion.

---

## Slide 5: Sicurezza

**Enterprise-grade security:**

- **AES-256 envelope encryption** per meeting confidenziali con passphrase 5 parole
- **Multi-tenant isolation** — Supabase Row Level Security per organizzazione
- **JWT + RBAC** — ruoli: admin, member, viewer
- **Electron sandboxing** — context isolation, no nodeIntegration, strict CSP
- **Dual DB mode** — Supabase (cloud) + SQLite (fully offline, privacy-first)
- **Token refresh** automatico con revoca lato server
- **No dati audio persistenti** — processing e cancellazione

---

## Slide 6: AI Engine

**Multi-provider AI gateway:**

| Capability | Model | Output |
|---|---|---|
| Transcription | Whisper-1 / local Whisper | Timestamped segments |
| Summarization | GPT-4o | Structured summary |
| Insight extraction | GPT-4o | Entities, decisions, risks, opportunities |
| Task generation | GPT-4o | Assignee, priority, due date |
| Email generation | GPT-4o | Follow-up, thank-you, proposal, reminder |
| Meeting classification | GPT-4o | sales, HR, legal, project, education, other |
| Knowledge graph | GPT-4o | Entities + relationships → Neo4j |
| Live advisor | GPT-4o | Real-time suggestions during meeting |
| Memory recall | text-embedding-3-small | Semantic search across org memory |

**Fallback**: local LLM (llama3 via Ollama) quando OpenAI non è disponibile.

---

## Slide 7: Frontend Desktop

**Electron + React 19 + Vite + TypeScript strict**

- **Onboarding wizard** — 4 step: tipo meeting → dettagli → privacy → review
- **Dashboard** — KPIs, meeting recenti, task pending, insights
- **Live meeting** — registrazione audio, trascrizione real-time, AI advice panel, audio level meter
- **Meeting detail** — tab: transcript, summary, tasks, insights, emails, knowledge graph
- **Tasks kanban** — drag-and-drop, CRUD completo, filtri priorità/status
- **Insights** — vista org-wide con filtro per tipo, confidence bar
- **Settings** — profilo, AI preferences, privacy, integrations, audio, theme
- **Command palette** — Cmd+K per navigazione rapida
- **Dark/light theme** — design tokens, Tailwind CSS v4, Framer Motion animations

---

## Slide 8: Roadmap

**Completato (v2.0.0):**
- ✅ Electron desktop app (React 19 + Vite)
- ✅ Backend completo con tutti gli endpoint API
- ✅ AI pipeline (Whisper + GPT-4o + knowledge graph)
- ✅ Confidential meetings con AES-256
- ✅ Long-term memory con semantic recall
- ✅ Docker Compose (backend + frontend + Redis + Neo4j + Grafana)

**Prossimo:**
- 🔲 Testing completo (unit, integration, E2E)
- 🔲 CI/CD pipeline
- 🔲 Mobile companion app
- 🔲 Real-time collaboration (multi-user live editing)
- 🔲 Custom workflow builder (visual DSL)
- 🔲 On-premise deployment (air-gapped)

---

## Slide 9: Demo

**Flusso demo:**

1. Avvio app → dashboard con KPIs
2. Click "New Meeting" → onboarding wizard (tipo: Sales Call)
3. Start recording → live transcription + AI advice
4. Stop → processing automatico (transcript, summary, tasks, insights)
5. Meeting detail → tab knowledge graph (entità estratte)
6. Tasks kanban → spostamento task tra colonne
7. Insights → vista org-wide con filtri
8. Settings → theme toggle, AI preferences

---

## Slide 10: Team & Contatti

**Sviluppato da**: MeetingAI Team

**Stack tecnologico**: 12+ tecnologie enterprise-grade

**Deployment**: Docker Compose (1 comando) o Electron packaging

**Repo**: `meeting-intelligence-platform`

---

*Questa presentazione è generata automaticamente dal codice e dalla documentazione del progetto.*
