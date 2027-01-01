import { useState, type FormEvent } from "react";

import { errorMessage } from "../api";
import { useAuth } from "../auth";
import { buttonStyle, ErrorText, inputStyle } from "../components";

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault(); // stop the browser reloading the page
    setBusy(true);
    setError("");
    try {
      await login(email, password);
    } catch (problem) {
      setError(errorMessage(problem));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto mt-20 max-w-sm space-y-3 p-4">
      <h1 className="text-xl font-semibold">AI Decision Accountability Engine</h1>
      <label className="block text-sm">
        Email
        <input className={inputStyle} type="email" required autoComplete="username"
          value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <label className="block text-sm">
        Password
        <input className={inputStyle} type="password" required autoComplete="current-password"
          value={password} onChange={(e) => setPassword(e.target.value)} />
      </label>
      <ErrorText message={error} />
      <button className={buttonStyle} disabled={busy}>
        {busy ? "Signing in..." : "Sign in"}
      </button>
    </form>
  );
}