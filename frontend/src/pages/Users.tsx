import { api } from "../api";
import { useAuth } from "../auth";
import {
  buttonStyle, Card, ErrorText, Field, Form, inputStyle, useAction, useApi,
} from "../components";
import type { User } from "../types";

const ROLES = ["admin", "developer", "reviewer", "auditor"];
const roleOptions = ROLES.map((role) => <option key={role}>{role}</option>);

export default function Users() {
  const { user: me } = useAuth();
  const isAdmin = me?.role === "admin";
  const users = useApi<User[]>("/users");
  const change = useAction();

  function update(id: string, body: { role?: string; is_active?: boolean }) {
    void change.run(async () => {
      await api.patch(`/users/${id}`, body);
      users.reload();
    });
  }

  return (
    <>
      <h1 className="text-xl font-semibold">Users</h1>
      <ErrorText message={users.error || change.error} />
      <ul className="divide-y rounded-lg border bg-white text-sm">
        {users.data?.map((user) => (
          <li key={user.id} className="flex flex-wrap items-center gap-3 p-3">
            <div className="mr-auto">
              <b>{user.full_name}</b> {!user.is_active && "(deactivated)"}
              <span className="block text-slate-500">{user.email} · {user.role}</span>
            </div>
            {isAdmin && user.id !== me?.id && (
              <>
                <select aria-label={`Role of ${user.full_name}`} value={user.role}
                  className="rounded border border-slate-300 bg-white px-2 py-1"
                  disabled={change.busy}
                  onChange={(e) => update(user.id, { role: e.target.value })}>
                  {roleOptions}
                </select>
                <button className={buttonStyle} disabled={change.busy}
                  onClick={() => update(user.id, { is_active: !user.is_active })}>
                  {user.is_active ? "Deactivate" : "Activate"}
                </button>
              </>
            )}
          </li>
        ))}
      </ul>

      {isAdmin && (
        <Card title="New user">
          <Form button="Create user"
            onSave={async (values) => {
              await api.post("/users", values);
              users.reload();
            }}>
            <Field label="Full name">
              <input name="full_name" className={inputStyle} required maxLength={200} />
            </Field>
            <Field label="Email">
              <input name="email" className={inputStyle} type="email" required
                autoComplete="off" />
            </Field>
            <Field label="Password (at least 12 characters)">
              <input name="password" className={inputStyle} type="password" required
                minLength={12} maxLength={128} autoComplete="new-password" />
            </Field>
            <Field label="Role">
              <select name="role" className={inputStyle} defaultValue="developer">
                {roleOptions}
              </select>
            </Field>
          </Form>
        </Card>
      )}
    </>
  );
}