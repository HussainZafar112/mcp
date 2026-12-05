import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ApprovalDialog from './components/ApprovalDialog.jsx';
import Answer from './components/Answer.jsx';
import HistoryPage from './components/HistoryPage.jsx';
import ProtocolLog from './components/ProtocolLog.jsx';
import Steps from './components/Steps.jsx';
import ToolForm, { buildArguments, draftsFor } from './components/ToolForm.jsx';
import ToolsPage from './components/ToolsPage.jsx';
import { api, initialArguments, pretty, SAMPLE_SHIFT, summarizeResult, toolGuide, toolTitle, TOOL_GROUPS, WRITE_TOOLS } from './lib.js';

// Questions from evaluations/cases.json, so their answers are known.
const EXAMPLES = [
  { topic: 'Jobs', text: 'How many jobs failed in the evening shift on 27 July 2026?' },
  { topic: 'Robot', text: 'Was the robot ever blocked by an obstacle during the evening shift of 29 July 2026?' },
  { topic: 'Battery', text: 'What is the minimum top-left battery sensor reading recorded in the evening shift on 29 July 2026?' },
  { topic: 'Dispatcher', text: 'When did the dispatcher first refuse to start an operation?' },
  { topic: 'Shifts', text: 'Compare the job count in the evening shifts on 27 and 28 July 2026.' },
];

const OPEN_EXAMPLE = {
  title: 'Investigate failed K014 job on 27 July 2026',
  summary: 'Review the failed job and its linked operations for the evening shift.',
  priority: 'normal',
  evidence: [{ shift_id: SAMPLE_SHIFT, entity_type: 'job', entity_id: '1f686cec-b37a-4ce0-b833-bfa9bf558291' }],
};

const PAGES = [['ask', 'Ask'], ['call', 'Call a tool'], ['tools', 'Tools'], ['history', 'History']];

export default function App() {
  const [page, setPage] = useState('ask');
  const [tools, setTools] = useState([]);
  const [connection, setConnection] = useState({ state: 'connecting', error: '' });
  const [aiStatus, setAiStatus] = useState({ configured: false, model: '' });
  const [policy, setPolicy] = useState({ actor: 'northgate-mcp', writes_enabled: true });
  const [question, setQuestion] = useState('');
  const [toolName, setToolName] = useState('get_shift_summary');
  const [inputMode, setInputMode] = useState('form');
  const [drafts, setDrafts] = useState({});
  const [jsonText, setJsonText] = useState('{}');
  const [fieldErrors, setFieldErrors] = useState({});
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [approval, setApproval] = useState(null);
  const [history, setHistory] = useState([]);
  const [historyError, setHistoryError] = useState('');
  const [historyFocus, setHistoryFocus] = useState(null);

  const resultRef = useRef(null);
  useEffect(() => {
    if (result && resultRef.current) resultRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [result]);

  const tool = useMemo(() => tools.find((item) => item.name === toolName), [tools, toolName]);
  const writesDisabled = policy.writes_enabled === false;

  const loadHistory = useCallback(async () => {
    try { setHistory((await api('/api/history?limit=200')).calls); setHistoryError(''); }
    catch (reason) { setHistoryError(reason.message); }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [toolData, ai, hostPolicy] = await Promise.all([
          api('/api/tools'), api('/api/ai/status').catch(() => null), api('/api/investigation-policy').catch(() => null)]);
        setTools(toolData.tools ?? []);
        if (ai) setAiStatus(ai);
        if (hostPolicy) setPolicy(hostPolicy);
        setConnection({ state: 'connected', error: '' });
      } catch (reason) { setConnection({ state: 'down', error: reason.message }); }
    })();
    loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    if (!tool) return;
    setDrafts(draftsFor(tool));
    setJsonText(pretty(initialArguments(tool)));
    setFieldErrors({});
  }, [tool]);

  function go(next) { setPage(next); setHistoryFocus(null); setError(''); }
  function chooseTool(name) { setToolName(name); setResult(null); go('call'); }

  async function ask(text) {
    const trimmed = text.trim();
    if (!trimmed) { setError('Type a question first.'); return; }
    setBusy('ask'); setError(''); setResult(null);
    try {
      const data = await api('/api/ask', { question: trimmed });
      setResult({ kind: 'ask', question: trimmed, data });
      setQuestion('');
    } catch (reason) { setResult({ kind: 'ask-failed', question: trimmed, message: reason.message }); }
    finally { setBusy(''); loadHistory(); }
  }

  async function send(name, args, approved) {
    setBusy('call'); setError(''); setResult(null);
    try {
      const data = await api('/api/call', { tool_name: name, arguments: args, user_approved: approved });
      setResult({ kind: 'call', tool: name, args, data });
    } catch (reason) {
      setResult({ kind: 'failed', tool: name, args, message: reason.message, declined: reason.status === 400 && !approved });
    } finally { setBusy(''); loadHistory(); }
  }

  function switchMode(next) {
    if (next === inputMode || !tool) return;
    if (next === 'json') {
      setJsonText(pretty(buildArguments(tool, drafts).args));
      setFieldErrors({}); setError('');
    } else {
      try {
        const parsed = JSON.parse(jsonText);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error();
        setDrafts(draftsFor(tool, parsed)); setError('');
      } catch { setError('The JSON is not a valid object, so it cannot be shown as a form yet.'); return; }
    }
    setInputMode(next);
  }

  function fillExample() {
    if (inputMode === 'json') setJsonText(pretty(OPEN_EXAMPLE));
    else setDrafts(draftsFor(tool, OPEN_EXAMPLE));
  }

  function submitCall(event) {
    event.preventDefault();
    let args;
    if (inputMode === 'json') {
      try { args = JSON.parse(jsonText); } catch { setError('The inputs are not valid JSON.'); return; }
      if (!args || typeof args !== 'object' || Array.isArray(args)) { setError('The inputs must be a JSON object, like { "shift_id": "…" }.'); return; }
    } else {
      const built = buildArguments(tool, drafts);
      setFieldErrors(built.errors);
      if (Object.keys(built.errors).length) { setError('Fix the highlighted fields.'); return; }
      args = built.args;
    }
    setError('');
    if (WRITE_TOOLS.has(toolName)) {
      if (writesDisabled) { setError(policy.writes_disabled_message); return; }
      setApproval({ tool: toolName, args });
      return;
    }
    send(toolName, args, false);
  }

  const grouped = [...TOOL_GROUPS, 'Other'].map((group) => [group, tools.filter((item) => toolGuide(item).group === group)])
    .filter(([, items]) => items.length);

  return (
    <div className="app">
      <header className="topbar m">
        <div className="brand">Northgate</div>
        <nav aria-label="Pages">
          {PAGES.map(([key, text]) => (
            <button key={key} type="button" className={page === key ? 'on' : ''} aria-current={page === key ? 'page' : undefined}
              onClick={() => go(key)}>{text}</button>
          ))}
        </nav>
        <div className="host-status">
          <span><i className={`dot ${connection.state}`} />{connection.state === 'connected' ? 'MCP server connected' : connection.state === 'down' ? 'MCP server down' : 'Connecting'}</span>
          <span title="Model used for questions">{aiStatus.configured ? aiStatus.model : 'No AI key'}</span>
        </div>
      </header>

      {writesDisabled && (
        <div className="banner" role="status"><b>Read-only public demo.</b> {policy.writes_disabled_message}</div>
      )}
      {connection.error && <div className="banner error" role="alert">Cannot reach the host: {connection.error}</div>}

      {page === 'history' ? (
        <HistoryPage calls={history} error={historyError} onReload={loadHistory} initialId={historyFocus} />
      ) : page === 'tools' ? (
        <ToolsPage tools={tools} writesDisabled={writesDisabled} onTry={chooseTool} />
      ) : (
        <div className="work">
          <main className="col-main">
            {page === 'ask' ? (
              <form className="ask" onSubmit={(event) => { event.preventDefault(); ask(question); }}>
                <h1 className="c page-title">Ask a question</h1>
                <p className="muted lead">The AI answers from the warehouse robot data, using only the MCP server&rsquo;s read tools.
                  Every tool it calls is shown with the answer.</p>
                <div className={`composer ${busy === 'ask' ? 'busy' : ''}`}>
                  <label htmlFor="question" className="sr-only">Your question</label>
                  <textarea id="question" rows="3" maxLength={2000} value={question}
                    placeholder="For example: how many jobs failed on 27 July?"
                    onChange={(event) => setQuestion(event.target.value)}
                    onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); if (!busy) ask(question); } }} />
                  <div className="composer-foot">
                    <span className="muted small">{aiStatus.configured ? 'Enter to ask · Shift + Enter for a new line' : 'No AI key on this host, so questions are off. Tools still work under Call a tool.'}</span>
                    <button type="submit" className="accent m" disabled={Boolean(busy) || !aiStatus.configured}>{busy === 'ask' ? 'Working…' : 'Ask'}</button>
                  </div>
                </div>
              </form>
            ) : (
              <form className="call" onSubmit={submitCall}>
                <h1 className="c page-title">Call a tool</h1>
                <p className="muted lead">Run one MCP tool yourself, with no AI in between. You see exactly what the server returns.</p>
                <label htmlFor="tool-picker" className="lbl">Tool</label>
                <select id="tool-picker" className="tool-picker" value={toolName} onChange={(event) => chooseTool(event.target.value)}>
                  {grouped.map(([group, items]) => (
                    <optgroup key={group} label={group}>
                      {items.map((item) => <option key={item.name} value={item.name}>{toolTitle(item)}</option>)}
                    </optgroup>
                  ))}
                </select>
                {tool && (
                  <div className="tool-about">
                    <p>{toolGuide(tool).plain}</p>
                    <details>
                      <summary className="m small">What the AI model reads ({tool.name})</summary>
                      <p className="muted small">{tool.description}</p>
                    </details>
                  </div>
                )}
                <div className="inputs-head">
                  <span className="lbl">Inputs</span>
                  <div className="filters inline" role="group" aria-label="How to enter inputs">
                    {[['form', 'Form'], ['json', 'JSON']].map(([key, text]) => (
                      <button key={key} type="button" className={`seg m ${inputMode === key ? 'on' : ''}`} aria-pressed={inputMode === key}
                        onClick={() => switchMode(key)}>{text}</button>
                    ))}
                  </div>
                  {toolName === 'open_investigation' && (
                    <button type="button" className="ghost m" onClick={fillExample}>Fill example</button>
                  )}
                </div>
                {tool && (inputMode === 'form'
                  ? <ToolForm tool={tool} drafts={drafts} onChange={setDrafts} errors={fieldErrors} />
                  : (
                    <div className="field wide">
                      <label htmlFor="json-input" className="sr-only">Inputs as JSON</label>
                      <textarea id="json-input" className="m json-input" rows="12" spellCheck="false" value={jsonText}
                        onChange={(event) => setJsonText(event.target.value)} />
                      <small className="help">The whole input object, sent as written. The server checks it and refuses unknown or invalid fields.</small>
                    </div>
                  ))}
                <div className="call-actions">
                  <span className="muted small">{WRITE_TOOLS.has(toolName)
                    ? (writesDisabled ? 'Changes are off on this demo.' : 'You will be asked to approve before anything is saved.')
                    : 'Reads only. Inputs are checked here and again by the server.'}</span>
                  <button type="submit" className="accent m" disabled={Boolean(busy) || !tool}>{busy === 'call' ? 'Working…' : 'Run tool'}</button>
                </div>
              </form>
            )}

            {error && <p className="error-text pad" role="alert">{error}</p>}
            {busy === 'ask' && <p className="working pad">Asking {aiStatus.model || 'the model'}… its tool calls appear in the protocol log as they happen.</p>}
            <div ref={resultRef} className="result-anchor"><Result result={result} /></div>

            {page === 'ask' && (
              <section className="suggest" aria-label="Questions to try">
                <div className="lbl">{result ? 'Ask another' : 'Questions to try'}</div>
                <ul>
                  {EXAMPLES.map(({ topic, text }) => (
                    <li key={text}>
                      <button type="button" disabled={Boolean(busy) || !aiStatus.configured} onClick={() => { setQuestion(text); ask(text); }}>
                        <span className="topic m">{topic}</span>
                        <span className="q">{text}</span>
                        <span className="arrow" aria-hidden="true">→</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </main>

          <aside className="col-right">
            <ProtocolLog />
            <section className="tool-panel" aria-label="Tools on the MCP server">
              <div className="section-bar">
                <span className="lbl">Tools on the server</span>
                <button type="button" className="link-button lbl" onClick={() => go('tools')}>Details →</button>
              </div>
              <ul>
                {grouped.flatMap(([, items]) => items).map((item) => (
                  <li key={item.name}>
                    <button type="button" className={page === 'call' && toolName === item.name ? 'on' : ''}
                      onClick={() => chooseTool(item.name)} title={`Open ${toolTitle(item)} in Call a tool`}>
                      <span className="tp-name">{toolTitle(item)}
                        {WRITE_TOOLS.has(item.name) && <span className="tp-write m">needs approval</span>}</span>
                      <span className="tp-plain muted">{toolGuide(item).plain}</span>
                    </button>
                  </li>
                ))}
                {!tools.length && <li className="muted pad">Waiting for the MCP server…</li>}
              </ul>
            </section>
          </aside>
        </div>
      )}

      <ApprovalDialog request={approval} actor={policy.actor}
        onApprove={() => { const request = approval; setApproval(null); send(request.tool, request.args, true); }}
        onDecline={() => { const request = approval; setApproval(null); send(request.tool, request.args, false); }} />
    </div>
  );
}

function Result({ result }) {
  if (!result) return null;
  if (result.kind === 'ask-failed') {
    return (
      <section className="result" aria-live="polite">
        <p className="echo">{result.question}</p>
        <div className="lbl">No answer</div>
        <p className="error-text answer-text">{result.message}</p>
        <p className="muted small">Any tools it called before stopping are listed under History.</p>
      </section>
    );
  }
  if (result.kind === 'failed') {
    return (
      <section className="result">
        <div className="lbl">{result.declined ? 'Declined' : 'Refused by the host'} · {result.tool}</div>
        <p className="answer-text">{result.declined ? 'You declined, so nothing was sent to the MCP server and nothing was saved.' : result.message}</p>
      </section>
    );
  }
  if (result.kind === 'ask') {
    const { data } = result;
    const calls = data.tool_calls ?? [];
    return (
      <section className="result" aria-live="polite">
        <p className="echo">{result.question}</p>
        <div className="lbl">Answer{data.incomplete ? ' · incomplete' : ''}</div>
        <Answer text={data.answer} className="big" />
        <div className="lbl gap">How it was answered · {calls.length} tool call{calls.length === 1 ? '' : 's'}</div>
        <Steps calls={calls} />
      </section>
    );
  }
  const refused = result.data.result?.isError;
  return (
    <section className="result" aria-live="polite">
      <div className="lbl">{refused ? 'Refused by the MCP server' : 'Result'} · {result.tool}</div>
      <p className="answer-text big">{summarizeResult(result.data.result)}</p>
      <Steps calls={[{ name: result.tool, arguments: result.args, result: result.data.result }]} />
    </section>
  );
}
