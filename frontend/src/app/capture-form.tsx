"use client";

import { useState, type FormEvent } from "react";
import { api, ApiFail, Unauthenticated, type Account, type Category } from "./api";
import { validateAmount } from "./validate";

const rupiah = new Intl.NumberFormat("id-ID");

type Props = {
  accounts: Account[];
  categories: Category[];
  onSaved: () => void;
  onLoggedOut: () => void;
};

export function CaptureForm({ accounts, categories, onSaved, onLoggedOut }: Props) {
  const [amount, setAmount] = useState("");
  const [accountId, setAccountId] = useState<number | null>(null);
  const [merchant, setMerchant] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [errors, setErrors] = useState<{ amount?: string; account?: string; form?: string }>({});
  const [saving, setSaving] = useState(false);
  const [confirmation, setConfirmation] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const next = {
      amount: validateAmount(amount) ?? undefined,
      account: accountId === null ? "Pilih akun" : undefined,
    };
    setErrors(next);
    setConfirmation("");
    if (next.amount || next.account) return;

    setSaving(true);
    try {
      await api("/transactions", {
        method: "POST",
        body: {
          amount: Number(amount),
          account_id: accountId,
          merchant: merchant.trim() || null,
          category_id: categoryId ? Number(categoryId) : null,
        },
      });
      setConfirmation(`Tersimpan: Rp ${rupiah.format(Number(amount))}`);
      setAmount("");
      setAccountId(null);
      setMerchant("");
      setCategoryId("");
      onSaved();
    } catch (err) {
      if (err instanceof Unauthenticated) return onLoggedOut();
      if (err instanceof ApiFail) {
        setErrors({ amount: err.fields.amount, account: err.fields.account_id, form: err.message });
      } else {
        setErrors({ form: "Tidak bisa terhubung ke server" });
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      <label htmlFor="amount">Nominal (Rp)</label>
      <input
        id="amount"
        inputMode="numeric"
        autoComplete="off"
        autoFocus
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
        aria-invalid={Boolean(errors.amount)}
      />
      {errors.amount && <p className="error" role="alert">{errors.amount}</p>}

      <fieldset>
        <legend>Akun</legend>
        <div className="chips">
          {accounts.filter((a) => a.type === "asset").map((a) => (
            <label key={a.id} className="chip">
              <input
                type="radio"
                name="account"
                value={a.id}
                checked={accountId === a.id}
                onChange={() => setAccountId(a.id)}
              />
              <span>{a.name}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {errors.account && <p className="error" role="alert">{errors.account}</p>}

      <label htmlFor="merchant">Merchant / catatan</label>
      <input
        id="merchant"
        autoComplete="off"
        value={merchant}
        onChange={(e) => setMerchant(e.target.value)}
      />

      <label htmlFor="category">Kategori</label>
      <select id="category" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
        <option value="">Tanpa kategori</option>
        {categories.filter((c) => c.name !== "uncategorized").map((c) => (
          <option key={c.id} value={c.id}>{c.name}</option>
        ))}
      </select>

      <button type="submit" disabled={saving}>{saving ? "Menyimpan..." : "Simpan"}</button>
      {errors.form && <p className="error" role="alert">{errors.form}</p>}
      {confirmation && <p className="ok" role="status">{confirmation}</p>}
    </form>
  );
}
