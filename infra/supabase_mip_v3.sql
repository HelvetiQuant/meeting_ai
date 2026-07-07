-- =============================================================================
-- MIP v3 — dashboard indexes, email body_text exposure, realtime emails
-- Run in Supabase SQL Editor (idempotent)
-- =============================================================================

-- ── Additional indexes for dashboard / list queries ──────────────────────────

-- Tasks: filter by org + status (dashboard "open tasks" query)
CREATE INDEX IF NOT EXISTS ix_tasks_org_status ON tasks(organization_id, status);

-- Tasks: filter by org + priority
CREATE INDEX IF NOT EXISTS ix_tasks_org_priority ON tasks(organization_id, priority);

-- Meeting insights: filter by insight_type across org (dashboard "insights" query)
CREATE INDEX IF NOT EXISTS ix_insights_org_type ON meeting_insights(meeting_id, insight_type);

-- Meetings: filter by status (dashboard recent meetings)
CREATE INDEX IF NOT EXISTS ix_meetings_status_created ON meetings(status, created_at DESC);

-- Meetings: filter by org + created_at (dashboard list)
CREATE INDEX IF NOT EXISTS ix_meetings_org_created ON meetings(organization_id, created_at DESC);

-- ── Full-text search on tasks description ────────────────────────────────────
CREATE INDEX IF NOT EXISTS ix_tasks_text_search
    ON tasks USING gin(to_tsvector('english', description));

-- ── Realtime: enable for emails table ────────────────────────────────────────
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_publication_tables
        WHERE pubname = 'supabase_realtime' AND tablename = 'emails'
    ) THEN
        ALTER PUBLICATION supabase_realtime ADD TABLE emails;
    END IF;
END $$;

-- ── Realtime: enable for meeting_memory ──────────────────────────────────────
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_publication_tables
        WHERE pubname = 'supabase_realtime' AND tablename = 'meeting_memory'
    ) THEN
        ALTER PUBLICATION supabase_realtime ADD TABLE meeting_memory;
    END IF;
END $$;

-- ── updated_at trigger for meeting_memory (if missing) ───────────────────────
CREATE OR REPLACE TRIGGER trg_meeting_memory_updated_at
    BEFORE UPDATE ON meeting_memory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ── Service role policy for meeting_memory (if missing) ──────────────────────
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE tablename = 'meeting_memory' AND policyname = 'meeting_memory_service'
    ) THEN
        CREATE POLICY meeting_memory_service ON meeting_memory
            TO service_role USING (true) WITH CHECK (true);
    END IF;
END $$;
