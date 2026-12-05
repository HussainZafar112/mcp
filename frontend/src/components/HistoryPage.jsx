import { useEffect, useState } from 'react';
import { api, formatTime, inlineMarkdown, STATUS_LABEL, summarizeResult, WRITE_TOOLS } from '../lib.js';
import Answer from './Answer.jsx';
import ProtocolLog from './ProtocolLog.jsx';
import Steps from './Steps.jsx';

const FILTERS = {
  all: { label: 'All', test: () => true },
  ask: { label: 'Questions', test: (call) => call.kind === 'ask' },
  tool: { label: 'Direct tool runs', test: (call) => call.kind === 'tool_call' && !WRITE_TOOLS.has(call.tool_name) },
  write: { label: 'Changes', test: (call) => WRITE_TOOLS.has(call.tool_name) },
  refused: { label: 'Failed or refused', test: (call) => ['refused', 'declined', 'error'].includes(call.status) },
};


export function resultLine(call) {
  if (call.kind === 'ask') {
    if (!call.answer) return call.error;
    const lines = call.answer.split('\n').map((line) => line.replace(/\*\*/g, '').replace(/^[#>\-*\s]+/, '').trim()).filter(Boolean);
    return lines.find((line) => line.length > 30) ?? lines[0] ?? '';
  }
  const result = call.tool_calls?.[0]?.result;
  if ((call.status === 'ok' || call.status === 'approved') && result) return summarizeResult(result);
  return call.error;
}

export default function HistoryPage({ calls, error, onReload, initialId }) {
  const [filter, setFilter] = useState('all');
  const [selectedId, setSelectedId] = useState(initialId ?? null);
  const [detail, setDetail] = useState(null);
  const [detailError, setDetailError] = useState('');

  useEffect(() => { onReload(); }, [onReload]);
  useEffect(() => { if (initialId) setSelectedId(initialId); }, [initialId]);
  useEffect(() => {
    if (selectedId == null) { setDetail(null); return; }
    let active = true;
    setDetailError('');
    api(`/api/history/${selectedId}`).then((data) => { if (active) setDetail(data); })
      .catch((reason) => { if (active) setDetailError(reason.message); });
    return () => { active = false; };
  }, [selectedId]);

  const shown = calls.filter(FILTERS[filter].test);
  const call = detail?.call;

  return (
    <div className="history-page">
      <div className="page-head">
        <h1 className="c">History</h1>
        <p className="muted">Every question asked and every tool run from Call a tool, newest first. Open one to see
          the tools it used and the exact messages behind it. Stored in PostgreSQL (newest 1,000 kept).</p>
        <div className="filters" role="group" aria-label="Filter history">
          {Object.entries(FILTERS).map(([key, { label }]) => (
            <button key={key} type="button" className={`seg m ${filter === key ? 'on' : ''}`} aria-pressed={filter === key}
              onClick={() => setFilter(key)}>{label} <span className="count">{calls.filter(FILTERS[key].test).length}</span></button>
          ))}
        </div>
      </div>
      {error && <p className="error-text pad">History unavailable: {error}</p>}
      <div className="history-grid">
        <div className="table-box">
          <table className="ledger">
            <thead><tr><th>No.</th><th>Time</th><th>Question or tool run</th><th>Tools used</th><th>Result</th></tr></thead>
            <tbody>
              {shown.map((item) => (
                <tr key={item.id} className={`clickable ${item.id === selectedId ? 'selected' : ''}`} onClick={() => setSelectedId(item.id)}>
                  <td className="m">{item.id}</td>
                  <td className="m muted">{formatTime(item.created_at)}</td>
                  <td>
                    <button type="button" className="row-link" onClick={() => setSelectedId(item.id)}>
                      {item.kind === 'ask' ? item.question : <span className="m small">Tool run · {argLine(item.arguments)}</span>}
                    </button>
                  </td>
                  <td className="m small">{item.kind === 'ask' ? toolNames(item.tool_calls) : item.tool_name}</td>
                  <td><span className="stack"><span className={`status ${item.status}`}>{STATUS_LABEL[item.status]}</span><span className="ellipsis-2">{resultLine(item)}</span></span></td>
                </tr>
              ))}
              {!shown.length && <tr><td colSpan="5" className="muted pad">Nothing here yet.</td></tr>}
            </tbody>
          </table>
        </div>
        <aside className="history-detail">
          {selectedId == null ? <p className="muted pad">Select an entry to see its answer, tool calls and protocol messages.</p>
            : detailError ? <p className="error-text pad">{detailError}</p>
            : !call ? <p className="muted pad">Loading…</p> : (
              <>
                <div className="lbl">No. {call.id} · {new Date(call.created_at).toLocaleString()} · {call.duration_ms ?? '—'} ms</div>
                <h2 className="c">{call.kind === 'ask' ? call.question : call.tool_name}</h2>
                <span className={`status ${call.status}`}>{STATUS_LABEL[call.status]}</span>
                {call.answer && <Answer text={call.answer} />}
                {call.error && <p className="error-text">{call.error}</p>}
                <div className="lbl gap">{call.kind === 'ask'
                  ? `Tools used · ${call.tool_calls?.length ?? 0} call${call.tool_calls?.length === 1 ? '' : 's'}` : 'Tool run'}</div>
                {call.tool_calls?.length ? <Steps calls={call.tool_calls} />
                  : call.arguments ? <Steps calls={[{ name: call.tool_name, arguments: call.arguments }]} /> : null}
                <ProtocolLog messages={detail.messages} title="Messages with the MCP server" />
              </>
            )}
        </aside>
      </div>
    </div>
  );
}

function argLine(args) {
  const entries = Object.entries(args ?? {});
  if (!entries.length) return 'no arguments';
  return entries.slice(0, 3).map(([key, value]) => `${key}=${typeof value === 'string' ? value : JSON.stringify(value)}`).join(' ').slice(0, 120);
}

function toolNames(trace = []) {
  const counts = {};
  for (const step of trace) counts[step.name] = (counts[step.name] ?? 0) + 1;
  return Object.entries(counts).map(([name, count]) => count > 1 ? `${name} ×${count}` : name).join(', ') || '—';
}
