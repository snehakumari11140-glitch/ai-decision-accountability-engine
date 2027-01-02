import { api } from "./api";
import { Field, Form, inputStyle } from "./components";

export default function EvidenceForm({ url, onAdded }: { url: string; onAdded: () => void }) {
  return (
    <details className="mt-3">
      <summary className="cursor-pointer text-sm text-indigo-700">Add evidence</summary>
      <Form button="Add evidence"
        onSave={async (values) => {
          await api.post(url, values);
          onAdded();
        }}>
        <Field label="Title">
          <input name="title" className={inputStyle} required maxLength={200} />
        </Field>
        <Field label="Type">
          <select name="evidence_type" className={inputStyle}>
            <option value="document">Document</option>
            <option value="data">Data</option>
            <option value="note">Note</option>
          </select>
        </Field>
        <Field label="Content">
          <textarea name="content" className={inputStyle} required maxLength={20000} />
        </Field>
        <p className="text-xs text-slate-500">Evidence cannot be edited or deleted here.</p>
      </Form>
    </details>
  );
}