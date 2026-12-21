export function validateAmount(raw: string): string | null {
  if (!/^[1-9]\d*$/.test(raw)) return "Nominal harus bilangan bulat lebih dari 0";
  if (!Number.isSafeInteger(Number(raw))) return "Nominal terlalu besar";
  return null;
}

// Bilangan bulat bertanda (saldo riil boleh negatif).
export function validateInteger(raw: string): string | null {
  if (!/^-?\d+$/.test(raw) || raw === "-0") return "Isi bilangan bulat";
  if (!Number.isSafeInteger(Number(raw))) return "Nilai terlalu besar";
  return null;
}
