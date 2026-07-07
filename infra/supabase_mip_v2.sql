-- =============================================================================
-- MIP v2 — archival taxonomy + long-term memory
-- Run in Supabase SQL Editor (idempotent)
-- =============================================================================

-- ── meetings: company / department / person_in_charge / source ──────────────
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS company           VARCHAR(255);
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS department        VARCHAR(255);
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS person_in_charge  VARCHAR(255);
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS source            VARCHAR(20) DEFAULT 'unknown';

CREATE INDEX IF NOT EXISTS ix_meetings_company    ON meetings(company);
CREATE INDEX IF NOT EXISTS ix_meetings_department ON meetings(department);
CREATE INDEX IF NOT EXISTS ix_meetings_person     ON meetings(person_in_charge);
CREATE INDEX IF NOT EXISTS ix_meetings_source     ON meetings(source);

-- ── meeting_memory ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS meeting_memory (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id  UUID NOT NULL,
    meeting_id       UUID REFERENCES meetings(id) ON DELETE CASCADE,
    company          VARCHAR(255),
    department       VARCHAR(255),
    person_in_charge VARCHAR(255),
    memory_type      VARCHAR(50) DEFAULT 'summary',
    content          TEXT NOT NULL,
    embedding        vector(1536),
    importance       FLOAT DEFAULT 0.5,
    metadata         JSONB DEFAULT '{}',
    created_at       TIMESTAMPTZ DEFAULT now(),
    updated_at       TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_memory_org        ON meeting_memory(organization_id);
CREATE INDEX IF NOT EXISTS ix_memory_company    ON meeting_memory(company);
CREATE INDEX IF NOT EXISTS ix_memory_department ON meeting_memory(department);
CREATE INDEX IF NOT EXISTS ix_memory_person     ON meeting_memory(person_in_charge);
CREATE INDEX IF NOT EXISTS ix_memory_type       ON meeting_memory(memory_type);

-- Vector similarity index
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes WHERE indexname = 'meeting_memory_embedding_idx'
    ) THEN
        CREATE INDEX meeting_memory_embedding_idx ON meeting_memory
            USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
    END IF;
END $$;

-- updated_at trigger
CREATE OR REPLACE TRIGGER trg_meeting_memory_updated_at
    BEFORE UPDATE ON meeting_memory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- RLS
ALTER TABLE meeting_memory ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'meeting_memory' AND policyname = 'meeting_memory_org_iso'
    ) THEN
        CREATE POLICY meeting_memory_org_iso ON meeting_memory
            USING (organization_id = (SELECT organization_id FROM users WHERE id = auth.uid()));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'meeting_memory' AND policyname = 'meeting_memory_service'
    ) THEN
        CREATE POLICY meeting_memory_service ON meeting_memory
            TO service_role USING (true) WITH CHECK (true);
    END IF;
END $$;

-- ── confidential meeting (envelope encryption) ─────────────────────────────
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS is_confidential    BOOLEAN DEFAULT false;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS passphrase_hash    TEXT;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS enc_salt           TEXT;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS wrapped_dek_user   TEXT;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS wrapped_dek_master TEXT;

CREATE INDEX IF NOT EXISTS ix_meetings_confidential ON meetings(is_confidential);
