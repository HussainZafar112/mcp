// Small helpers shared by the host UI. No AI is involved in anything here:
// summaries are read straight from the MCP tool results.

export const WRITE_TOOLS = new Set(['open_investigation', 'update_investigation']);
export const SAMPLE_SHIFT = '2026_07_27_evening';
export const pretty = (value) => JSON.stringify(value, null, 2);

export async function api(path, body) {
  const response = await fetch(path, body === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  let data = null;
  try { data = await response.json(); } catch { /* empty or non-JSON body */ }
  if (!response.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail
      : Array.isArray(data?.detail) ? data.detail.map((item) => item.msg).join(' ')
      : `Host returned ${response.status}`;
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return data;
}

export function toolSchema(tool) { return tool?.inputSchema ?? tool?.input_schema ?? {}; }

export function isReadOnly(tool) {
  const annotations = tool?.annotations ?? {};
  return Boolean(annotations.readOnlyHint ?? annotations.read_only_hint ?? !WRITE_TOOLS.has(tool?.name));
}

/** Resolve a property schema, following one local $ref and unwrapping anyOf-with-null. */
export function fieldSchema(schema, field) {
  let resolved = field ?? {};
  if (resolved.anyOf) {
    const nonNull = resolved.anyOf.filter((option) => option.type !== 'null');
    if (nonNull.length === 1) resolved = { ...resolved, ...nonNull[0], nullable: true };
  }
  if (resolved.$ref) {
    const name = resolved.$ref.split('/').pop();
    resolved = { ...(schema.$defs?.[name] ?? {}), ...resolved };
  }
  return resolved;
}

/** Text of a tool result when it is not structured (for refusals and errors). */
export function resultText(result) {
  return (result?.content ?? []).filter((part) => part?.type === 'text').map((part) => part.text).join(' ').trim();
}

export function structured(result) {
  if (result?.structuredContent) return result.structuredContent;
  try { return JSON.parse(resultText(result)); } catch { return null; }
}

/** One factual line describing what a tool returned. */
export function summarizeResult(result) {
  if (!result) return 'No result';
  if (result.isError) return `Refused: ${resultText(result) || 'the server returned an error'}`;
  const data = structured(result);
  if (!data || typeof data !== 'object') return 'Returned a result';
  if (data.page && Array.isArray(data.items)) {
    const { total } = data.page;
    return total === 0 ? 'No matching records' : `Returned ${data.items.length} of ${total} matching record${total === 1 ? '' : 's'}`;
  }
  if (data.record_counts) {
    return Object.entries(data.record_counts).slice(0, 4).map(([key, value]) => `${key.replaceAll('_', ' ')} ${value}`).join(' · ');
  }
  if (Array.isArray(data.shifts)) return `${data.shifts.length} shift${data.shifts.length === 1 ? '' : 's'}`;
  if (data.investigation?.id) return `Investigation #${data.investigation.id} · ${data.investigation.status}`;
  if (data.job) return `Job ${data.job.outcome ?? data.job.state ?? ''} · ${(data.operations ?? []).length} operations`.trim();
  return `Returned ${Object.keys(data).length} field${Object.keys(data).length === 1 ? '' : 's'}`;
}

export function initialArguments(tool) {
  const schema = toolSchema(tool);
  const values = {};
  for (const [name, raw] of Object.entries(schema.properties ?? {})) {
    const field = fieldSchema(schema, raw);
    if (field.default !== undefined && field.default !== null) values[name] = field.default;
    else if ((schema.required ?? []).includes(name)) {
      if (name === 'shift_id') values[name] = SAMPLE_SHIFT;
      else if (field.enum?.length) values[name] = field.enum[0];
      else if (field.type === 'array') values[name] = [];
      else if (field.type === 'integer' || field.type === 'number') values[name] = field.minimum ?? 1;
      else values[name] = '';
    }
  }
  return values;
}

export function formatTime(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  const sameDay = date.toDateString() === new Date().toDateString();
  return sameDay ? date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false })
    : date.toLocaleDateString([], { day: 'numeric', month: 'short' });
}

export function logTime(iso) {
  const date = new Date(iso);
  return `${date.toLocaleTimeString([], { hour12: false })}.${String(date.getMilliseconds()).padStart(3, '0')}`;
}

/** Render **bold** and `code` from a model answer without injecting HTML. */
export function inlineMarkdown(text) {
  return String(text ?? '').split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) return { key: index, kind: 'b', text: part.slice(2, -2) };
    if (part.startsWith('`') && part.endsWith('`')) return { key: index, kind: 'code', text: part.slice(1, -1) };
    return { key: index, kind: 'text', text: part };
  });
}

export const STATUS_LABEL = {
  answered: 'Answered', partial: 'Partial', ok: 'OK', approved: 'Approved',
  declined: 'Declined', refused: 'Refused', error: 'Error',
};

// Plain-language guide to the tools, for people. The descriptions in
// tools/list are written for the AI model and stay unchanged on the server.
export const TOOL_GROUPS = ['Shifts', 'Jobs and operations', 'Robot and dispatcher', 'Kits', 'Investigations'];

export const TOOL_GUIDE = {
  list_shifts: { group: 'Shifts', plain: 'Lists every shift in the data, with how many records it has and the time of its first and last record.' },
  get_shift_summary: { group: 'Shifts', plain: 'Headline numbers for one shift: how many jobs and operations succeeded or failed, dispatcher messages by type, and why the robot got stuck.' },
  compare_shifts: { group: 'Shifts', plain: 'Puts the headline numbers of two to four shifts side by side.' },
  search_jobs: { group: 'Jobs and operations', plain: 'Finds jobs, the pieces of work the robot was given. Filter by shift, success or failure, kit, due time or whether it finished late.' },
  search_operations: { group: 'Jobs and operations', plain: 'Finds operations, the smaller steps a job is split into. Filter by job, result, retries or time.' },
  get_job_evidence: { group: 'Jobs and operations', plain: 'Everything recorded for one job: the job, its operations, and the dispatcher messages about those operations.' },
  search_dispatch_events: { group: 'Robot and dispatcher', plain: 'Finds messages from the dispatcher, the system that hands work to the robot, such as when it refused to start an operation.' },
  search_robot_states: { group: 'Robot and dispatcher', plain: "Finds the robot's own status reports: where it was going, whether it was stuck and why, battery levels and charging." },
  search_kits: { group: 'Kits', plain: 'Looks up kit stock: which kits exist, their colour and size, and how many are in stock.' },
  get_kit_job_references: { group: 'Kits', plain: 'Shows which jobs mention a kit, next to that kit’s stock rows. It does not prove the kit was used.' },
  search_investigations: { group: 'Investigations', plain: 'Lists the investigations people have opened, with their evidence and every status change.' },
  open_investigation: { group: 'Investigations', plain: 'Opens an investigation to follow up a problem, linked to real records as evidence. Asks for your approval before saving.' },
  update_investigation: { group: 'Investigations', plain: 'Moves an investigation to a new status, such as from open to investigating, with a note. Asks for your approval before saving.' },
};

/** The tool's title without the "(asks for approval)" note; the UI marks that itself. */
export function toolTitle(tool) {
  return (tool?.title ?? tool?.name ?? '').replace(/\s*\(asks for approval\)\s*$/i, '');
}

export function toolGuide(tool) {
  return TOOL_GUIDE[tool?.name] ?? { group: 'Other', plain: tool?.title ?? tool?.description ?? '' };
}

/** Pair JSON-RPC requests with their responses so each exchange is one row. */
export function pairMessages(messages) {
  const exchanges = [];
  const open = new Map();
  for (const entry of messages) {
    const message = entry.message ?? {};
    const out = entry.direction === 'host → MCP server';
    const method = message.method ?? entry.method;
    const id = entry.rpc_id;
    if (method && id != null) {
      const exchange = { key: entry.id, request: entry, response: null, method, out };
      open.set(`${out ? 'host' : 'server'}:${id}`, exchange);
      exchanges.push(exchange);
      continue;
    }
    const waiting = id != null ? open.get(`${out ? 'server' : 'host'}:${id}`) : undefined;
    if (waiting) {
      waiting.response = entry;
      open.delete(`${out ? 'server' : 'host'}:${id}`);
    } else {
      exchanges.push({ key: entry.id, request: entry, response: null, method: method ?? 'response', out, lone: true });
    }
  }
  return exchanges;
}

export function exchangeName(exchange) {
  const params = exchange.request.message?.params ?? {};
  if (exchange.method === 'tools/call') return params.name ?? 'tools/call';
  if (exchange.method === 'elicitation/create') return 'approval request';
  return exchange.method;
}

export function exchangeOutcome(exchange) {
  if (exchange.lone) return exchange.method === 'response' ? 'reply' : 'notice';
  const reply = exchange.response?.message;
  if (!exchange.response) return 'waiting';
  if (reply?.error) return 'error';
  if (reply?.result?.isError) return 'refused';
  if (exchange.method === 'elicitation/create') return reply?.result?.action ?? 'answered';
  return 'ok';
}
