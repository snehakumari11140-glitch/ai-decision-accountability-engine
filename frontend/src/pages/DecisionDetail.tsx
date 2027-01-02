import { useState, type FormEvent } from "react";
import { useParams } from "react-router";

import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { buttonStyle, Card, ErrorText, inputStyle, Json, useApi } from "../components";
import EvidenceForm from "../EvidenceForm";
import type { Decision, Evaluation, Evidence, Explanation, Review } from "../types";

export default function DecisionDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const base = `/decisions/${encodeURIComponent(id ?? "")}`;

  const decision = useApi<Decision>(base);
  const evaluations = useApi<Evaluation[]>(`${base}/evaluations`);
  const evidence = useApi<Evidence[]>(`${base}/evidence`);
  const explanations = useApi<Explanation[]>(`${base}/explanations`);
  const review = useApi<Review>(`${base}/review`);

  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(path: string, body: unknown, reload: () => void) {
    setBusy(true);
    setError("");
    try {
      await api.post(`${base}/${path}`, body);
      reload();
    } catch (problem) {
      setError(errorMessage(problem));
    } finally {
      setBusy(false);
    }
  }

  if (!decision.data) {
    return decision.error ? <ErrorText message={decision.error} /> : <p>Loading...</p>;
  }
  const d = decision.data;
  const canEvaluate = user?.role === "admin" || user?.role === "developer";
  const canExplain = canEvaluate || user?.role === "reviewer";
  const canReview = user?.role === "admin" || user?.role === "reviewer";

  return (
    <>
      <h1 className="text-xl font-semibold">{d.external_id}</h1>
      <p className="text-sm text-slate-500">
        {d.decision_type} · {d.model_version.model_name} {d.model_version.version} · confidence{" "}
        {d.confidence ?? "not reported"}
      </p>
      <ErrorText message={error} />

      <Card title="Recorded input and output">
        <Json value={{ input: d.input_data, output: d.output_data }} />
        {d.reported_explanation && (
          <p className="mt-2 text-sm">
            Reported by the source system (not verified): {d.reported_explanation}
          </p>
        )}
      </Card>

      <Card title="Policy checks">
        <ErrorText message={evaluations.error} />
        {evaluations.data?.map((evaluation) => (
          <div key={evaluation.id} className="mb-2 text-sm">
            <b>{evaluation.outcome}</b> · {new Date(evaluation.created_at).toLocaleString()}
            <ul className="ml-4 list-disc">
              {evaluation.results.map((result, index) => (
                <li key={index}>
                  {result.policy_name}: {result.status} (actual {String(result.actual)})
                </li>
              ))}
            </ul>
          </div>
        ))}
        {canEvaluate && (
          <button className={buttonStyle} disabled={busy}
            onClick={() => send("evaluations", undefined, evaluations.reload)}>
            Run policy check
          </button>
        )}
      </Card>

      <Card title="Evidence">
        <ErrorText message={evidence.error} />
        {evidence.data?.length === 0 && <p className="text-sm">No evidence attached.</p>}
        {evidence.data?.map((item) => (
          <div key={item.id} className="mb-2 text-sm">
            <b>{item.title}</b>{" "}
            {item.fingerprint_matches ? "(content matches its fingerprint)" : "(CONTENT CHANGED)"}
            <p className="whitespace-pre-wrap">{item.content}</p>
          </div>
        ))}
        {canEvaluate && <EvidenceForm url={`${base}/evidence`} onAdded={evidence.reload} />}
      </Card>

      <Card title="AI explanation">
        <ErrorText message={explanations.error} />
        {explanations.data?.map((item) => (
          <div key={item.id} className="mb-3 text-sm">
            <p className="text-amber-700">{item.notice}</p>
            <p>{item.content.summary}</p>
            <ul className="ml-4 list-disc">
              {item.content.factors.map((factor, index) => (
                <li key={index}>{factor.field}: {factor.relevance}</li>
              ))}
            </ul>
            {item.content.missing_information.length > 0 && (
              <p>Missing: {item.content.missing_information.join(", ")}</p>
            )}
            {item.fields_not_in_input.length > 0 && (
              <p className="text-red-700">
                Cites fields that are not in the input: {item.fields_not_in_input.join(", ")}
              </p>
            )}
          </div>
        ))}
        {canExplain && (
          <button className={buttonStyle} disabled={busy}
            onClick={() => send("explanations", undefined, explanations.reload)}>
            Generate explanation
          </button>
        )}
      </Card>

      <Card title="Human review">
        {review.data ? (
          <div className="text-sm">
            <p><b>{review.data.action}</b>: {review.data.reason}</p>
            {review.data.override_output && <Json value={review.data.override_output} />}
          </div>
        ) : (
          <>
            <p className="mb-2 text-sm">{review.error}</p>
            {canReview && (
              <ReviewForm busy={busy}
                onSubmit={(body) => send("review", body, review.reload)} />
            )}
          </>
        )}
      </Card>
    </>
  );
}

function ReviewForm({ busy, onSubmit }: { busy: boolean; onSubmit: (body: unknown) => void }) {
  const [action, setAction] = useState("approve");
  const [reason, setReason] = useState("");
  const [output, setOutput] = useState('{"result": "rejected"}');
  const [error, setError] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (action !== "override") return onSubmit({ action, reason });
    try {
      onSubmit({ action, reason, override_output: JSON.parse(output) });
    } catch {
      setError("The new output is not valid JSON");
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2">
      <label className="block text-sm">
        Action
        <select className={inputStyle} value={action} onChange={(e) => setAction(e.target.value)}>
          <option value="approve">Approve</option>
          <option value="reject">Reject</option>
          <option value="override">Override</option>
        </select>
      </label>
      <label className="block text-sm">
        Reason (at least 10 characters)
        <textarea className={inputStyle} required minLength={10} maxLength={2000}
          value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      {action === "override" && (
        <label className="block text-sm">
          New output (JSON)
          <textarea className={inputStyle} value={output}
            onChange={(e) => setOutput(e.target.value)} />
        </label>
      )}
      <ErrorText message={error} />
      <button className={buttonStyle} disabled={busy}>Submit review</button>
    </form>
  );
}