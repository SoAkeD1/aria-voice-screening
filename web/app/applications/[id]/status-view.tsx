"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const WAITING = new Set(["applied", "preparing"]);
const CALLABLE = new Set(["ready", "rescheduled", "incomplete"]);

type Status = { status: string; message: string; call_link?: string };

export function StatusView({ idPromise }: { idPromise: Promise<string> }) {
  const id = use(idPromise);
  const [status, setStatus] = useState<Status | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [later, setLater] = useState(false);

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
      {status?.call_link && CALLABLE.has(status.status) && !later && (
        // The "incoming call": appears as soon as the interview is ready.
        <div
          className="flex flex-col gap-3 rounded-lg border border-zinc-300 p-4"
          role="alertdialog"
          aria-labelledby="incoming-title"
          data-testid="incoming-call"
        >
          <p id="incoming-title" className="font-medium">
            <span className="mr-2 inline-block h-2 w-2 animate-pulse rounded-full bg-green-600" />
            Aria is ready to call you
          </p>
          <p className="text-sm text-zinc-600">
            About eight minutes, in your browser. Use headphones if you can.
          </p>
          <div className="flex gap-3">
            <Link
              href={status.call_link}
              className="rounded-md bg-zinc-900 px-4 py-2 text-white"
              data-testid="go-to-call"
            >
              Answer
            </Link>
            <button
              type="button"
              onClick={() => setLater(true)}
              className="rounded-md border px-4 py-2"
              data-testid="call-later"
            >
              Not now
            </button>
          </div>
        </div>
      )}
      {status?.call_link && CALLABLE.has(status.status) && later && (
        <p className="text-sm text-zinc-600" data-testid="call-later-note">
          No problem. Your private call link works for 7 days:{" "}
          <Link className="underline" href={status.call_link}>
            take the call
          </Link>
          . Bookmark this page to come back.
        </p>
      )}
    </>
  );
}
