"use client";

import Link from "next/link";
import { Gate } from "../gate";
import { CategoryForm } from "./category-form";
import { OpeningForm } from "./opening-form";
import { Overview } from "./overview";
import { PaymentForm } from "./payment-form";
import { Reconcile } from "./reconcile";
import { SnapshotForm } from "./snapshot-form";
import { TransferForm } from "./transfer-form";

export function AccountsApp() {
  return (
    <Gate>
      {(d, reload, logout) => (
        <>
          <p><Link href="/">Catat pengeluaran</Link></p>
          <Overview data={d} />
          {d.accounts.filter((a) => a.last_snapshot).map((a) => (
            <Reconcile key={`${a.id}-${a.last_snapshot?.id}`} account={a} onChanged={reload} onLoggedOut={logout} />
          ))}
          <SnapshotForm accounts={d.accounts} onSaved={reload} onLoggedOut={logout} />
          <OpeningForm accounts={d.accounts} onSaved={reload} onLoggedOut={logout} />
          <TransferForm accounts={d.accounts} onSaved={reload} onLoggedOut={logout} />
          <PaymentForm accounts={d.accounts} onSaved={reload} onLoggedOut={logout} />
          <CategoryForm onSaved={reload} onLoggedOut={logout} />
        </>
      )}
    </Gate>
  );
}
