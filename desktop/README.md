# Meeting Intelligence — Windows Desktop

App desktop Electron + React + Vite per MIP, con animazioni Framer Motion e avatar AI animato ("Aria").

## Stack
- **Electron 31** — shell desktop Windows, title bar custom frameless
- **React 18 + Vite 5** — UI veloce con HMR
- **Framer Motion** — transizioni di pagina, micro-interazioni, avatar animato
- **TailwindCSS** — styling dark glassmorphism
- **Zustand** — auth state persistito
- **React Query** — data fetching verso il backend FastAPI

## Avatar "Aria"
Componente `src/components/Avatar.tsx` con 4 stati animati:
- `idle` — respiro lento + blink
- `listening` — anelli pulsanti rapidi (durante la registrazione)
- `thinking` — punti orbitanti (durante l'elaborazione AI)
- `speaking` — waveform animata (quando arriva una trascrizione)

## Sviluppo

```bash
cd desktop
npm install
cp .env.example .env   # punta a http://localhost:8000
npm run dev            # avvia Vite + Electron con HMR
```

> Richiede il backend MIP attivo su `http://localhost:8000`
> (`cd backend && uvicorn mip.app:app --reload`).

## Build .exe Windows

```bash
npm run build:win
```

Output in `release/` — installer NSIS (`Meeting Intelligence Setup x.x.x.exe`)
con shortcut su desktop e menu Start.

## Struttura

```
desktop/
├── electron/
│   ├── main.ts        # processo main, finestra frameless, IPC window controls
│   └── preload.ts     # bridge sicuro (contextBridge)
├── src/
│   ├── api/           # client axios + endpoint tipizzati
│   ├── store/         # auth store (zustand + persist)
│   ├── components/
│   │   ├── Avatar.tsx     # avatar AI animato
│   │   ├── Sidebar.tsx    # nav con indicatore animato
│   │   └── TitleBar.tsx   # title bar custom
│   ├── screens/
│   │   ├── LoginScreen.tsx
│   │   ├── MeetingsScreen.tsx
│   │   ├── LiveMeetingScreen.tsx  # registrazione + WS live + avatar reattivo
│   │   ├── TasksScreen.tsx
│   │   └── InsightsScreen.tsx
│   ├── App.tsx        # router + transizioni di pagina
│   └── main.tsx       # entry + QueryClient
├── vite.config.ts
└── package.json       # include config electron-builder
```
