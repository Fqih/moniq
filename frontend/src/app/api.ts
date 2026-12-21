export class Unauthenticated extends Error {}

export class ApiFail extends Error {
  constructor(message: string, public fields: Record<string, string> = {}) {
    super(message);
  }
}

// Semua panggilan: satu origin, tanpa cache. Respons tidak disimpan di storage mana pun.
export async function api<T>(path: string, init: { method?: string; body?: unknown } = {}): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    method: init.method ?? "GET",
    cache: "no-store",
    credentials: "same-origin",
    headers: init.body === undefined ? undefined : { "Content-Type": "application/json" },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  const data = await res.json().catch(() => null);
  if (res.status === 401 && path !== "/auth/login") throw new Unauthenticated();
  if (!res.ok) {
    const err = data?.error;
    throw new ApiFail(err?.message ?? "Permintaan gagal", err?.fields ?? {});
  }
  return data as T;
}

export type Snapshot = { id: number; real_amount: number; checked_at: string; note: string | null };
export type Account = {
  id: number;
  name: string;
  type: string;
  balance: number;
  last_snapshot?: Snapshot | null;
  snapshot_stale?: boolean;
};
export type Category = { id: number; name: string };
export type Overview = {
  accounts: Account[];
  categories: Category[];
  cash_available: number;
  liabilities_total: number;
};
