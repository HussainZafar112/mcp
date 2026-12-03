import { useCallback, useEffect, useMemo, useState } from 'react';

const sampleShift = '2026_07_27_evening';

function initialArguments(tool) {
  const schema = tool?.inputSchema ?? tool?.input_schema ?? {};
  const properties = schema.properties ?? {};
  const required = new Set(schema.required ?? []);
  const values = {};
  for (const [name, field] of Object.entries(properties)) {
    if (field.default !== undefined) values[name] = field.default;
    else if (!required.has(name)) continue;
    else if (field.enum?.length) values[name] = field.enum[0];
    else if (name === 'shift_id') values[name] = sampleShift;
    else if (field.type === 'integer') values[name] = field.minimum ?? 25;
    else if (field.type === 'boolean') values[name] = false;
    else values[name] = '';
  }
  if ('limit' in properties && values.limit === undefined) values.limit = 25;
  return values;
}

function pretty(value) {
  return JSON.stringify(value, null, 2);
}

function App() {
  const [tools, setTools] = useState([]);
  const [selectedName, setSelectedName] = useState('');
  const [question, setQuestion] = useState('Summarize the evening shift on 27 July 2026.');
  const [argumentsText, setArgumentsText] = useState('{}');
  const [answer, setAnswer] = useState(null);
  const [logs, setLogs] = useState([]);
  const [connection, setConnection] = useState('connecting');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const selectedTool = useMemo(() => tools.find((tool) => tool.name === selectedName), [tools, selectedName]);

  const refreshLogs = useCallback(async () => {
    try {
      const response = await fetch('/api/logs');
      if (!response.ok) return;
      const data = await response.json();
      setLogs(data.messages ?? []);
    } catch {
      // The connection indicator is updated by the main tool-list request.
    }
  }, []);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const response = await fetch('/api/tools');
        if (!response.ok) throw new Error(`Host returned ${response.status}`);
        const data = await response.json();
        if (!active) return;
        setTools(data.tools ?? []);
        const summaryTool = data.tools?.find((tool) => tool.name === 'get_shift_summary')?.name;
        setSelectedName((current) => current || summaryTool || data.tools?.[0]?.name || '');
        setConnection('connected');
        setError('');
      } catch (reason) {
        if (active) {
          setConnection('disconnected');
          setError(reason.message || 'Could not connect to the FastAPI host.');
        }
      }
    };
    load();
    refreshLogs();
    const timer = window.setInterval(() => {
      load();
      refreshLogs();
    }, 2500);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [refreshLogs]);

  useEffect(() => {
    if (!selectedTool) return;
    setArgumentsText(pretty(initialArguments(selectedTool)));
  }, [selectedTool]);

  async function submit(event) {
    event.preventDefault();
    setError('');
    setAnswer(null);
    let args;
    try {
      args = JSON.parse(argumentsText);
      if (!args || Array.isArray(args) || typeof args !== 'object') throw new Error('Arguments must be a JSON object.');
    } catch (reason) {
      setError(`Arguments JSON: ${reason.message}`);
      return;
    }
    setBusy(true);
    try {
      const response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, tool_name: selectedName, arguments: args }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || `Host returned ${response.status}`);
      setAnswer(data);
      await refreshLogs();
    } catch (reason) {
      setError(reason.message || 'Tool call failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-mark">N</div>
        <div className="brand-copy">
          <strong>Northgate Robotics</strong>
          <span>MoRoOp operations host</span>
        </div>
        <div className={`connection ${connection}`}><i /> MCP {connection}</div>
      </header>

      <main className="workspace">
        <section className="intro">
          <div>
            <p className="eyebrow">MODEL CONTEXT PROTOCOL · STREAMABLE HTTP</p>
            <h1>Operations data, with evidence.</h1>
            <p className="intro-copy">Explore job, dispatch, and robot records through the same MCP tools an assistant can discover and call.</p>
          </div>
          <div className="architecture-chip"><span>React</span><b>→</b><span>FastAPI host</span><b>→</b><span>MCP tools</span><b>→</b><span>PostgreSQL</span></div>
        </section>

        <div className="main-grid">
          <div className="left-column">
            <section className="panel ask-panel">
              <div className="panel-heading">
                <div><p className="eyebrow">QUERY THE DATA</p><h2>Ask a question</h2></div>
                <span className="step-label">01 / TOOL CALL</span>
              </div>
              <form onSubmit={submit}>
                <label htmlFor="question">Question</label>
                <textarea id="question" value={question} onChange={(event) => setQuestion(event.target.value)} rows="2" placeholder="What do you want to know about this shift?" required />
                <div className="form-split">
                  <div>
                    <label htmlFor="tool">MCP tool</label>
                    <select id="tool" value={selectedName} onChange={(event) => setSelectedName(event.target.value)} disabled={!tools.length}>
                      {tools.map((tool) => <option value={tool.name} key={tool.name}>{tool.name}</option>)}
                    </select>
                  </div>
                  <div className="tool-hint">{selectedTool?.description || 'Discovering tools from the MCP server…'}</div>
                </div>
                <label htmlFor="arguments">Tool arguments <span className="label-note">JSON</span></label>
                <textarea id="arguments" className="code-input" value={argumentsText} onChange={(event) => setArgumentsText(event.target.value)} rows="6" spellCheck="false" />
                {error && <div className="error-banner" role="alert">{error}</div>}
                <div className="submit-row">
                  <span className="safe-note"><span className="shield">✓</span> First six tools are read-only</span>
                  <button className="primary-button" type="submit" disabled={busy || !selectedName}>{busy ? 'Calling tool…' : 'Ask MoRoOp'} <span>↗</span></button>
                </div>
              </form>
            </section>

            <section className="panel answer-panel">
              <div className="panel-heading">
                <div><p className="eyebrow">RESULT</p><h2>Answer and evidence</h2></div>
                {answer && <span className="success-label">MCP response</span>}
              </div>
              <pre className={`result-box ${answer ? 'has-result' : ''}`}>{answer ? pretty(answer) : 'Your tool result will appear here, including the structured records used as evidence.'}</pre>
            </section>
          </div>

          <aside className="panel tools-panel">
            <div className="panel-heading">
              <div><p className="eyebrow">DISCOVERY</p><h2>Available tools</h2></div>
              <span className="count-badge">{tools.length}</span>
            </div>
            <div className="tool-list">
              {tools.map((tool, index) => (
                <button className={`tool-card ${selectedName === tool.name ? 'selected' : ''}`} key={tool.name} onClick={() => setSelectedName(tool.name)} type="button">
                  <span className="tool-index">{String(index + 1).padStart(2, '0')}</span>
                  <span className="tool-card-copy"><strong>{tool.name}</strong><small>{tool.description}</small></span>
                  <span className="tool-chevron">›</span>
                </button>
              ))}
              {!tools.length && <p className="empty-state">Waiting for FastAPI to connect to the MCP server.</p>}
            </div>
            <div className="note-card"><strong>How this host works</strong><p>The question and arguments go to FastAPI. FastAPI calls the selected MCP tool over HTTP; the tool uses a fixed repository query against PostgreSQL.</p></div>
          </aside>
        </div>

        <section className="panel protocol-panel">
          <div className="panel-heading">
            <div><p className="eyebrow">TRANSPORT TRACE</p><h2>Live MCP protocol messages</h2></div>
            <span className="live-label"><i /> LIVE · STREAMABLE HTTP</span>
          </div>
          <div className="protocol-list">
            {logs.length ? [...logs].reverse().map((entry) => (
              <details className="protocol-entry" key={entry.id}>
                <summary><span className={entry.direction.includes('→ MCP') ? 'direction-out' : 'direction-in'}>{entry.direction}</span><code>{entry.message?.method || (entry.message?.result ? 'response' : 'protocol message')}</code><time>{new Date(entry.time).toLocaleTimeString()}</time></summary>
                <pre>{pretty(entry.message)}</pre>
              </details>
            )) : <div className="empty-state">Protocol messages appear here as the host connects and calls tools.</div>}
          </div>
        </section>

        <footer><span>Northgate Robotics · MoRoOp dataset</span><span>Source records are queried read-only</span></footer>
      </main>
    </div>
  );
}

export default App;
