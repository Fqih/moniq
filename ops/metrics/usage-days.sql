-- Metrik kebiasaan (BRD): jumlah hari berbeda (tanggal Asia/Jakarta) dalam 7 hari terakhir (hari ini + 6 sebelumnya)
-- yang punya pencatatan manual pengeluaran. Target: >= 5. Dasar: transactions.created_at (AT-4).
-- Transfer, saldo awal, penyesuaian, reversal, dan impor tidak dihitung.
SELECT count(DISTINCT (created_at AT TIME ZONE 'Asia/Jakarta')::date) AS hari_aktif_7_hari
FROM transactions
WHERE kind = 'expense'
  AND origin = 'manual'
  AND (created_at AT TIME ZONE 'Asia/Jakarta')::date >= (now() AT TIME ZONE 'Asia/Jakarta')::date - 6;
