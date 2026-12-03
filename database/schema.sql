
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
