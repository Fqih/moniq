"use client";

import { useState, type FormEvent } from "react";
import { api } from "../api";
import { useAction } from "../use-action";

type Props = { onSaved: () => Promise<void>; onLoggedOut: () => void };

export function CategoryForm({ onSaved, onLoggedOut }: Props) {
  const [name, setName] = useState("");
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const trimmed = name.trim();
    const err = !trimmed ? "Isi nama kategori" : trimmed.length > 60 ? "Maksimal 60 karakter" : "";
    setFieldError(err);
    if (err) return;
    const ok = await act.run(async () => {
      await api("/categories", { method: "POST", body: { name: trimmed } });
      return "Kategori dibuat";
    });
    if (ok) {
      setName("");
      await onSaved();
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <h2>Kategori baru</h2>
      <label htmlFor="cat-name">Nama</label>
      <input id="cat-name" autoComplete="off" value={name} onChange={(e) => setName(e.target.value)} />
      <button type="submit" disabled={act.busy}>{act.busy ? "Menyimpan..." : "Buat kategori"}</button>
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </form>
  );
}
