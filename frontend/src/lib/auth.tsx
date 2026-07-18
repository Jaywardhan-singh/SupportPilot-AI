"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, type User } from "@/lib/api";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function persistSession(accessToken: string, user: User, setToken: (t: string) => void, setUser: (u: User) => void) {
  localStorage.setItem("sp_token", accessToken);
  setToken(accessToken);
  setUser(user);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const t = localStorage.getItem("sp_token");
    if (!t) {
      setLoading(false);
      return;
    }
    setToken(t);
    api
      .me()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem("sp_token");
        setToken(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      loading,
      async login(email, password) {
        const res = await api.login(email, password);
        persistSession(res.access_token, res.user, setToken, setUser);
      },
      async signup(fullName, email, password) {
        const res = await api.signup(fullName, email, password);
        persistSession(res.access_token, res.user, setToken, setUser);
      },
      logout() {
        localStorage.removeItem("sp_token");
        setToken(null);
        setUser(null);
      },
    }),
    [user, token, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
