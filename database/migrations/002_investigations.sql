BEGIN;

CREATE TABLE IF NOT EXISTS moroop.investigations (
    id bigserial PRIMARY KEY,
    title text NOT NULL CHECK (char_length(title) BETWEEN 5 AND 200),
    summary text NOT NULL CHECK (char_length(summary) BETWEEN 10 AND 2000),
    priority text NOT NULL CHECK (priority IN ('low','normal','high','critical')),
    status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','investigating','resolved','dismissed')),
    created_by text NOT NULL CHECK (char_length(created_by) BETWEEN 1 AND 100),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS moroop.investigation_evidence (
    investigation_id bigint NOT NULL REFERENCES moroop.investigations(id) ON DELETE CASCADE,
    shift_id text NOT NULL,
    entity_type text NOT NULL CHECK (entity_type IN ('job','operation','dispatch_event','robot_state_cleaned','robot_state_raw')),
    entity_id text NOT NULL,
    linked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (investigation_id, shift_id, entity_type, entity_id)
);
CREATE INDEX IF NOT EXISTS investigation_evidence_target_idx ON moroop.investigation_evidence (shift_id, entity_type, entity_id);

CREATE TABLE IF NOT EXISTS moroop.investigation_events (
    id bigserial PRIMARY KEY,
    investigation_id bigint NOT NULL REFERENCES moroop.investigations(id) ON DELETE CASCADE,
    event_type text NOT NULL CHECK (event_type IN ('opened','status_changed')),
    previous_status text,
    new_status text NOT NULL CHECK (new_status IN ('open','investigating','resolved','dismissed')),
    note text NOT NULL CHECK (char_length(note) BETWEEN 3 AND 2000),
    actor text NOT NULL CHECK (char_length(actor) BETWEEN 1 AND 100),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS investigation_events_history_idx ON moroop.investigation_events (investigation_id, created_at, id);

COMMIT;
