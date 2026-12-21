"use client";

import { useState, type FormEvent } from "react";
import { api, type Account } from "../api";
import { useAction } from "../use-action";
import { validateAmount } from "../validate";

type Props = { accounts: Account[]; onSaved: () => Promise<void>; onLoggedOut: () => void };

export function TransferForm({ accounts, onSaved, onLoggedOut }: Props) {
  const assets = accounts.filter((a) => a.type === "asset");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [amount, setAmount] = useState("");
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const err = !from || !to ? "Pilih akun asal dan tujuan" : from === to ? "Akun asal dan tujuan harus beda" : validateAmount(amount);
    setFieldError(err ?? "");
    if (err) return;
    const ok = await act.run(async () => {
      await api("/transfers", {
        method: "POST",
        body: { from_account_id: Number(from), to_account_id: Number(to), amount: Number(amount) },
      });
      return "Transfer tersimpan";
    });
    if (ok) {
      setAmount("");
      await onSaved();
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <h2>Transfer antar akun</h2>
      <label htmlFor="tf-from">Dari</label>
      <select id="tf-from" value={from} onChange={(e) => setFrom(e.target.value)}>
        <option value="">Pilih akun</option>
        {assets.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <label htmlFor="tf-to">Ke</label>
      <select id="tf-to" value={to} onChange={(e) => setTo(e.target.value)}>
        <option value="">Pilih akun</option>
        {assets.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <label htmlFor="tf-amount">Nominal (Rp)</label>
      <input id="tf-amount" inputMode="numeric" autoComplete="off" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <button type="submit" disabled={act.busy}>{act.busy ? "Menyimpan..." : "Transfer"}</button>
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </form>
  );
}
