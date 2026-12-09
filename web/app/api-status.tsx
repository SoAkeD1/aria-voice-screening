"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type State = "checking" | "ok" | "down";

const LABELS: Record<State, string> = {
  checking: "Checking API…",
  ok: "API reachable",
  down: "API not reachable. Is it running on port 8000?",
};

const DOTS: Record<State, string> = {
  checking: "bg-zinc-400",
  ok: "bg-emerald-500",
  down: "bg-red-500",
};

export function ApiStatus() {
  const [state, setState] = useState<State>("checking");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_URL}/health`, { signal: controller.signal })
      .then((r) => r.json())
      .then((body) => setState(body.status === "ok" ? "ok" : "down"))
      .catch((err) => {
        if (err.name !== "AbortError") setState("down");
      });
    return () => controller.abort();
  }, []);

  return (
    <p
      role="status"
      data-testid="api-status"
      data-state={state}
      className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300"
    >
      <span className={`h-2 w-2 rounded-full ${DOTS[state]}`} aria-hidden />
      {LABELS[state]}
    </p>
  );
}
