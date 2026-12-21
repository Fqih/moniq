"use client";

import { useState, type FormEvent } from "react";
import { api, type Account } from "../api";
import { useAction } from "../use-action";
import { validateAmount } from "../validate";

type Props = { accounts: Account[]; onSaved: () => Promise<void>; onLoggedOut: () => void };

export function OpeningForm({ accounts, onSaved, onLoggedOut }: Props) {
  const [accountId, setAccountId] = useState("");
  const [amount, setAmount] = useState("");
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const err = !accountId ? "Pilih akun" : validateAmount(amount);
    setFieldError(err ?? "");
    if (err) return;
    const ok = await act.run(async () => {
      await api(`/accounts/${accountId}/opening-balance`, { method: "POST", body: { amount: Number(amount) } });
      return "Saldo awal tersimpan";
    });
    if (ok) {
      setAmount("");
      await onSaved();
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <h2>Saldo awal</h2>
      <label htmlFor="open-account">Akun</label>
      <select id="open-account" value={accountId} onChange={(e) => setAccountId(e.target.value)}>
        <option value="">Pilih akun</option>
        {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <label htmlFor="open-amount">Nominal (Rp; utang SPayLater = jumlah utang)</label>
      <input id="open-amount" inputMode="numeric" autoComplete="off" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <button type="submit" disabled={act.busy}>{act.busy ? "Menyimpan..." : "Simpan saldo awal"}</button>
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </form>
  );
}
