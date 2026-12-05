import { useState } from 'react';
import { pretty, summarizeResult } from '../lib.js';

// "How it was answered": one numbered row per MCP tool call, with the exact
// arguments, a factual one-line summary of the result, and the raw JSON.
export default function Steps({ calls }) {
  const [open, setOpen] = useState(null);
  if (!calls?.length) return <p className="muted">No tools were called.</p>;
  return (
    <ol className="steps">
      {calls.map((call, index) => {
        const refused = call.error || call.result?.isError;
        return (
          <li key={index} className={refused ? 'refused' : ''}>
            <span className="step-no c">{index + 1}</span>
            <div className="step-body">
              <div className="step-head">
                <span className="m strong">{call.name}</span>
                {call.duration_ms != null && <span className="m muted">{call.duration_ms} ms</span>}
              </div>
              {call.arguments && Object.keys(call.arguments).length > 0 && (
                <dl className="args m">
                  {Object.entries(call.arguments).map(([key, value]) => (
                    <div key={key}><dt>{key}</dt><dd>{typeof value === 'string' ? value : JSON.stringify(value)}</dd></div>
                  ))}
                </dl>
              )}
              <p className="step-result">→ {call.error ? `Failed: ${call.error}` : summarizeResult(call.result)}</p>
              {call.result && (
                <>
                  <button type="button" className="link-button m" aria-expanded={open === index}
                    onClick={() => setOpen(open === index ? null : index)}>
                    {open === index ? 'Hide JSON' : 'Show JSON'}
                  </button>
                  {open === index && <pre className="json m">{pretty(call.result)}</pre>}
                </>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
