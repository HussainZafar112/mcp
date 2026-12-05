BEGIN;

-- Records kept by the web host, not by the MCP server's data model. They live
-- in their own schema so the MoRoOp dataset (schema moroop) stays separate.
-- Both tables are bounded by the code that writes them (row count and bytes),
-- so a public demo cannot grow the database without limit.
CREATE SCHEMA IF NOT EXISTS host;

-- One row per question asked through /api/ask and per direct /api/call.
CREATE TABLE IF NOT EXISTS host.history (
    id          bigserial PRIMARY KEY,
    created_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz NOT NULL DEFAULT now(),
    kind        text NOT NULL CHECK (kind IN ('ask','tool_call')),
    question    text CHECK (question IS NULL OR char_length(question) <= 2000),
    tool_name   text CHECK (tool_name IS NULL OR char_length(tool_name) <= 128),
    arguments   jsonb,
    status      text NOT NULL CHECK (status IN ('answered','partial','ok','approved','declined','refused','error')),
    answer      text,
    tool_calls  jsonb NOT NULL DEFAULT '[]'::jsonb,
    error       text,
    duration_ms integer CHECK (duration_ms IS NULL OR duration_ms >= 0),
    provider    text,
    model       text,
    CHECK ((kind = 'ask' AND question IS NOT NULL) OR (kind = 'tool_call' AND tool_name IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS history_created_at_idx ON host.history (created_at DESC, id DESC);

-- Every JSON-RPC message between the host's MCP client and the MCP server,
-- in both directions, in the order the server saw them.
CREATE TABLE IF NOT EXISTS host.protocol_messages (
    id         bigserial PRIMARY KEY,
    logged_at  timestamptz NOT NULL,
    direction  text NOT NULL CHECK (direction IN ('host → MCP server','MCP server → host')),
    method     text,
    rpc_id     text,
    size_bytes integer NOT NULL CHECK (size_bytes >= 0),
    truncated  boolean NOT NULL DEFAULT false,
    message    jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS protocol_messages_logged_at_idx ON host.protocol_messages (logged_at);

COMMIT;
