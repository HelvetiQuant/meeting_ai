-- =============================================================================
-- MIP — Meeting Intelligence Platform
-- Supabase Project Setup SQL
-- Run this in: Supabase Dashboard → SQL Editor → New Query
-- =============================================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- for text search on transcript

-- =============================================================================
-- TABLES
-- =============================================================================

-- organizations
CREATE TABLE IF NOT EXISTS organizations (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(255) NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,
    is_active   BOOLEAN DEFAULT true,
    metadata    JSONB DEFAULT '{}',
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);

-- users
CREATE TABLE IF NOT EXISTS users (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email             VARCHAR(255) UNIQUE NOT NULL,
    full_name         VARCHAR(255) NOT NULL,
    hashed_password   TEXT NOT NULL,
    role              VARCHAR(50) DEFAULT 'member',
    is_active         BOOLEAN DEFAULT true,
    is_verified       BOOLEAN DEFAULT false,
    organization_id   UUID REFERENCES organizations(id),
    metadata          JSONB DEFAULT '{}',
    created_at        TIMESTAMPTZ DEFAULT now(),
    updated_at        TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);
CREATE INDEX IF NOT EXISTS ix_users_org   ON users(organization_id);

-- speakers
CREATE TABLE IF NOT EXISTS speakers (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name              VARCHAR(255),
    voice_embedding   vector(192),
    organization_id   UUID,
    metadata          JSONB DEFAULT '{}',
    first_seen        TIMESTAMPTZ,
    last_seen         TIMESTAMPTZ,
    confidence_score  FLOAT DEFAULT 0.0,
    created_at        TIMESTAMPTZ DEFAULT now(),
    updated_at        TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_speakers_org ON speakers(organization_id);
CREATE INDEX IF NOT EXISTS speakers_embedding_idx
    ON speakers USING ivfflat (voice_embedding vector_cosine_ops)
    WITH (lists = 100);

-- meetings
CREATE TABLE IF NOT EXISTS meetings (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id  UUID NOT NULL,
    created_by       UUID NOT NULL,
    title            VARCHAR(512),
    type             VARCHAR(50) DEFAULT 'unknown',
    status           VARCHAR(50) DEFAULT 'created',
    start_time       TIMESTAMPTZ,
    end_time         TIMESTAMPTZ,
    audio_file_path  TEXT,
    duration_seconds FLOAT,
    language         VARCHAR(10) DEFAULT 'en',
    metadata         JSONB DEFAULT '{}',
    created_at       TIMESTAMPTZ DEFAULT now(),
    updated_at       TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_meetings_org    ON meetings(organization_id);
CREATE INDEX IF NOT EXISTS ix_meetings_status ON meetings(status);

-- speaker_meeting_map
CREATE TABLE IF NOT EXISTS speaker_meeting_map (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meeting_id       UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    speaker_id       UUID NOT NULL REFERENCES speakers(id) ON DELETE CASCADE,
    role_detected    VARCHAR(100),
    alias_in_meeting VARCHAR(255)
);
CREATE INDEX IF NOT EXISTS ix_smm_meeting ON speaker_meeting_map(meeting_id);

-- transcript_segments
CREATE TABLE IF NOT EXISTS transcript_segments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meeting_id      UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    speaker_id      UUID REFERENCES speakers(id),
    text            TEXT NOT NULL,
    timestamp_start FLOAT NOT NULL,
    timestamp_end   FLOAT NOT NULL,
    confidence      FLOAT DEFAULT 1.0,
    language        VARCHAR(10) DEFAULT 'en',
    embedding       vector(1536),
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ts_meeting_start
    ON transcript_segments(meeting_id, timestamp_start);
CREATE INDEX IF NOT EXISTS ix_ts_text_search
    ON transcript_segments USING gin(to_tsvector('english', text));

-- tasks
CREATE TABLE IF NOT EXISTS tasks (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meeting_id        UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    organization_id   UUID NOT NULL,
    description       TEXT NOT NULL,
    assignee_id       UUID,
    assignee_name     VARCHAR(255),
    due_date          TIMESTAMPTZ,
    priority          VARCHAR(20) DEFAULT 'medium',
    status            VARCHAR(50) DEFAULT 'pending',
    source_segment_id UUID,
    metadata          JSONB DEFAULT '{}',
    created_at        TIMESTAMPTZ DEFAULT now(),
    updated_at        TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_tasks_meeting ON tasks(meeting_id);
CREATE INDEX IF NOT EXISTS ix_tasks_org     ON tasks(organization_id);
CREATE INDEX IF NOT EXISTS ix_tasks_status  ON tasks(status);

-- emails
CREATE TABLE IF NOT EXISTS emails (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meeting_id      UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL,
    email_type      VARCHAR(50) NOT NULL,
    subject         VARCHAR(512) NOT NULL,
    body_html       TEXT NOT NULL,
    body_text       TEXT NOT NULL,
    to_addresses    JSONB DEFAULT '[]',
    cc_addresses    JSONB DEFAULT '[]',
    status          VARCHAR(50) DEFAULT 'draft',
    sent_at         TIMESTAMPTZ,
    external_id     VARCHAR(255),
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_emails_meeting ON emails(meeting_id);

-- meeting_insights
CREATE TABLE IF NOT EXISTS meeting_insights (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meeting_id   UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    insight_type VARCHAR(50) NOT NULL,
    data         JSONB DEFAULT '{}',
    model_used   VARCHAR(100),
    confidence   FLOAT DEFAULT 1.0,
    created_at   TIMESTAMPTZ DEFAULT now(),
    updated_at   TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_insights_meeting ON meeting_insights(meeting_id);
CREATE INDEX IF NOT EXISTS ix_insights_type    ON meeting_insights(insight_type);

-- domain_events (audit log)
CREATE TABLE IF NOT EXISTS domain_events (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type     VARCHAR(100) NOT NULL,
    aggregate_id   UUID NOT NULL,
    aggregate_type VARCHAR(100) NOT NULL,
    payload        JSONB DEFAULT '{}',
    metadata       JSONB DEFAULT '{}',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    version        INTEGER DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_events_type      ON domain_events(event_type);
CREATE INDEX IF NOT EXISTS ix_events_aggregate ON domain_events(aggregate_id);

-- =============================================================================
-- updated_at AUTO-TRIGGER
-- =============================================================================

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'organizations','users','speakers','meetings',
        'transcript_segments','tasks','emails','meeting_insights'
    ] LOOP
        EXECUTE format(
            'CREATE OR REPLACE TRIGGER trg_%s_updated_at
             BEFORE UPDATE ON %s
             FOR EACH ROW EXECUTE FUNCTION update_updated_at()',
            t, t
        );
    END LOOP;
END;
$$;

-- =============================================================================
-- ROW LEVEL SECURITY — org isolation
-- =============================================================================

ALTER TABLE meetings          ENABLE ROW LEVEL SECURITY;
ALTER TABLE transcript_segments ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks              ENABLE ROW LEVEL SECURITY;
ALTER TABLE emails             ENABLE ROW LEVEL SECURITY;
ALTER TABLE meeting_insights   ENABLE ROW LEVEL SECURITY;
ALTER TABLE speakers           ENABLE ROW LEVEL SECURITY;

-- Org isolation policy (Supabase auth.uid() based)
CREATE POLICY meetings_org_iso ON meetings
    USING (organization_id = (
        SELECT organization_id FROM users WHERE id = auth.uid()
    ));

CREATE POLICY transcript_org_iso ON transcript_segments
    USING (meeting_id IN (
        SELECT id FROM meetings
        WHERE organization_id = (SELECT organization_id FROM users WHERE id = auth.uid())
    ));

CREATE POLICY tasks_org_iso ON tasks
    USING (organization_id = (
        SELECT organization_id FROM users WHERE id = auth.uid()
    ));

CREATE POLICY emails_org_iso ON emails
    USING (organization_id = (
        SELECT organization_id FROM users WHERE id = auth.uid()
    ));

CREATE POLICY insights_org_iso ON meeting_insights
    USING (meeting_id IN (
        SELECT id FROM meetings
        WHERE organization_id = (SELECT organization_id FROM users WHERE id = auth.uid())
    ));

CREATE POLICY speakers_org_iso ON speakers
    USING (organization_id = (
        SELECT organization_id FROM users WHERE id = auth.uid()
    ));

-- Service role bypasses RLS (for backend service key)
CREATE POLICY meetings_service ON meetings
    TO service_role USING (true) WITH CHECK (true);
CREATE POLICY transcript_service ON transcript_segments
    TO service_role USING (true) WITH CHECK (true);
CREATE POLICY tasks_service ON tasks
    TO service_role USING (true) WITH CHECK (true);
CREATE POLICY emails_service ON emails
    TO service_role USING (true) WITH CHECK (true);
CREATE POLICY insights_service ON meeting_insights
    TO service_role USING (true) WITH CHECK (true);
CREATE POLICY speakers_service ON speakers
    TO service_role USING (true) WITH CHECK (true);

-- =============================================================================
-- STORAGE BUCKET (audio recordings)
-- =============================================================================

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'mip-audio',
    'mip-audio',
    false,
    524288000,  -- 500 MB
    ARRAY['audio/mpeg','audio/mp4','audio/wav','audio/webm','audio/ogg','audio/m4a','video/mp4']
)
ON CONFLICT (id) DO NOTHING;

-- Storage RLS
CREATE POLICY audio_upload ON storage.objects FOR INSERT
    TO authenticated
    WITH CHECK (bucket_id = 'mip-audio');

CREATE POLICY audio_read ON storage.objects FOR SELECT
    TO authenticated
    USING (bucket_id = 'mip-audio');

CREATE POLICY audio_service ON storage.objects
    TO service_role USING (true) WITH CHECK (true);

-- =============================================================================
-- SEED ORGANIZATIONS
-- =============================================================================

INSERT INTO organizations (id, name, slug, is_active)
VALUES
    ('00000000-0000-0000-0000-000000000001', 'Default', 'default', true),
    ('00000000-0000-0000-0000-000000000002', 'Natalia',  'natalia', true)
ON CONFLICT (id) DO NOTHING;

-- =============================================================================
-- REALTIME — enable for live updates
-- =============================================================================

ALTER PUBLICATION supabase_realtime ADD TABLE meetings;
ALTER PUBLICATION supabase_realtime ADD TABLE transcript_segments;
ALTER PUBLICATION supabase_realtime ADD TABLE tasks;
ALTER PUBLICATION supabase_realtime ADD TABLE meeting_insights;
