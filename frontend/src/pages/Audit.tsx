import { Card, ErrorText, useApi } from "../components";

interface Verification {
  valid: boolean;
  problem: string | null;
  entries_checked: number;
  decisions_without_audit_entry: number;
}

interface AuditEvent {
  sequence: number;
  event_type: string;
  created_at: string;
  entry_hash: string;
}

export default function Audit() {
  const check = useApi<Verification>("/audit/verify");
  const events = useApi<AuditEvent[]>("/audit/events?limit=50");
  const result = check.data;

  return (
    <>
      <h1 className="text-xl font-semibold">Audit log</h1>
      <ErrorText message={check.error || events.error} />
      {result && (
        <Card title={result.valid ? "No inconsistency found" : "Problem found"}>
          <p className={result.valid ? "text-green-700" : "text-red-700"}>
            {result.problem ?? `${result.entries_checked} entries checked`}
          </p>
          <p className="text-sm">
            Decisions without an audit entry: {result.decisions_without_audit_entry}
          </p>
          <p className="mt-2 text-xs text-slate-500">
            This check cannot detect removal of the newest entries or a rebuilt chain.
          </p>
        </Card>
      )}
      <ul className="divide-y rounded-lg border bg-white text-sm">
        {events.data?.map((event) => (
          <li key={event.sequence} className="p-3">
            <b>#{event.sequence}</b> {event.event_type}
            <span className="block text-xs text-slate-500">
              {new Date(event.created_at).toLocaleString()} · {event.entry_hash.slice(0, 16)}...
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}