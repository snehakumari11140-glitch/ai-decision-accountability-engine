import { useNavigate } from "react-router";

import { api } from "../api";
import { useAuth } from "../auth";
import { Card, ErrorText, Field, Form, inputStyle, useApi } from "../components";
import { parseObject } from "../forms";
import type { Decision, ModelVersion } from "../types";

export default function NewDecision() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const models = useApi<ModelVersion[]>("/model-versions");

  if (user?.role !== "admin" && user?.role !== "developer") {
    return <p>Only admins and developers can record decisions.</p>;
  }

  return (
    <>
      <h1 className="text-xl font-semibold">Record a decision</h1>
      <ErrorText message={models.error} />

      <Card title="Model version">
        <details open={models.data?.length === 0}>
          <summary className="cursor-pointer text-sm text-indigo-700">
            Register a new model version
          </summary>
          <Form button="Register model"
            onSave={async (values) => {
              await api.post("/model-versions", values);
              models.reload();
            }}>
            <Field label="Model name">
              <input name="model_name" className={inputStyle} required maxLength={100} />
            </Field>
            <Field label="Version">
              <input name="version" className={inputStyle} required maxLength={50} />
            </Field>
            <Field label="Provider">
              <input name="provider" className={inputStyle} required maxLength={100} />
            </Field>
          </Form>
        </details>
      </Card>

      <Card title="Decision">
        <Form button="Record decision"
          onSave={async (values) => {
            const response = await api.post<Decision>("/decisions", {
              external_id: values.external_id,
              model_version_id: values.model_version_id,
              decision_type: values.decision_type,
              input_data: parseObject(values.input_data, "Input"),
              output_data: parseObject(values.output_data, "Output"),
              confidence: values.confidence ? Number(values.confidence) : null,
              reported_explanation: values.reported_explanation.trim() || null,
              decided_at: new Date(values.decided_at).toISOString(),
            });
            navigate(`/decisions/${response.data.id}`);
          }}>
          <Field label="Model version">
            <select name="model_version_id" className={inputStyle} required>
              {models.data?.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.model_name} {model.version}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Your reference ID">
            <input name="external_id" className={inputStyle} required maxLength={100} />
          </Field>
          <Field label="Decision type">
            <input name="decision_type" className={inputStyle} required maxLength={100}
              placeholder="loan_approval" />
          </Field>
          <Field label="Input (JSON)">
            <textarea name="input_data" className={inputStyle} required
              placeholder='{"loan_amount": 1500000}' />
          </Field>
          <Field label="Output (JSON)">
            <textarea name="output_data" className={inputStyle} required
              placeholder='{"result": "approved"}' />
          </Field>
          <Field label="Confidence, 0 to 1 (optional)">
            <input name="confidence" className={inputStyle} type="number" min="0" max="1"
              step="any" />
          </Field>
          <Field label="Explanation from the source system (optional)">
            <textarea name="reported_explanation" className={inputStyle} maxLength={5000} />
          </Field>
          <Field label="Decided at">
            <input name="decided_at" className={inputStyle} type="datetime-local" required />
          </Field>
        </Form>
      </Card>
    </>
  );
}