import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

import { api, clearToken, getToken, setToken } from "./api";
import type { User } from "./types";

interface Auth {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  // After a page refresh, ask the server who the saved token belongs to.
  useEffect(() => {
    if (!getToken()) return;
    api
      .get<User>("/auth/me")
      .then((response) => setUser(response.data))
      .catch(() => clearToken())
      .finally(() => setLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const form = new URLSearchParams({ username: email, password });
    const token = await api.post<{ access_token: string }>("/auth/login", form);
    setToken(token.data.access_token);
    setUser((await api.get<User>("/auth/me")).data);
  }

  function logout() {
    clearToken();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth needs AuthProvider");
  return auth;
}