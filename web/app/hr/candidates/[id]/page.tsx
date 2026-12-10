import { Suspense } from "react";

import { CandidateView } from "./candidate-view";

export const metadata = { title: "Candidate · Aria" };

export default function CandidatePage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <Suspense fallback={<p role="status">Loading…</p>}>
        <CandidateView idPromise={params.then((p) => p.id)} />
      </Suspense>
    </main>
  );
}
