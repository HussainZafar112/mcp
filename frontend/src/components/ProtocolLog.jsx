import { useEffect, useRef, useState } from 'react';
import { api, exchangeName, exchangeOutcome, logTime, pairMessages, pretty } from '../lib.js';

const KEEP = 400;

const OUTCOME_LABEL = {
  ok: 'OK', refused: 'Refused', error: 'Error', waiting: 'Waiting…', accept: 'Approved',
  decline: 'Declined', cancel: 'Cancelled', answered: 'Answered', notice: 'Notice', reply: 'Reply',
};

function duration(exchange) {
  if (!exchange.response) return '';
  const ms = new Date(exchange.response.time) - new Date(exchange.request.time);
  return Number.isFinite(ms) ? `${ms} ms` : '';
}

function Message({ entry }) {
  if (!entry) return null;
  return (
    <>
      <div className="lbl">{entry.direction === 'host → MCP server' ? 'Sent by the host' : 'Sent by the MCP server'}
        {' · '}{entry.size_bytes} bytes{entry.truncated ? ' · too large, preview only' : ''}</div>
      <pre className="json m">{pretty(entry.message)}</pre>
    </>
  );
}

// The JSON-RPC messages between this host and the MCP server. Each request is
// paired with its response, so one row is one exchange. Live mode starts from
// the moment the page opens; History passes the messages of one entry.
export default function ProtocolLog({ messages: fixed, title = 'Protocol log' }) {
  const live = fixed === undefined;
  const [messages, setMessages] = useState(fixed ?? []);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState('');
  const lastId = useRef(undefined);

  useEffect(() => { if (!live) { setMessages(fixed); setSelected(null); } }, [fixed, live]);

  useEffect(() => {
    if (!live) return undefined;
    let stopped = false;
    let busy = false;
    async function poll() {
      // One request at a time: overlapping polls would fetch the same new
      // messages twice, and duplicated rows break selection.
      if (busy) return;
      busy = true;
      try {
        if (lastId.current === undefined) {
          const latest = await api('/api/logs?limit=1');
          lastId.current = latest.messages.at(-1)?.id ?? 0;
        } else {
          const data = await api(`/api/logs?after_id=${lastId.current}&limit=500`);
          if (!stopped && data.messages.length) {
            lastId.current = data.messages.at(-1).id;
            setMessages((current) => {
              const seen = new Set(current.map((entry) => entry.id));
              return [...current, ...data.messages.filter((entry) => !seen.has(entry.id))].slice(-KEEP);
            });
          }
        }
        if (!stopped) setError('');
      } catch (reason) { if (!stopped) setError(reason.message); }
      finally { busy = false; }
    }
    poll();
    const timer = window.setInterval(() => { if (document.visibilityState === 'visible') poll(); }, 1500);
    return () => { stopped = true; window.clearInterval(timer); };
  }, [live]);

  const exchanges = pairMessages(messages);
  const calls = exchanges.filter((exchange) => exchange.method === 'tools/call').length;

  return (
    <section className="log" aria-label={title}>
      <div className="section-bar">
        <span className="lbl">{title}</span>
        {live && <span className="lbl live">● Live</span>}
        <span className="lbl muted">{exchanges.length} exchange{exchanges.length === 1 ? '' : 's'} · {calls} tool call{calls === 1 ? '' : 's'}</span>
        {live && messages.length > 0 && <button type="button" className="ghost m" onClick={() => { setMessages([]); setSelected(null); }}>Clear</button>}
      </div>
      {live && <p className="log-note muted small">Every message between this host and the MCP server since you opened the page. Click a row to see the exact request and response.</p>}
      {error && <p className="error-text pad">Log unavailable: {error}</p>}
      <div className="log-rows m" role="list">
        {exchanges.length ? [...exchanges].reverse().map((exchange) => {
          const outcome = exchangeOutcome(exchange);
          const open = exchange.key === selected;
          return (
            <div role="listitem" key={exchange.key} className={`exchange ${open ? 'open' : ''}`}>
              <button type="button" className={`log-row ${['error', 'refused', 'decline'].includes(outcome) ? 'err' : ''}`}
                aria-expanded={open} onClick={() => setSelected(open ? null : exchange.key)}>
                <span className="muted">{logTime(exchange.request.time)}</span>
                <span className="stack">
                  <span className="ellipsis strong">{exchangeName(exchange)}</span>
                  {exchange.method === 'tools/call' && <span className="muted tiny">tools/call</span>}
                  {exchange.method === 'elicitation/create' && <span className="muted tiny">server asks the host</span>}
                </span>
                <span className={`outcome ${outcome}`}>{OUTCOME_LABEL[outcome] ?? outcome}</span>
                <span className="muted right">{duration(exchange)}</span>
              </button>
              {open && (
                <div className="log-detail">
                  <Message entry={exchange.request} />
                  {exchange.response ? <Message entry={exchange.response} />
                    : !exchange.lone && <p className="muted small">No response yet.</p>}
                </div>
              )}
            </div>
          );
        }) : <p className="muted pad">{live ? 'Nothing yet. Ask a question or call a tool and the messages appear here as they happen.' : 'No messages were logged for this entry.'}</p>}
      </div>
    </section>
  );
}
