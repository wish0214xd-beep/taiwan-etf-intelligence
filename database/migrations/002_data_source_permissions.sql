ALTER TABLE data_sources
ADD COLUMN IF NOT EXISTS public_redistribution_approved
    BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE data_sources
ADD COLUMN IF NOT EXISTS authorization_confirmed_at
    TIMESTAMPTZ;

ALTER TABLE data_sources
ADD COLUMN IF NOT EXISTS authorization_notes
    TEXT;

COMMENT ON COLUMN data_sources.public_redistribution_approved
IS 'Whether public redistribution permission has been explicitly confirmed.';

COMMENT ON COLUMN data_sources.authorization_confirmed_at
IS 'Timestamp when redistribution permission was confirmed.';

COMMENT ON COLUMN data_sources.authorization_notes
IS 'Evidence and notes regarding data redistribution permission.';
