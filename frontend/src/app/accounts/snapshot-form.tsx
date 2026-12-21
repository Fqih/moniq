"use client";

import { useState, type FormEvent } from "react";
import { api, type Account } from "../api";
import { useAction } from "../use-action";
import { validateInteger } from "../validate";

type Props = { accounts: Account[]; onSaved: () => Promise<void>; onLoggedOut: () => void };

export function SnapshotForm({ accounts, onSaved, onLoggedOut }: Props) {
  const [accountId, setAccountId] = useState("");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const err = !accountId ? "Pilih akun" : validateInteger(amount);
    setFieldError(err ?? "");
    if (err) return;
    const ok = await act.run(async () => {
      await api(`/accounts/${accountId}/snapshots`, {
        method: "POST",
        body: { real_amount: Number(amount), note: note.trim() || null },
      });
      return "Snapshot tersimpan";
    });
    if (ok) {
      setAmount("");
      setNote("");
      await onSaved();
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <h2>Snapshot saldo riil</h2>
      <label htmlFor="snap-account">Akun</label>
      <select id="snap-account" value={accountId} onChange={(e) => setAccountId(e.target.value)}>
        <option value="">Pilih akun</option>
        {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <label htmlFor="snap-amount">Saldo riil (Rp; utang SPayLater positif)</label>
      <input id="snap-amount" inputMode="numeric" autoComplete="off" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <label htmlFor="snap-note">Catatan</label>
      <input id="snap-note" autoComplete="off" value={note} onChange={(e) => setNote(e.target.value)} />
      <button type="submit" disabled={act.busy}>{act.busy ? "Menyimpan..." : "Simpan snapshot"}</button>
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </form>
  );
}
