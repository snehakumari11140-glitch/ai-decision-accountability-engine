import { api } from "../api";
import { useAuth } from "../auth";
import {
  buttonStyle, Card, ErrorText, Field, Form, inputStyle, useAction, useApi,
} from "../components";
import { parseValue } from "../forms";
import type { Policy } from "../types";

export default function Policies() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const policies = useApi<Policy[]>("/policies");
  const toggle = useAction();

  return (
    <>
      <h1 className="text-xl font-semibold">Policies</h1>
      <ErrorText message={policies.error || toggle.error} />
      {policies.data?.length === 0 && <p>No policies yet.</p>}
      <ul className="divide-y rounded-lg border bg-white text-sm">
        {policies.data?.map((policy) => (
          <li key={policy.id} className="flex items-center justify-between gap-3 p-3">
            <div>
              <b>{policy.name}</b> {!policy.is_active && "(switched off)"}
              <span className="block text-slate-500">
                {policy.decision_type}: {policy.field_name ?? policy.source} {policy.operator}{" "}
                {JSON.stringify(policy.value)} → {policy.effect}
              </span>
            </div>
            {isAdmin && (
              <button className={buttonStyle} disabled={toggle.busy}
                onClick={() =>
                  toggle.run(async () => {
                    await api.patch(`/policies/${policy.id}`, { is_active: !policy.is_active });
                    policies.reload();
                  })
                }>
                {policy.is_active ? "Switch off" : "Switch on"}
              </button>
            )}
          </li>
        ))}
      </ul>

      {isAdmin && (
        <Card title="New policy">
          <Form button="Create policy"
            onSave={async (values) => {
              await api.post("/policies", {
                name: values.name,
                decision_type: values.decision_type,
                source: values.source,
                field_name: values.source === "confidence" ? null : values.field_name,
                operator: values.operator,
                value: parseValue(values.value, values.value_type),
                effect: values.effect,
              });
              policies.reload();
            }}>
            <Field label="Name">
              <input name="name" className={inputStyle} required maxLength={100} />
            </Field>
            <Field label="Decision type">
              <input name="decision_type" className={inputStyle} required maxLength={100} />
            </Field>
            <Field label="Check the">
              <select name="source" className={inputStyle}>
                <option value="input">Input</option>
                <option value="output">Output</option>
                <option value="confidence">Confidence</option>
              </select>
            </Field>
            <Field label="Field name (leave empty for confidence)">
              <input name="field_name" className={inputStyle} maxLength={100} />
            </Field>
            <Field label="Comparison">
              <select name="operator" className={inputStyle}>
                <option value="gt">greater than</option>
                <option value="gte">greater than or equal to</option>
                <option value="lt">less than</option>
                <option value="lte">less than or equal to</option>
                <option value="eq">equal to</option>
                <option value="ne">not equal to</option>
              </select>
            </Field>
            <Field label="Value type">
              <select name="value_type" className={inputStyle}>
                <option value="number">Number</option>
                <option value="text">Text</option>
                <option value="boolean">True or false</option>
              </select>
            </Field>
            <Field label="Value">
              <input name="value" className={inputStyle} required maxLength={200} />
            </Field>
            <Field label="When it matches">
              <select name="effect" className={inputStyle}>
                <option value="require_approval">Require approval</option>
                <option value="violation">Mark as violation</option>
              </select>
            </Field>
          </Form>
        </Card>
      )}
    </>
  );
}