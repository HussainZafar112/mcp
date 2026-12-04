BEGIN;

-- Ensure investigation status changes remain auditable. These ALTERs also
-- upgrade databases that briefly used the previous open-only schema.
ALTER TABLE moroop.investigations
    DROP CONSTRAINT IF EXISTS investigations_status_open_only,
    DROP CONSTRAINT IF EXISTS investigations_status_check,
    ADD CONSTRAINT investigations_status_check
        CHECK (status IN ('open','investigating','resolved','dismissed')),
    ADD COLUMN IF NOT EXISTS updated_at timestamptz;
UPDATE moroop.investigations SET updated_at=created_at WHERE updated_at IS NULL;
ALTER TABLE moroop.investigations
    ALTER COLUMN updated_at SET DEFAULT now(),
    ALTER COLUMN updated_at SET NOT NULL;

ALTER TABLE moroop.investigation_events
    DROP CONSTRAINT IF EXISTS investigation_events_opened_only,
    DROP CONSTRAINT IF EXISTS investigation_events_event_type_check,
    DROP CONSTRAINT IF EXISTS investigation_events_new_status_check,
    ADD COLUMN IF NOT EXISTS previous_status text,
    ADD COLUMN IF NOT EXISTS new_status text;
UPDATE moroop.investigation_events
SET new_status='open'
WHERE new_status IS NULL AND event_type='opened';
ALTER TABLE moroop.investigation_events
    ALTER COLUMN new_status SET NOT NULL,
    ADD CONSTRAINT investigation_events_event_type_check
        CHECK (event_type IN ('opened','status_changed')),
    ADD CONSTRAINT investigation_events_new_status_check
        CHECK (new_status IN ('open','investigating','resolved','dismissed'));

COMMIT;
