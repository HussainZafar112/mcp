import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

const sampleShift = '2026_07_27_evening';
const LOCAL_HISTORY_KEY = 'northgate-moroop-assistant-history-v1';
const pretty = (value) => JSON.stringify(value, null, 2);

function toolSchema(tool) { return tool?.inputSchema ?? tool?.input_schema ?? {}; }

function initialArguments(tool) {
  const schema = toolSchema(tool);
  const properties = schema.properties ?? {};
  const required = new Set(schema.required ?? []);
  const values = {};
  for (const [name, field] of Object.entries(properties)) {
    if (field.default !== undefined) values[name] = field.default;
    else if (!required.has(name)) continue;
    else if (field.enum?.length) values[name] = field.enum[0];
    else if (name === 'shift_id') values[name] = sampleShift;
    else if (field.type === 'integer') values[name] = field.minimum ?? 1;
    else if (field.type === 'boolean') values[name] = false;
    else if (field.type === 'array') values[name] = [];
    else if (field.type === 'object') values[name] = {};
    else values[name] = '';
  }
  if ('limit' in properties && values.limit === undefined) values.limit = 25;
  return values;
}

function validateToolArguments(tool, values) {
  const schema = toolSchema(tool);
  const errors = {};
  for (const name of schema.required ?? []) {
    const value = values[name];
    if (value === undefined || value === null || value === '' || (Array.isArray(value) && !value.length)) errors[name] = `${name.replaceAll('_', ' ')} is required.`;
  }
  for (const [name, field] of Object.entries(schema.properties ?? {})) {
    const value = values[name];
    if (value == null) continue;
    if (typeof value === 'string') {
      if (field.minLength && value.trim().length < field.minLength) errors[name] = `Enter at least ${field.minLength} characters.`;
      else if (field.maxLength && value.length > field.maxLength) errors[name] = `Use no more than ${field.maxLength} characters.`;
      else if (field.enum && !field.enum.includes(value)) errors[name] = 'Choose one of the listed values.';
    }
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) errors[name] = 'Enter a valid number.';
      else if (field.minimum != null && value < field.minimum) errors[name] = `Must be at least ${field.minimum}.`;
      else if (field.maximum != null && value > field.maximum) errors[name] = `Must be no more than ${field.maximum}.`;
    }
    if (Array.isArray(value)) {
      if (field.minItems != null && value.length < field.minItems) errors[name] = `Add at least ${field.minItems} ${name === 'evidence' ? 'evidence link' : 'item'}${field.minItems === 1 ? '' : 's'}.`;
      else if (field.maxItems != null && value.length > field.maxItems) errors[name] = `Use no more than ${field.maxItems} items.`;
      if (name === 'evidence') value.forEach((item, index) => {
        for (const required of field.items?.$ref ? ['shift_id', 'entity_type', 'entity_id'] : []) {
          if (!String(item?.[required] ?? '').trim()) errors[`${name}.${index}.${required}`] = 'This evidence field is required.';
        }
      });
    }
  }
  return errors;
}

function readLocalHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(LOCAL_HISTORY_KEY) || '[]');
    const answered = Array.isArray(saved) ? saved.filter((item) => item?.status === 'success' && typeof item.answer === 'string' && item.answer.trim()) : [];
    if (JSON.stringify(saved) !== JSON.stringify(answered)) localStorage.setItem(LOCAL_HISTORY_KEY, JSON.stringify(answered));
    return answered;
  }
  catch { return []; }
}

function protocolLabel(message = {}) {
  if (message.method === 'tools/call') return `tools/call · ${message.params?.name || 'unknown tool'}`;
  if (message.method) return message.method;
  if (message.error) return `error · ${message.error.message || 'JSON-RPC error'}`;
  if (message.result) return `response · id ${message.id ?? '—'}`;
  return 'protocol message';
}

function App() {
  const [page, setPage] = useState('workbench');
  const [tools, setTools] = useState([]);
  const [selectedName, setSelectedName] = useState('');
  const [question, setQuestion] = useState('');
  const [submittedQuestion, setSubmittedQuestion] = useState('');
  const [argumentsText, setArgumentsText] = useState('{}');
  const [answer, setAnswer] = useState(null);
  const [logs, setLogs] = useState([]);
  const [history, setHistory] = useState([]);
  const [historyNotice, setHistoryNotice] = useState('');
  const historyApiAvailable = useRef(false);
  const [connection, setConnection] = useState('connecting');
  const [mode, setMode] = useState('ai');
  const [aiStatus, setAiStatus] = useState({ configured: false, model: '' });
  const [investigationActor, setInvestigationActor] = useState('northgate-mcp');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [connectionError, setConnectionError] = useState('');
  const [expandedHistory, setExpandedHistory] = useState(null);
  const [search, setSearch] = useState('');
  const [showAllLogs, setShowAllLogs] = useState(false);

  const selectedTool = useMemo(() => tools.find((tool) => tool.name === selectedName), [tools, selectedName]);
  const refreshLogs = useCallback(async () => {
    try {
      const response = await fetch('/api/logs?limit=120');
      if (response.ok) setLogs((await response.json()).messages ?? []);
    } catch { /* API health is displayed separately. */ }
  }, []);
  const refreshHistory = useCallback(async () => {
    try {
      const response = await fetch('/api/history?limit=100');
      const local = readLocalHistory();
      if (response.ok) {
        historyApiAvailable.current = true;
        const serverCalls = (await response.json()).calls ?? [];
        setHistory([...local, ...serverCalls].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 200));
        setHistoryNotice(local.length ? 'Some earlier requests were saved in this browser before server-side history was available.' : '');
      } else {
        historyApiAvailable.current = false;
        setHistory(local);
        setHistoryNotice('This running host does not provide server history yet. New assistant requests will be saved in this browser; restart FastAPI to enable SQLite history.');
      }
    } catch {
      historyApiAvailable.current = false;
      setHistory(readLocalHistory());
      setHistoryNotice('The history service is unreachable. New assistant requests will be saved in this browser.');
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function loadHost() {
      try {
        const [toolResponse, aiResponse, actorResponse] = await Promise.all([fetch('/api/tools'), fetch('/api/ai/status'), fetch('/api/investigation-policy')]);
        if (!toolResponse.ok) throw new Error(`Host returned ${toolResponse.status}`);
        const data = await toolResponse.json();
        if (!active) return;
        setTools(data.tools ?? []);
        setSelectedName((current) => current || data.tools?.find((tool) => tool.name === 'get_shift_summary')?.name || data.tools?.[0]?.name || '');
        setConnection('connected');
        setConnectionError('');
        if (aiResponse.ok) setAiStatus(await aiResponse.json());
        if (actorResponse.ok) setInvestigationActor((await actorResponse.json()).actor || 'northgate-mcp');
      } catch (reason) {
        if (active) { setConnection('disconnected'); setConnectionError(reason.message || 'Could not reach FastAPI.'); }
      }
    }
    loadHost();
    refreshHistory();
    if (page === 'workbench') refreshLogs();
    const pollVisibleLogs = () => {
      if (document.visibilityState === 'visible' && page === 'workbench') refreshLogs();
    };
    const logTimer = page === 'workbench' ? window.setInterval(pollVisibleLogs, 3000) : null;
    document.addEventListener('visibilitychange', pollVisibleLogs);
    return () => {
      active = false;
      if (logTimer !== null) window.clearInterval(logTimer);
      document.removeEventListener('visibilitychange', pollVisibleLogs);
    };
  }, [page, refreshHistory, refreshLogs]);

  useEffect(() => {
    if (selectedTool) setArgumentsText(pretty(initialArguments(selectedTool)));
  }, [selectedName]);

  async function submit(event) {
    event.preventDefault();
    setError(''); setAnswer(null);
    const submittedQuestionText = mode === 'ai' ? question.trim() : '';
    if (mode === 'ai' && !submittedQuestionText) { setError('Enter a question.'); return; }
    let args = {};
    let userApproved = false;
    if (mode === 'manual') {
      try {
        args = JSON.parse(argumentsText);
        if (!args || Array.isArray(args) || typeof args !== 'object') throw new Error('Arguments must be a JSON object.');
      } catch (reason) { setError(`Arguments JSON is invalid: ${reason.message}`); return; }
      const validation = validateToolArguments(selectedTool, args);
      if (Object.keys(validation).length) { setError(Object.entries(validation).map(([field, message]) => `${field}: ${message}`).join(' ')); return; }
      if (selectedName === 'open_investigation') {
        const confirmed = window.confirm(`Open this operational investigation in PostgreSQL? This does not control a robot.\n\nTitle: ${args.title || ''}\nPriority: ${args.priority || ''}\nSummary:\n${args.summary || ''}\n\nEvidence links:\n${pretty(args.evidence || [])}\n\nActor label: ${investigationActor}`);
        if (!confirmed) return;
        userApproved = true;
      } else if (selectedName === 'update_investigation') {
        const confirmed = window.confirm(`Update this investigation?\n\nID: ${args.investigation_id || ''}\nTitle: ${args.expected_title || ''}\nCurrent status: ${args.expected_status || '(search the investigation first)'}\nRequested status: ${args.status || ''}\nReason:\n${args.note || ''}\n\nActor label: ${investigationActor}`);
        if (!confirmed) return;
        userApproved = true;
      }
    }
    setSubmittedQuestion(submittedQuestionText);
    setQuestion('');
    const callStarted = Date.now();
    const saveBrowserHistory = (record) => {
      if (mode !== 'ai' || historyApiAvailable.current) return;
      const entry = {
        id: `browser-${callStarted}`,
        created_at: new Date(callStarted).toISOString(),
        question: submittedQuestionText,
        provider: aiStatus.provider || 'openrouter',
        model: aiStatus.model || 'unknown',
        status: record.status,
        answer: record.answer || null,
        tool_calls: record.tool_calls || [],
        error: record.error || null,
        duration_ms: Date.now() - callStarted,
      };
      try {
        const records = [entry, ...readLocalHistory()].slice(0, 100);
        localStorage.setItem(LOCAL_HISTORY_KEY, JSON.stringify(records));
      } catch { /* Keep the current result visible even if browser storage is full. */ }
      setHistory((current) => [entry, ...current.filter((item) => item.id !== entry.id)].sort((a, b) => b.created_at.localeCompare(a.created_at)));
    };
    setBusy(true);
    try {
      const response = await fetch(mode === 'ai' ? '/api/ask' : '/api/call', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(mode === 'ai' ? { question: submittedQuestionText } : { tool_name: selectedName, arguments: args, user_approved: userApproved }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || `Host returned ${response.status}`);
      setAnswer(data);
      saveBrowserHistory({ status: data.incomplete ? 'partial' : 'success', answer: mode === 'ai' ? data.answer : null, tool_calls: data.tool_calls });
      await Promise.all([refreshLogs(), refreshHistory()]);
    } catch (reason) {
      setError(reason.message || 'Tool call failed.');
      saveBrowserHistory({ status: 'error', error: reason.message || 'Assistant request failed.' });
      await refreshHistory();
    } finally { setBusy(false); }
  }

  const filteredHistory = history.filter((call) => `${call.question} ${call.answer ?? ''} ${call.model}`.toLowerCase().includes(search.toLowerCase()));
  const toolCount = tools.length;
  const usesClaudeCode = aiStatus.provider === 'claude_code';
  const assistantUnavailableLabel = usesClaudeCode ? 'Claude Code relay not configured' : 'AI key not configured';
  const assistantHelp = aiStatus.configured
    ? 'AI can search operational records but cannot change them. Use Manual tool call to open or update an investigation.'
    : 'Configure the selected model provider key in the host environment (Render Environment Variables when deployed), then restart or redeploy the service.';

  const insertInvestigationExample = () => {
    setArgumentsText(pretty({
      title: 'Investigate failed job on 27 July 2026',
      summary: 'Review the failed job and its linked operational records for the evening shift.',
      priority: 'normal',
      evidence: [{ shift_id: sampleShift, entity_type: 'job', entity_id: '1f686cec-b37a-4ce0-b833-bfa9bf558291' }],
    }));
    setError('');
  };

  return (
    <div className="app-frame">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">N</div><div><strong>Northgate</strong><small>ROBOTICS · DATA HOST</small></div></div>
        <p className="nav-label">WORKSPACE</p>
        <nav className="side-nav" aria-label="Main navigation">
          <button className={page === 'workbench' ? 'active' : ''} onClick={() => setPage('workbench')}><span className="nav-icon">⌂</span>Workbench</button>
          <button className={page === 'history' ? 'active' : ''} onClick={() => setPage('history')}><span className="nav-icon">◷</span>Call history<span className="nav-count">{history.length}</span></button>
        </nav>
        <div className="sidebar-bottom">
          <div className={`status-card ${connection}`}><span className="status-dot"/><div><strong>{connection === 'connected' ? 'MCP connected' : connection === 'connecting' ? 'Connecting…' : 'Host unavailable'}</strong><small>Streamable HTTP · 127.0.0.1</small></div></div>
          <div className="sidebar-foot"><span>MoRoOp operations data</span><span>Local development host</span></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar"><div><span className="crumb">NORTHGATE /</span><strong>{page === 'workbench' ? 'Workbench' : 'Call history'}</strong></div><div className="topbar-right"><span className={`connection-pill ${connection}`}><i/> {connection}</span><span className="topbar-model">{aiStatus.configured ? aiStatus.model : assistantUnavailableLabel}</span></div></header>
        {page === 'workbench' ? (
          <div className="content">
            <section className="page-heading"><div><p className="eyebrow">MODEL CONTEXT PROTOCOL · STREAMABLE HTTP</p><h1>Operations workbench</h1><p>Ask operational questions and inspect the exact records returned by MCP tools.</p></div><div className="architecture"><span>React</span><b>›</b><span>FastAPI</span><b>›</b><span>MCP</span><b>›</b><span>PostgreSQL</span></div></section>
            {connectionError && <div className="alert error" role="alert">Host connection: {connectionError}</div>}
            <div className="workspace-meta"><span>{toolCount} MCP tools</span><span>·</span><span>{aiStatus.configured ? `Assistant configured: ${aiStatus.model}` : assistantUnavailableLabel}</span><span>·</span><span>Streamable HTTP</span></div>

            <div className="work-grid">
              <div className="primary-column">
                <section className="card query-card">
                  <div className="section-head"><div><span className="section-kicker">QUERY</span><h2>Ask your operations data</h2></div><span className="subtle">Evidence-backed answers</span></div>
                  <div className="mode-tabs"><button className={mode === 'ai' ? 'selected' : ''} onClick={() => setMode('ai')} type="button">AI assistant</button><button className={mode === 'manual' ? 'selected' : ''} onClick={() => setMode('manual')} type="button">Manual tool call</button></div>
                  <form onSubmit={submit}>
                    {mode === 'ai' ? <><label htmlFor="question">Your question</label><textarea id="question" value={question} onChange={(event) => setQuestion(event.target.value)} rows="3" maxLength={2000} aria-describedby="question-help" placeholder="Example: Which jobs failed on the evening shift on 27 July 2026?" required/><div id="question-help" className="inline-help">{assistantHelp} · {question.length}/2000 characters</div></> : <div className="manual-fields"><div className="manual-select"><label htmlFor="tool">MCP tool</label><select id="tool" value={selectedName} onChange={(event) => setSelectedName(event.target.value)}>{tools.map((tool) => <option key={tool.name} value={tool.name}>{tool.name}</option>)}</select><div className="selected-tool-name"><span>Selected tool</span><strong>{selectedTool?.name || 'Choose a tool'}</strong></div><p>{selectedTool?.description}</p><p className="manual-schema-note">Required fields: {(toolSchema(selectedTool).required ?? []).join(', ') || 'none'}</p></div><div className="manual-arguments"><div className="manual-json-heading"><label htmlFor="arguments">Arguments <span>JSON object</span></label>{selectedName === 'open_investigation' && <button type="button" className="text-button" onClick={insertInvestigationExample}>Insert failed-job example</button>}</div><textarea id="arguments" className="code-area manual-json" value={argumentsText} onChange={(event) => setArgumentsText(event.target.value)} rows="14" spellCheck="false" placeholder={'{\n  "shift_id": "2026_07_27_evening"\n}'}/><p className="manual-schema-note">Edit the JSON directly. Arguments are checked against the selected tool schema before the MCP call. Write tools show a confirmation before changing data.</p></div></div>}
                    {error && <div className="alert error" role="alert">{error}</div>}
                    <div className="form-bottom"><span className="safety-hint"><b>✓</b> {mode === 'ai' ? 'AI uses read-only tools; writes are in Manual tool call' : 'Writes require explicit confirmation'}</span><button className="primary-button" type="submit" disabled={busy || (mode === 'ai' && !aiStatus.configured) || (mode === 'manual' && !selectedName)}>{busy ? <><i className="spinner"/> Working</> : mode === 'ai' ? 'Ask assistant' : 'Call MCP tool'}<span>↗</span></button></div>
                  </form>
                </section>

                {submittedQuestion && <section className="submitted-question" aria-label="Submitted question"><span>YOUR QUESTION</span><p>{submittedQuestion}</p></section>}
                <section className="card answer-card">
                  <div className="section-head"><div><span className="section-kicker">RESPONSE</span><h2>Answer and evidence</h2></div>{answer && <span className={answer.incomplete ? 'warning-tag' : 'success-tag'}>{answer.incomplete ? 'Partial evidence' : 'Returned'}</span>}</div>
                  {answer ? (typeof answer.answer === 'string' ? <><p className="answer-text">{answer.answer}</p><details className="evidence"><summary>Retrieved evidence <span>{answer.tool_calls?.length ?? 0} tool calls</span></summary><pre>{pretty(answer.tool_calls ?? [])}</pre></details></> : <pre className="structured-result">{pretty(answer.result ?? answer)}</pre>) : <div className="empty-answer"><span className="empty-icon">↳</span><p>Your answer will appear here with the MCP records used to support it.</p></div>}
                </section>
              </div>

            </div>


              <section className="card tools-card"><div className="section-head"><div><span className="section-kicker">MCP DISCOVERY</span><h2>Available tools</h2></div><span className="tool-count">{toolCount}</span></div><p className="tools-intro">Discovered from the running server. Select a tool in manual mode to inspect its inputs.</p><div className="tool-list">{tools.map((tool) => <button key={tool.name} className={`tool-row ${selectedName === tool.name ? 'active' : ''}`} onClick={() => {setSelectedName(tool.name); setMode('manual');}}><span className="tool-bullet"/><span><strong>{tool.name}</strong><small>{tool.description}</small></span><span className="tool-arrow">›</span></button>)}{!tools.length && <p className="empty-small">Waiting for the MCP server…</p>}</div><div className="tools-note"><strong>Read and write boundaries</strong><p>The AI assistant only gets read tools. To open or update an investigation, select it in Manual tool call, review the fields, then confirm. This updates investigation tracking only and never commands a robot.</p></div></section>

            <section className="card protocol-card"><div className="section-head"><div><span className="section-kicker">TRANSPORT TRACE</span><h2>Live protocol messages</h2></div><div className="trace-actions">{logs.length > 12 && <button type="button" className="text-button" onClick={() => setShowAllLogs((value) => !value)}>{showAllLogs ? 'Show latest 12' : `View all ${logs.length}`}</button>}<span className="live-tag"><i/> LIVE · STREAMABLE HTTP</span></div></div><p className="protocol-caption">Each row is a captured JSON-RPC message. Requests and responses include the raw payload; logs refresh every second.</p><div className={`protocol-table ${showAllLogs ? 'expanded' : ''}`}>{logs.length ? [...logs].reverse().slice(0, showAllLogs ? 120 : 12).map((entry) => { const message = entry.message || {}; const outbound = entry.direction === 'host → MCP server'; return <details className="protocol-row" key={entry.id}><summary><span className={`direction ${outbound ? 'out' : 'in'}`}>{outbound ? 'HOST → MCP' : 'MCP → HOST'}</span><code>{protocolLabel(message)}</code><time>{new Date(entry.time).toLocaleTimeString()}</time><b>+</b></summary><pre>{pretty(message)}</pre></details>; }) : <div className="empty-small">Messages will appear here as the host connects and calls tools.</div>}</div></section>
            <footer className="footer"><span>Northgate Robotics · MoRoOp dataset</span><span>Assistant request history is stored locally on this machine.</span></footer>
          </div>
        ) : (
          <div className="content history-content">
            <section className="page-heading history-heading"><div><p className="eyebrow">LOCAL REQUEST ARCHIVE</p><h1>Call history</h1><p>Review assistant questions, answers, tool evidence, and failures saved by this host.</p></div><span className="history-total">{history.length}<small>saved calls</small></span></section>
            {historyNotice && <div className="history-notice" role="status">{historyNotice}</div>}
            <div className="history-toolbar"><label htmlFor="history-search">Search history</label><input id="history-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Find a question, answer, or model…"/><span>Showing {filteredHistory.length} of {history.length} recent calls</span></div>
            <div className="history-list">{filteredHistory.length ? filteredHistory.map((call) => <article className="history-card" key={call.id}><button className="history-summary" onClick={() => setExpandedHistory(expandedHistory === call.id ? null : call.id)} aria-expanded={expandedHistory === call.id}><span className={`history-status ${call.status}`}>{call.status === 'success' ? '✓' : '!'}</span><span className="history-main"><strong>{call.question}</strong><small>{new Date(call.created_at).toLocaleString()} · {call.provider} · {call.model}</small></span><span className="history-call-count">{call.tool_calls?.length ?? 0} tools</span><span className="history-duration">{call.duration_ms == null ? '—' : `${call.duration_ms} ms`}</span><span className="history-expand">{expandedHistory === call.id ? '−' : '+'}</span></button>{expandedHistory === call.id && <div className="history-detail">{call.answer ? <div><span className="detail-label">{call.status === 'partial' ? 'PARTIAL RESULT' : 'ANSWER'}</span><p>{call.answer}</p></div> : null}{call.error ? <div className="alert error">{call.error}</div> : null}<details className="evidence" open><summary>Tool evidence <span>{call.tool_calls?.length ?? 0} calls</span></summary><pre>{pretty(call.tool_calls ?? [])}</pre></details></div>}</article>) : <div className="history-empty"><span>◷</span><h2>{history.length ? 'No matching calls' : 'No assistant calls saved yet'}</h2><p>{history.length ? 'Try a different search phrase.' : 'Assistant requests and their answers will be saved here automatically, including provider errors.'}</p><button className="secondary-button" onClick={() => setPage('workbench')}>Back to workbench</button></div>}</div>
            <footer className="footer"><span>{historyApiAvailable.current ? 'Stored in ignored local file: var/assistant-history.sqlite3' : 'Saved in this browser on this computer'}</span><span>API keys and private reasoning metadata are not stored.</span></footer>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
