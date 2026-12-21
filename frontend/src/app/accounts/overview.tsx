import type { Overview as Data } from "../api";

export const rupiah = new Intl.NumberFormat("id-ID");

// Pengingat snapshot hanya di sini (halaman akun), tidak di rute capture "/".
export function Overview({ data }: { data: Data }) {
  return (
    <section>
      <ul className="list">
        {data.accounts.map((a) => (
          <li key={a.id}>
            <strong>{a.name}</strong>: Rp {rupiah.format(a.balance)}
            {a.type === "liability" && " (utang)"}
            {a.snapshot_stale && (
              <p className="warn" role="status">
                {a.last_snapshot ? "Snapshot saldo sudah lebih dari 7 hari." : "Belum ada snapshot saldo."} Cek saldo riil dan catat.
              </p>
            )}
            {a.last_snapshot && (
              <small> · cek terakhir Rp {rupiah.format(a.last_snapshot.real_amount)} ({new Date(a.last_snapshot.checked_at).toLocaleDateString("id-ID")})</small>
            )}
          </li>
        ))}
      </ul>
      <p>Kas tersedia: <strong>Rp {rupiah.format(data.cash_available)}</strong></p>
      <p>Total utang SPayLater: <strong>Rp {rupiah.format(data.liabilities_total)}</strong></p>
    </section>
  );
}
