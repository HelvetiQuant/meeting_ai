-- Seed orgs (idempotent)
INSERT INTO organizations (id, name, slug, is_active)
VALUES
    ('00000000-0000-0000-0000-000000000001', 'Default', 'default', true),
    ('00000000-0000-0000-0000-000000000002', 'Natalia',  'natalia', true)
ON CONFLICT (id) DO NOTHING;

-- Realtime
ALTER PUBLICATION supabase_realtime ADD TABLE meetings;
ALTER PUBLICATION supabase_realtime ADD TABLE transcript_segments;
ALTER PUBLICATION supabase_realtime ADD TABLE tasks;
ALTER PUBLICATION supabase_realtime ADD TABLE meeting_insights;
