"use client";

import { useState } from "react";
import { ApiFail, Unauthenticated } from "./api";

// Jalankan aksi async: tombol nonaktif saat berjalan, error server tampil, 401 kembali ke login.
export function useAction(onLoggedOut: () => void) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  async function run(fn: () => Promise<string | void>) {
    setBusy(true);
    setError("");
    setDone("");
    try {
      const msg = await fn();
      if (msg) setDone(msg);
      return true;
    } catch (err) {
      if (err instanceof Unauthenticated) onLoggedOut();
      else setError(err instanceof ApiFail ? err.message : "Tidak bisa terhubung ke server");
      return false;
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, done, run, setError };
}
