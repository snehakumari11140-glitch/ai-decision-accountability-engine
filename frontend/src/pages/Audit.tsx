import { api } from "../api";
import { useAuth } from "../auth";
import { buttonStyle, Card, ErrorText, useAction, useApi } from "../components";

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

interface CheckpointReport {
  valid: boolean | null;
  problem: string | null;
  checkpoints: { sequence: number; stored_at: string; matches: boolean }[];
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
            On its own, this check cannot detect removal of the newest entries or a rebuilt
            chain. Compare with checkpoints below.
          </p>
        </Card>
      )}
      <Checkpoints />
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

function Checkpoints() {
  const { user } = useAuth();
  const report = useApi<CheckpointReport>("/audit/checkpoints");
  const save = useAction();
  const data = report.data;

  return (
    <Card title="Blockchain checkpoints">
      <ErrorText message={report.error || save.error} />
      {data?.valid === null && <p className="text-sm">No checkpoints yet.</p>}
      {data?.valid === true && (
        <p className="text-sm text-green-700">The log matches every checkpoint.</p>
      )}
      {data?.problem && <p className="text-sm text-red-700">{data.problem}</p>}
      <ul className="my-2 text-sm">
        {data?.checkpoints.map((item) => (
          <li key={item.sequence}>
            Entry #{item.sequence} · {new Date(item.stored_at).toLocaleString()} ·{" "}
            {item.matches ? "matches" : "DOES NOT MATCH"}
          </li>
        ))}
      </ul>
      {user?.role === "admin" && data && (
        <button className={buttonStyle} disabled={save.busy}
          onClick={() =>
            save.run(async () => {
              await api.post("/audit/checkpoints");
              report.reload();
            })
          }>
          Save checkpoint
        </button>
      )}
    </Card>
  );
}