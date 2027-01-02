import { useState } from "react";
import { Link } from "react-router";

import { useAuth } from "../auth";
import { buttonStyle, ErrorText, useApi } from "../components";
import type { Decision } from "../types";

const PAGE_SIZE = 10;

export default function Decisions() {
  const { user } = useAuth();
  const canRecord = user?.role === "admin" || user?.role === "developer";
  const [offset, setOffset] = useState(0);
  const { data, error } = useApi<{ total: number; items: Decision[] }>(
    `/decisions?limit=${PAGE_SIZE}&offset=${offset}`,
  );

  return (
    <>
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Decisions</h1>
        {canRecord && <Link to="/decisions/new" className={buttonStyle}>Record a decision</Link>}
      </div>
      <ErrorText message={error} />
      {!data && !error && <p>Loading...</p>}
      {data?.total === 0 && <p>No decisions recorded yet.</p>}
      <ul className="divide-y rounded-lg border bg-white">
        {data?.items.map((decision) => (
          <li key={decision.id}>
            <Link to={`/decisions/${decision.id}`} className="block p-3 hover:bg-slate-50">
              <span className="font-medium">{decision.external_id}</span>
              <span className="block text-sm text-slate-500">
                {decision.decision_type} · {new Date(decision.decided_at).toLocaleString()}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {data && data.total > PAGE_SIZE && (
        <div className="flex gap-2">
          <button className={buttonStyle} disabled={offset === 0}
            onClick={() => setOffset(offset - PAGE_SIZE)}>
            Previous
          </button>
          <button className={buttonStyle} disabled={offset + PAGE_SIZE >= data.total}
            onClick={() => setOffset(offset + PAGE_SIZE)}>
            Next
          </button>
        </div>
      )}
    </>
  );
}