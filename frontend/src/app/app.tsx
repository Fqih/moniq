"use client";

import Link from "next/link";
import { CaptureForm } from "./capture-form";
import { Gate } from "./gate";

export function App() {
  return (
    <Gate>
      {(d, reload, logout) => (
        <>
          <CaptureForm accounts={d.accounts} categories={d.categories} onSaved={reload} onLoggedOut={logout} />
          <p><Link href="/accounts">Akun</Link></p>
        </>
      )}
    </Gate>
  );
}
