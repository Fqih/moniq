"use client";

import { useState, type FormEvent } from "react";
import { api, type Account } from "../api";
import { useAction } from "../use-action";
import { validateAmount } from "../validate";

type Props = { accounts: Account[]; onSaved: () => Promise<void>; onLoggedOut: () => void };

export function PaymentForm({ accounts, onSaved, onLoggedOut }: Props) {
  const assets = accounts.filter((a) => a.type === "asset");
  const [from, setFrom] = useState("");
  const [amount, setAmount] = useState("");
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const err = !from ? "Pilih akun kas" : validateAmount(amount);
    setFieldError(err ?? "");
    if (err) return;
    // 409 "melebihi utang tercatat" tampil lewat act.error (pesan dari server)
    const ok = await act.run(async () => {
      await api("/liability-payments", { method: "POST", body: { from_account_id: Number(from), amount: Number(amount) } });
      return "Pembayaran SPayLater tersimpan";
    });
    if (ok) {
      setAmount("");
      await onSaved();
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <h2>Bayar SPayLater</h2>
      <label htmlFor="pay-from">Dari akun</label>
      <select id="pay-from" value={from} onChange={(e) => setFrom(e.target.value)}>
        <option value="">Pilih akun</option>
        {assets.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <label htmlFor="pay-amount">Nominal (Rp)</label>
      <input id="pay-amount" inputMode="numeric" autoComplete="off" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <button type="submit" disabled={act.busy}>{act.busy ? "Menyimpan..." : "Bayar"}</button>
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </form>
  );
}
