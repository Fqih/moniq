"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { api, Unauthenticated, type Account, type Category, type Overview } from "./api";
import { LoginForm } from "./login-form";

type View = { state: "loading" } | { state: "login" } | { state: "error" } | { state: "ready"; data: Overview };

type Props = { children: (data: Overview, reload: () => Promise<void>, logout: () => void) => ReactNode };

// Data hanya di state React (memori). Tidak ada localStorage, sessionStorage, atau IndexedDB.
export function Gate({ children }: Props) {
  const [view, setView] = useState<View>({ state: "loading" });

  const load = useCallback(async () => {
    try {
      const [acc, cat] = await Promise.all([
        api<{ accounts: Account[]; cash_available: number; liabilities_total: number }>("/accounts"),
        api<{ categories: Category[] }>("/categories"),
      ]);
      setView({ state: "ready", data: { ...acc, categories: cat.categories } });
    } catch (err) {
      setView({ state: err instanceof Unauthenticated ? "login" : "error" });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (view.state === "loading") return <p>Memuat...</p>;
  if (view.state === "error") {
    return (
      <>
        <p className="error" role="alert">Tidak bisa terhubung ke server.</p>
        <button type="button" onClick={load}>Coba lagi</button>
      </>
    );
  }
  if (view.state === "login") return <LoginForm onDone={load} />;
  return <>{children(view.data, load, () => setView({ state: "login" }))}</>;
}
