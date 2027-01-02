import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";

import { api, errorMessage } from "./api";
import { InputError } from "./forms";

export const buttonStyle =
  "rounded bg-indigo-600 px-4 py-2 text-sm text-white hover:bg-indigo-700 disabled:opacity-50";
export const inputStyle = "w-full rounded border border-slate-300 bg-white px-3 py-2";

/** Load data from the API, with an error message and a way to reload. */
export function useApi<T>(url: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    setError("");
    api
      .get<T>(url)
      .then((response) => setData(response.data))
      .catch((problem) => setError(errorMessage(problem)));
  }, [url]);

  useEffect(reload, [reload]);

  return { data, error, reload };
}

/** Run a change, tracking whether it is busy and what went wrong. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (problem) {
      setError(problem instanceof InputError ? problem.message : errorMessage(problem));
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, run };
}

/** A form that hands over its named fields and clears itself after success. */
export function Form({
  button,
  onSave,
  children,
}: {
  button: string;
  onSave: (values: Record<string, string>) => Promise<void>;
  children: ReactNode;
}) {
  const { busy, error, run } = useAction();

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as Record<string, string>;
    void run(async () => {
      await onSave(values);
      form.reset();
    });
  }

  return (
    <form onSubmit={submit} className="space-y-2">
      {children}
      <ErrorText message={error} />
      <button className={buttonStyle} disabled={busy}>
        {busy ? "Saving..." : button}
      </button>
    </form>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block text-sm">
      {label}
      {children}
    </label>
  );
}

export function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4">
      <h2 className="mb-2 font-semibold">{title}</h2>
      {children}
    </section>
  );
}

export function ErrorText({ message }: { message: string }) {
  return message ? (
    <p role="alert" className="my-2 text-sm text-red-700">
      {message}
    </p>
  ) : null;
}

export function Json({ value }: { value: unknown }) {
  return (
    <pre className="overflow-x-auto rounded bg-slate-100 p-3 text-xs">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}