"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, ApiFail, Unauthenticated, type Account } from "../api";
import { useAction } from "../use-action";
import { rupiah } from "./overview";

type Recon = { snapshot_id: number; real_amount: number; checked_at: string; book_balance: number; difference: number };
type Txn = { id: number; occurred_at: string; kind: string; amount: number; status: string };

type Props = { account: Account; onChanged: () => Promise<void>; onLoggedOut: () => void };

// Alur: lihat selisih -> cari transaksi hilang -> baru sesuaikan (FR-5). Tidak ada penutupan otomatis.
export function Reconcile({ account, onChanged, onLoggedOut }: Props) {
  const [recon, setRecon] = useState<Recon | null>(null);
  const [txns, setTxns] = useState<Txn[] | null>(null);
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [fieldError, setFieldError] = useState("");
  const act = useAction(onLoggedOut);

  const load = useCallback(async () => {
    try {
      setRecon(await api<Recon>(`/accounts/${account.id}/reconciliation`));
    } catch (err) {
      if (err instanceof Unauthenticated) onLoggedOut();
      else if (!(err instanceof ApiFail)) setRecon(null);
    }
  }, [account.id, onLoggedOut]);

  useEffect(() => {
    load();
  }, [load, account.last_snapshot?.id]);

  if (!recon) return null;

  async function showTxns() {
    await act.run(async () => {
      const r = await api<{ transactions: Txn[] }>(`/transactions?account_id=${account.id}&limit=50`);
      setTxns(r.transactions);
    });
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    const err = !reason.trim() ? "Isi alasan penyesuaian" : !confirmed ? "Centang konfirmasi" : "";
    setFieldError(err);
    if (err || !recon) return;
    const ok = await act.run(async () => {
      await api(`/accounts/${account.id}/adjustments`, {
        method: "POST",
        body: { snapshot_id: recon.snapshot_id, reason: reason.trim(), confirm: true, expected_diff: recon.difference },
      });
      return "Penyesuaian dicatat";
    });
    if (ok) {
      setReason("");
      setConfirmed(false);
      await Promise.all([load(), onChanged()]);
    } else {
      await load(); // 409 data basi: tampilkan selisih terbaru
    }
  }

  return (
    <section>
      <h3>{account.name}: rekonsiliasi</h3>
      <p>
        Saldo riil Rp {rupiah.format(recon.real_amount)} ({new Date(recon.checked_at).toLocaleString("id-ID")}) · saldo buku Rp{" "}
        {rupiah.format(recon.book_balance)} · selisih <strong>Rp {rupiah.format(recon.difference)}</strong>
      </p>
      <button type="button" onClick={showTxns} disabled={act.busy}>Cari transaksi hilang</button>
      {txns && (
        <ul className="list">
          {txns.length === 0 && <li>Belum ada transaksi.</li>}
          {txns.map((t) => (
            <li key={t.id}>
              {new Date(t.occurred_at).toLocaleDateString("id-ID")} · {t.kind} · Rp {rupiah.format(t.amount)} · {t.status}
            </li>
          ))}
        </ul>
      )}
      {recon.difference !== 0 && (
        <form onSubmit={submit} noValidate>
          <label htmlFor={`reason-${account.id}`}>Alasan penyesuaian</label>
          <input id={`reason-${account.id}`} autoComplete="off" value={reason} onChange={(e) => setReason(e.target.value)} />
          <label className="chip">
            <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
            <span>Saya sudah mencari transaksi hilang; sesuaikan selisih Rp {rupiah.format(recon.difference)}</span>
          </label>
          <button type="submit" disabled={act.busy}>{act.busy ? "Memproses..." : "Sesuaikan"}</button>
        </form>
      )}
      {(fieldError || act.error) && <p className="error" role="alert">{fieldError || act.error}</p>}
      {act.done && <p className="ok" role="status">{act.done}</p>}
    </section>
  );
}
