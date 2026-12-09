"use client";

import { use, useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const WAITING = new Set(["applied", "preparing"]);

type Status = { status: string; message: string };

export function StatusView({ idPromise }: { idPromise: Promise<string> }) {
  const id = use(idPromise);
  const [status, setStatus] = useState<Status | null>(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;
    async function poll() {
      try {
        const res = await fetch(`${API_URL}/applications/${encodeURIComponent(id)}/status`);
        if (res.status === 404) {
          setNotFound(true);
          return;
        }
        const body: Status = await res.json();
        setStatus(body);
        if (!stopped && WAITING.has(body.status)) timer = setTimeout(poll, 2000);
      } catch {
        if (!stopped) timer = setTimeout(poll, 5000);
      }
    }
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [id]);

  return (
    <>
      <p role="status" data-testid="application-status" data-state={status?.status ?? "loading"}>
        {notFound
          ? "We could not find this application."
          : (status?.message ?? "Loading…")}
      </p>
      {status && WAITING.has(status.status) && (
        <p className="text-sm text-zinc-500">This usually takes under a minute. You can keep this page open.</p>
      )}
      {status?.status === "ready" && (
        <p className="text-sm text-zinc-500">The voice interview page arrives in a later phase.</p>
      )}
    </>
  );
}
