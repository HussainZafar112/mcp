CREATE TABLE IF NOT EXISTS moroop.assistant_annotations (
    id bigserial PRIMARY KEY,
    shift_id text NOT NULL,
    entity_type text NOT NULL CHECK (entity_type IN ('job', 'operation')),
    entity_id text NOT NULL,
    note text NOT NULL CHECK (char_length(note) BETWEEN 3 AND 1000),
    created_by text NOT NULL CHECK (char_length(created_by) BETWEEN 1 AND 100),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS assistant_annotations_entity_idx
    ON moroop.assistant_annotations (shift_id, entity_type, entity_id, created_at DESC);
