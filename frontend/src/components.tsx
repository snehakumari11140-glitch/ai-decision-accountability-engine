import { useCallback, useEffect, useState, type ReactNode } from "react";

import { api, errorMessage } from "./api";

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