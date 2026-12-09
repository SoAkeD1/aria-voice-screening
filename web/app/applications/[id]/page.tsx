import { Suspense } from "react";

import { StatusView } from "./status-view";

export const metadata = { title: "Your application · Aria" };

export default function ApplicationPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center gap-4 px-6 py-24">
      <p className="text-sm font-medium tracking-wide text-zinc-500">Aria</p>
      <h1 className="text-2xl font-semibold tracking-tight">Your application</h1>
      <Suspense fallback={<p role="status">Loading…</p>}>
        <StatusView idPromise={params.then((p) => p.id)} />
      </Suspense>
    </main>
  );
}
