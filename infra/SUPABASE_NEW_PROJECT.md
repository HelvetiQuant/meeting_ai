# Setup Nuovo Progetto Supabase per MIP

## ⚠️ Progetto separato da Natalia AI
MIP usa un progetto Supabase **completamente nuovo** — stesso account, DB diverso.

---

## Step 1 — Crea il progetto su Supabase

1. Vai su https://supabase.com/dashboard
2. Clicca **New project**
3. Impostazioni:
   - **Name**: `meeting-intelligence-platform`
   - **Database password**: scegli una password forte (salvala!)
   - **Region**: `eu-central-1` (Frankfurt, stesso di Natalia per latenza bassa)
   - **Pricing plan**: Free tier o Pro
4. Clicca **Create new project** e attendi ~2 minuti

---

## Step 2 — Esegui il setup SQL

1. Vai su **SQL Editor** nel sidebar
2. Clicca **New query**
3. Copia e incolla tutto il contenuto di `infra/supabase_mip_setup.sql`
4. Clicca **Run** (▶)
5. Verifica che non ci siano errori (le estensioni `vector` e `uuid-ossp` sono pre-installate su Supabase)

---

## Step 3 — Raccogli le chiavi

Vai su **Project Settings → API**:

| Campo | Dove trovarlo |
|---|---|
| `SUPABASE_URL` | Project URL (es. `https://xxxx.supabase.co`) |
| `SUPABASE_ANON_KEY` | `anon` `public` key |
| `SUPABASE_SERVICE_ROLE_KEY` | `service_role` key (⚠️ tenere segreto) |

Vai su **Project Settings → Database**:

| Campo | Valore |
|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres` |
| `DATABASE_SYNC_URL` | `postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres` |

> Per IPv4 usa il **Connection Pooler** (Shared):
> `postgresql://postgres.[REF]:[PASSWORD]@aws-0-eu-central-1.pooler.supabase.com:5432/postgres`

---

## Step 4 — Aggiorna backend/.env

Sostituisci le chiavi Supabase nel file `backend/.env` con quelle del nuovo progetto:

```env
SUPABASE_URL=https://NUOVO_REF.supabase.co
SUPABASE_ANON_KEY=sb_publishable_...
SUPABASE_SERVICE_ROLE_KEY=sb_secret_...
DATABASE_URL=postgresql+asyncpg://postgres:[PASSWORD]@db.NUOVO_REF.supabase.co:5432/postgres
DATABASE_SYNC_URL=postgresql://postgres:[PASSWORD]@db.NUOVO_REF.supabase.co:5432/postgres
```

---

## Step 5 — Abilita Realtime (opzionale, già nel SQL)

Se non è già abilitato:
1. Vai su **Database → Replication**
2. Abilita per: `meetings`, `transcript_segments`, `tasks`, `meeting_insights`

---

## Step 6 — Verifica

```bash
cd backend
python -c "
from mip.core.config import settings
print('URL:', settings.SUPABASE_URL)
print('Mode:', settings.DB_MODE)
"

# Test connessione
python -c "
import asyncio
from mip.core.database import get_db
print('DB connection OK')
"
```

---

## Struttura finale

```
Supabase progetto: natalia_ai_9agent_optimized  ← Natalia AI (invariato)
Supabase progetto: meeting-intelligence-platform ← MIP (nuovo, separato)
```

Nessuna tabella condivisa. Nessun conflitto.
