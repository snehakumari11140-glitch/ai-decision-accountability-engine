import { Link } from "react-router";

import { ErrorText, useApi } from "../components";
import type { Decision } from "../types";

export default function Reviews() {
  const { data, error } = useApi<{ outcome: string; decision: Decision }[]>(
    "/reviews/pending?limit=100",
  );

  return (
    <>
      <h1 className="text-xl font-semibold">Waiting for review</h1>
      <ErrorText message={error} />
      {!data && !error && <p>Loading...</p>}
      {data?.length === 0 && <p>Nothing is waiting.</p>}
      <ul className="divide-y rounded-lg border bg-white">
        {data?.map(({ outcome, decision }) => (
          <li key={decision.id}>
            <Link to={`/decisions/${decision.id}`} className="block p-3 hover:bg-slate-50">
              <span className="font-medium">{decision.external_id}</span>
              <span className="block text-sm text-slate-500">{outcome}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}