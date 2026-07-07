# Changelog — Meeting Intelligence Platform

## [2.0.0] — 2026-06-30

### Breaking Changes
- **Frontend rebuild**: replaced React Native / Expo with Electron + React 19 + Vite + TypeScript strict
- Old `frontend/` directory completely replaced — no backward compatibility with Expo code
- WebSocket endpoint: `/ws/meetings/{id}/live` (was incorrectly referenced as `/transcribe` in frontend)

### Added — Frontend (Electron + React 19)
- Electron main process with strict CSP, context isolation, sandbox, no nodeIntegration
- Electron preload with secure IPC bridge
- React 19 + Vite + TypeScript strict + Tailwind CSS v4 + Framer Motion + Lucide icons
- Design system: tokens for dark/light themes, ThemeProvider with localStorage persistence
- Core components: Button (5 variants), Card (4 variants), Input, Badge, ConfidenceBar, NotificationContainer
- Layout: Sidebar, Topbar (theme toggle + clock + avatar), CommandPalette (Cmd+K)
- LoginScreen: sign-in + register with react-hook-form + zod validation
- DashboardScreen: KPIs, recent meetings, pending tasks, recent insights (auto-refresh)
- LiveMeetingScreen: MediaRecorder audio, WebSocket live transcription, AI advice panel, audio level meter
- MeetingDetailScreen: tabbed view (transcript, summary, tasks, insights, emails, knowledge graph)
- MeetingOnboardingScreen: 4-step wizard (type → details → privacy → review) with confidential passphrase
- TasksScreen: kanban board with full CRUD via backend API
- InsightsScreen: org-wide insight list with type filter, meeting title, confidence bars
- SettingsScreen: profile, AI, privacy, integrations, audio, theme sections
- MeetingsListScreen: paginated list with loading/empty states
- API layer: typed wrappers for all backend endpoints (auth, meetings, tasks, insights, speakers, memory, knowledge, integrations, AI gateway)
- Zustand stores: authStore, notificationStore
- React Query with 30s stale time and auto-refresh
- Complete TypeScript interfaces matching backend Pydantic schemas including WsMessage types

### Added — Backend
- Memory API (`/memory`): list, semantic recall, create — org-scoped
- Live advisor (`ai/live_advisor.py`): real-time WebSocket advice
- Confidential meetings: AES-256 envelope encryption with 5-word passphrase
- Meeting unlock endpoint: `POST /meetings/{id}/unlock`
- Insights API: org-scoped with `meeting_title` join
- Tasks API: org-scoped CRUD with status/priority filters
- Speakers API: list, get, update name, delete

### Fixed
- LoginScreen: corrected `zodResolver` import (was `zod from '@hookform/resolvers/zod'`)
- LoginScreen: moved `Mic` import to top (was dangling at bottom)
- LiveMeetingScreen: WS URL corrected to `/ws/meetings/{id}/live`
- LiveMeetingScreen: message parsing aligned to backend format (`{type, text, speaker, start, end, is_final}`)
- LiveMeetingScreen: AI advice handling (`type: "advice"`) instead of `type: "insight"`
- API client: `meetingsApi.list` now accepts `MeetingListFilters` object matching backend query params
- Types: `Insight` now includes `meeting_title` field
- Types: `Task` no longer has `created_at` (not in backend `TaskOut`)

### Infrastructure
- Frontend Dockerfile: multi-stage Node build serving Vite preview
- docker-compose.yml: added `frontend` service on port 5173
- Dev mode bypass: app skips login in development → dashboard directly

---

## [1.1.0] — 2025

### Done
- Confidential meetings with envelope encryption (is_confidential, passphrase_hash, enc_salt, wrapped_dek_user, wrapped_dek_master)
- POST /meetings/{id}/unlock endpoint
- GET /meetings/{id}/insights redaction for confidential meetings
- Alembic migration 0003 + Supabase SQL for confidential fields
- MeetingMemory model + semantic recall API
- AI Live Advisor with real-time WebSocket advice broadcast
- Frontend: NewMeetingModal with confidential toggle + passphrase
- Frontend: UnlockModal for confidential meetings
- Frontend: LiveMeetingScreen with lock screen + advice panel
- Frontend: MeetingsScreen with confidential badges + company/department info
- Frontend: AI-generated icons via OpenAI gpt-image-1 (8 icons)
- Commercial presentation (presentazione.html — 10 slide)
- Demo user seeded in Supabase: riccardo.gaetti@gmail.com / admin
- passlib replaced with direct bcrypt (v5 compatibility)
- Redis event bus made optional (graceful degradation)
- Database URL password auto-encoding for special characters

---

## [1.0.0] — 2025

- Initial release with React Native / Expo frontend
- FastAPI backend with auth, meetings, speakers, tasks, insights, AI gateway, knowledge graph
- Dual Whisper transcription (OpenAI API + local)
- Speaker diarization with pyannote.audio + SpeechBrain embeddings
- Neo4j knowledge graph
- Celery workers for AI pipeline
- Bidirectional Supabase ↔ SQLite sync
- Multi-tenant org isolation with RLS
- Gmail OAuth2, Microsoft Graph, Slack integrations
- Prometheus + Grafana observability
