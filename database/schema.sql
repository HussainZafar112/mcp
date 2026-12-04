
BEGIN;

CREATE SCHEMA IF NOT EXISTS moroop;

CREATE TABLE IF NOT EXISTS moroop.jobs (
    shift_id text NOT NULL,
    id text NOT NULL,
    created_at timestamptz,
    payload jsonb,
    operations jsonb,
    state text,
    outcome text,
    termination_reason text,
    release_date timestamptz,
    start_time timestamptz,
    due_date timestamptz,
    finish_time timestamptz,
    PRIMARY KEY (shift_id, id)
);

CREATE TABLE IF NOT EXISTS moroop.operations (
    shift_id text NOT NULL,
    id text NOT NULL,
    created_at timestamptz,
    payload jsonb,
    priority bigint,
    job_id text,
    dependencies jsonb,
    state text,
    outcome text,
    termination_reason text,
    retry_count bigint,
    start_time timestamptz,
    finish_time timestamptz,
    PRIMARY KEY (shift_id, id),
    FOREIGN KEY (shift_id, job_id)
        REFERENCES moroop.jobs (shift_id, id)
);

CREATE TABLE IF NOT EXISTS moroop.dispatch_events (
    shift_id text NOT NULL,
    id text NOT NULL,
    created_at timestamptz,
    event_type text,
    operation_id text,
    changes jsonb,
    meta_data jsonb,
    PRIMARY KEY (shift_id, id)
);

CREATE TABLE IF NOT EXISTS moroop.robot_state_raw (
    shift_id text NOT NULL,
    id bigint NOT NULL,
    created_at timestamptz,
    operating_mode text,
    state text,
    stuck_reason text,
    pos_x double precision,
    pos_y double precision,
    pos_theta double precision,
    velocity_x double precision,
    velocity_y double precision,
    velocity_omega double precision,
    current_position_id bigint,
    navigating_to_position_id bigint,
    last_navigated_position_id bigint,
    next_goal_timestamp timestamptz,
    tl_charge_state bigint,
    tr_charge_state bigint,
    bl_charge_state bigint,
    br_charge_state bigint,
    is_robot_charging boolean,
    tl_charging boolean,
    tr_charging boolean,
    bl_charging boolean,
    br_charging boolean,
    robot_uptime double precision,
    diagnostics jsonb,
    PRIMARY KEY (shift_id, id)
);

CREATE TABLE IF NOT EXISTS moroop.robot_state_cleaned (
    shift_id text NOT NULL,
    id bigint NOT NULL,
    created_at timestamptz,
    operating_mode text,
    state text,
    stuck_reason text,
    pos_x double precision,
    pos_y double precision,
    pos_theta double precision,
    velocity_x double precision,
    velocity_y double precision,
    velocity_omega double precision,
    current_position_id bigint,
    navigating_to_position_id bigint,
    last_navigated_position_id bigint,
    next_goal_timestamp timestamptz,
    tl_charge_state bigint,
    tr_charge_state bigint,
    bl_charge_state bigint,
    br_charge_state bigint,
    is_robot_charging boolean,
    tl_charging boolean,
    tr_charging boolean,
    bl_charging boolean,
    br_charging boolean,
    robot_uptime double precision,
    diagnostics jsonb,
    PRIMARY KEY (shift_id, id)
);

CREATE TABLE IF NOT EXISTS moroop.kits (
    kit_id text NOT NULL,
    color text NOT NULL,
    size text NOT NULL,
    quantity bigint,
    PRIMARY KEY (kit_id, color, size)
);

CREATE TABLE IF NOT EXISTS moroop.qa (
    id text PRIMARY KEY,
    question_variants text[],
    answer_type text,
    answerable boolean,
    topic text,
    difficulty text,
    difficulty_components jsonb,
    gold_answer jsonb,
    nl_gold_answer text,
    flags text[],
    notes text,
    unanswerable_category text,
    expected_behavior text,
    expected_response text,
    unanswerable_reason text,
    trap_answer text
);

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

CREATE INDEX IF NOT EXISTS investigation_evidence_target_idx
    ON moroop.investigation_evidence (shift_id, entity_type, entity_id);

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

CREATE INDEX IF NOT EXISTS investigation_events_history_idx
    ON moroop.investigation_events (investigation_id, created_at, id);

CREATE INDEX IF NOT EXISTS operations_job_id_idx
    ON moroop.operations (shift_id, job_id);

CREATE INDEX IF NOT EXISTS dispatch_events_operation_id_idx
    ON moroop.dispatch_events (shift_id, operation_id);

CREATE INDEX IF NOT EXISTS dispatch_events_created_at_idx
    ON moroop.dispatch_events (shift_id, created_at);

CREATE INDEX IF NOT EXISTS robot_state_raw_created_at_idx
    ON moroop.robot_state_raw (shift_id, created_at);

CREATE INDEX IF NOT EXISTS robot_state_cleaned_created_at_idx
    ON moroop.robot_state_cleaned (shift_id, created_at);

COMMIT;
