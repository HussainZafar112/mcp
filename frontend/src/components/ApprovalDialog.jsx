import { useEffect, useRef } from 'react';

// Shown before any write. Nothing is sent to the MCP server until the user
// approves; a decline is reported to the host so it appears in history.
export default function ApprovalDialog({ request, actor, onApprove, onDecline }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    if (request && dialog && !dialog.open) dialog.showModal();
    if (!request && dialog?.open) dialog.close();
  }, [request]);
  if (!request) return <dialog ref={ref} className="approval" />;

  const { tool, args } = request;
  const rows = tool === 'open_investigation'
    ? [['Tool', tool], ['Title', args.title], ['Priority', args.priority], ['Summary', args.summary],
      ['Evidence', (args.evidence ?? []).map((item) => `${item.entity_type} ${item.entity_id} · ${item.shift_id}`).join('\n')],
      ['Saved by', actor]]
    : [['Tool', tool], ['Investigation', `#${args.investigation_id} · ${args.expected_title}`],
      ['Status', `${args.expected_status} → ${args.status}`], ['Reason', args.note], ['Saved by', actor]];

  return (
    <dialog ref={ref} className="approval" aria-labelledby="approval-title"
      onCancel={(event) => { event.preventDefault(); onDecline(); }}>
      <div className="approval-bar m">Write request · needs your approval</div>
      <div className="approval-body">
        <h2 id="approval-title" className="c">{tool === 'open_investigation' ? 'Open a new investigation?' : 'Change this investigation?'}</h2>
        <p className="muted">Nothing is saved until you approve. If you decline, nothing is sent to the MCP server.
          This only tracks an investigation; it never commands a robot.</p>
        <dl className="approval-rows">
          {rows.map(([key, value]) => (
            <div key={key}><dt className="lbl">{key}</dt><dd className={key === 'Tool' || key === 'Evidence' ? 'm' : ''}>{value}</dd></div>
          ))}
        </dl>
        <p className="muted small">The server checks again before asking: the evidence must exist, and no open investigation may have the same title or evidence.</p>
        <div className="approval-actions">
          <button type="button" className="ghost m big" onClick={onDecline}>Decline</button>
          <button type="button" className="solid m big" onClick={onApprove} autoFocus>Approve and save</button>
        </div>
      </div>
    </dialog>
  );
}
