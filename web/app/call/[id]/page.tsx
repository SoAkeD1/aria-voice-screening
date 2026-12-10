import { Suspense } from "react";

import { CallView } from "./call-view";

export const metadata = { title: "Screening call · Aria" };

export default function CallPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ k?: string }>;
}) {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center gap-4 px-6 py-16">
      <p className="text-sm font-medium tracking-wide text-zinc-500">Aria</p>
      <h1 className="text-2xl font-semibold tracking-tight">Screening call</h1>
      <Suspense fallback={<p role="status">Loading…</p>}>
        <CallView
          idPromise={params.then((p) => p.id)}
          keyPromise={searchParams.then((q) => q.k ?? "")}
        />
      </Suspense>
    </main>
  );
}
