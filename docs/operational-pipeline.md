# Operational Pipeline — Meeting Intelligence Platform

This document describes the end-to-end operational pipeline of a meeting from capture to actionable output.

## End-to-end flow

```mermaid
flowchart TD
    A[User creates / joins meeting<br/>MeetingOnboardingScreen] --> B[Meeting created via REST<br/>POST /meetings]
    B --> C[Live audio capture<br/>MediaRecorder in LiveMeetingScreen]
    C --> D[Audio chunks streamed<br/>WebSocket /ws/meetings/{id}/live]
    D --> E[Voice Activity Detection]
    E --> F[Transcription<br/>OpenAI Whisper API / local Whisper]
    F --> G[Speaker Diarization<br/>pyannote.audio + SpeechBrain]
    G --> H[Speaker Registry<br/>POST /speakers]
    H --> I[Real-time AI Advisor<br/>ai/live_advisor.py]
    I --> J[Live advice broadcast<br/>WebSocket]
    H --> K[Post-meeting Celery pipeline<br/>mip/workers/tasks.py]
    K --> L[Summarization]
    K --> M[Insight Extraction]
    K --> N[Task Generation]
    K --> O[Email Drafts]
    K --> P[Knowledge Graph Build<br/>Neo4j]
    L --> Q[Meeting Detail View<br/>transcript · summary · insights]
    M --> Q
    N --> R[Tasks Kanban<br/>TasksScreen]
    O --> S[Integrations<br/>Gmail · Outlook · Slack]
    P --> T[Knowledge Graph Screen]
```

## Phase details

### 1. Meeting onboarding
- The user selects meeting type, details, privacy and optional confidential passphrase.
- `MeetingOnboardingScreen` calls `POST /meetings`.
- For confidential meetings the backend uses AES-256 envelope encryption (`mip/core/confidential.py`).

### 2. Live capture & WebSocket stream
- `LiveMeetingScreen` starts `MediaRecorder` and sends audio chunks through the WebSocket endpoint.
- The backend receives chunks, runs VAD and forwards them to the transcription engine.

### 3. Real-time transcription & diarization
- Transcription backends: `openai_api`, `local_whisper` or `auto` fallback (`mip/engines/transcription/`).
- Speaker diarization uses `pyannote.audio` 3.1 + `SpeechBrain` ECAPA-TDNN embeddings + FAISS (`mip/engines/speaker/`).
- Identified speakers are stored via `/speakers` and shown in the live transcript feed.

### 4. Real-time AI advisor
- `mip/ai/live_advisor.py` generates contextual suggestions during the meeting.
- Advice is broadcast back to the WebSocket and shown in the `LiveMeetingScreen` advice panel.

### 5. Post-meeting AI pipeline
- A Celery task (`mip/workers/tasks.py`) orchestrates the full pipeline:
  1. Classify meeting type and pick a workflow.
  2. Generate summary (`/ai/summarize`).
  3. Extract insights (`/ai/extract-insights`).
  4. Generate tasks (`/ai/generate-tasks`).
  5. Draft follow-up emails (`/ai/generate-email`).
  6. Build Neo4j knowledge graph (`/ai/build-KG`).

### 6. Memory & knowledge graph
- Long-term memory is stored in `/memory` with org-scoped semantic recall via embeddings.
- The knowledge graph is persisted in Neo4j and exposed via `/knowledge/meetings/{id}/graph`.

### 7. Integrations & notifications
- Email drafts are approved in the UI and sent via Gmail OAuth2 or Microsoft Graph.
- Slack rich messages can be triggered from insights or tasks.

## Observability
- Prometheus metrics and Grafana dashboards (`infra/`).
- Celery monitoring via Flower (`docker-compose.yml`).
- Structured logs via `structlog` and optional OpenTelemetry traces.

## Confidentiality
- Confidential meetings require a 5-word passphrase to unlock.
- Insights are redacted until the meeting is unlocked via `POST /meetings/{id}/unlock`.
