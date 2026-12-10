"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useRef, useState } from "react";

import { API_URL, ApiError, FLAG_NAMES, hrFetch, type Row, STATUS_NAMES } from "../../api";

type Evidence = { turn_index: number; quote: string };
type Competency = {
  id: string;
  competency_id: string;
  name: string;
  weight: number;
  rating: number | null;
  evidence: Evidence[];
  reasoning: string;
  confidence: string;
  missing_information: string;
  overridden_by_human: boolean;
  override_reason: string | null;
};
type Turn = { index: number; speaker: "agent" | "candidate"; text: string; phase: number; started_ms: number | null };
type Claim = { text: string; turn_indices: number[] };
type Detail = Row & {
  candidate: { name: string; email: string; phone: string; location: string };
  summary: {
    strengths?: Claim[];
    concerns?: Claim[];
    next_round_questions?: Claim[];
    logistics?: Record<string, { status: string; note: string }>;
    call?: { end_reason: string | null; flags: string[] };
  };
  competencies: Competency[];
  call: {
    id: string;
    recording: boolean;
    recording_url?: string;
    recording_offset_ms: number | null;
    end_reason: string | null;
  } | null;
  transcript: Turn[];
  history: { at: string; who: string; action: string; details: Record<string, unknown> }[];
};

const LOGISTICS_STYLE: Record<string, string> = {
  aligned: "bg-emerald-50 text-emerald-900",
  not_aligned: "bg-red-50 text-red-900",
  conditional: "bg-amber-50 text-amber-900",
  not_confirmed: "bg-zinc-100 text-zinc-700",
  not_applicable: "bg-zinc-50 text-zinc-500",
};

export function CandidateView({ idPromise }: { idPromise: Promise<string> }) {
  const id = use(idPromise);
  const router = useRouter();
  const [d, setD] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [active, setActive] = useState<number | null>(null);
  const audio = useRef<HTMLAudioElement>(null);

  const [version, setVersion] = useState(0);
  const load = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let stopped = false;
    hrFetch<Detail>(`/hr/candidates/${encodeURIComponent(id)}`)
      .then((body) => {
        if (stopped) return;
        setD(body);
        setError("");
      })
      .catch((e) => {
        if (stopped) return;
        if (e instanceof ApiError && e.status === 401) router.replace("/hr/login");
        else setError(e instanceof Error ? e.message : "Could not load this candidate.");
      });
    return () => {
      stopped = true;
    };
  }, [id, router, version]);

  const turnsByIndex = new Map(d?.transcript.map((t) => [t.index, t]) ?? []);

  // Quote-to-audio: a turn's time is measured from the call start; the recording starts at the
  // candidate's spoken yes, `recording_offset_ms` later.
  function seekSeconds(turnIndex: number): number | null {
    const t = turnsByIndex.get(turnIndex);
    if (!d?.call?.recording || t?.started_ms == null) return null;
    const s = (t.started_ms - (d.call.recording_offset_ms ?? 0)) / 1000;
    return s >= 0 ? s : null;
  }

  function jumpTo(turnIndex: number) {
    setActive(turnIndex);
    document.getElementById(`turn-${turnIndex}`)?.scrollIntoView({ block: "center" });
    const s = seekSeconds(turnIndex);
    const el = audio.current;
    if (el && s !== null) {
      el.currentTime = Math.max(0, s - 0.3);
      el.play().catch(() => {});
    }
  }

  if (error)
    return (
      <div role="alert" className="flex flex-col gap-3">
        <p className="text-red-800">{error}</p>
        <Link href="/hr" className="text-sm underline">
          Back to the list
        </Link>
      </div>
    );
  if (!d) return <p role="status">Loading…</p>;

  const s = d.summary;
  return (
    <>
      <Link href="/hr" className="text-sm text-zinc-600 underline-offset-2 hover:underline">
        ← All candidates
      </Link>

      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight" data-testid="candidate-name">
            {d.candidate.name}
          </h1>
          <p className="text-sm text-zinc-600">
            {d.role} · {d.candidate.location} · {d.candidate.email} · {d.candidate.phone}
          </p>
        </div>
        <div className="text-right">
          <p className="text-3xl font-semibold tabular-nums" data-testid="final-score">
            {d.score === null ? "—" : Math.round(d.score)}
          </p>
          <p className="text-xs text-zinc-500">
            {d.score === null ? "No score: " : ""}
            {d.coverage_pct ?? 0}% of the rubric covered · {STATUS_NAMES[d.status] ?? d.status}
          </p>
        </div>
      </header>

      {d.is_demo && (
        <p className="rounded-md bg-zinc-100 px-3 py-2 text-sm text-zinc-700" data-testid="demo-banner">
          Demo candidate: sample data written by hand to show the dashboard. Not a real person.
        </p>
      )}

      {d.review_reasons.length > 0 && (
        <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm">
          <p className="font-medium">Why this needs a person to check</p>
          <ul className="mt-1 list-disc pl-5 text-zinc-700">
            {d.review_reasons.slice(0, 6).map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
      )}

      <Actions d={d} onDone={load} />

      <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
        <div className="flex flex-col gap-6">
          <section aria-labelledby="sum-h">
            <h2 id="sum-h" className="mb-2 font-semibold">
              Summary
            </h2>
            <ClaimList title="Strengths" claims={s.strengths} onJump={jumpTo} />
            <ClaimList title="Concerns" claims={s.concerns} onJump={jumpTo} />
            <ClaimList title="Ask in the next round" claims={s.next_round_questions} onJump={jumpTo} />
          </section>

          <section aria-labelledby="log-h">
            <h2 id="log-h" className="mb-2 font-semibold">
              Logistics <span className="text-sm font-normal text-zinc-500">(flags, not scored)</span>
            </h2>
            <ul className="grid gap-1 text-sm sm:grid-cols-2">
              {Object.entries(s.logistics ?? {}).map(([k, v]) => (
                <li key={k} className={`rounded px-2 py-1.5 ${LOGISTICS_STYLE[v.status] ?? ""}`}>
                  <span className="font-medium">{FLAG_NAMES[k] ?? k}:</span> {v.status.replace("_", " ")}
                  {v.note && <span className="block text-xs opacity-80">{v.note}</span>}
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="comp-h">
            <h2 id="comp-h" className="mb-2 font-semibold">
              Competency ratings
            </h2>
            <ul className="flex flex-col gap-2">
              {d.competencies.map((c) => (
                <CompetencyCard key={c.id} c={c} onJump={jumpTo} canSeek={(i) => seekSeconds(i) !== null} onSaved={load} />
              ))}
            </ul>
          </section>
        </div>

        <section aria-labelledby="tr-h" className="flex flex-col gap-3 lg:sticky lg:top-4 lg:max-h-[calc(100vh-2rem)]">
          <h2 id="tr-h" className="font-semibold">
            Call
          </h2>
          {d.call?.recording ? (
            <audio
              ref={audio}
              controls
              preload="metadata"
              src={`${API_URL}${d.call.recording_url ?? `/hr/recordings/${d.call.id}`}`}
              className="w-full"
              data-testid="recording"
            >
              Your browser cannot play this recording.
            </audio>
          ) : (
            <p className="text-sm text-zinc-500">
              No recording. It starts only after the candidate agrees, so calls that ended before that have none.
            </p>
          )}
          <ol className="flex flex-col gap-1 overflow-y-auto rounded-lg border border-zinc-200 bg-white p-2 text-sm" data-testid="transcript">
            {d.transcript.length === 0 && <li className="p-2 text-zinc-500">No transcript.</li>}
            {d.transcript.map((t) => (
              <li
                key={t.index}
                id={`turn-${t.index}`}
                className={`rounded px-2 py-1.5 transition-colors ${active === t.index ? "bg-teal-50 ring-1 ring-teal-600" : ""} ${t.speaker === "candidate" ? "" : "text-zinc-600"}`}
              >
                <span className="mr-1 text-xs tabular-nums text-zinc-400">#{t.index}</span>
                <span className="font-medium">{t.speaker === "candidate" ? "Candidate" : "Aria"}:</span> {t.text}
              </li>
            ))}
          </ol>
        </section>
      </div>

      <DeleteCandidate id={d.application_id} name={d.candidate.name} onDeleted={() => router.replace("/hr")} />

      <details className="text-sm text-zinc-600">
        <summary className="cursor-pointer py-2">Activity log ({d.history.length})</summary>
        <ul className="mt-1 flex flex-col gap-1">
          {d.history.map((h, i) => (
            <li key={i}>
              {new Date(h.at).toLocaleString()} · {h.who} · {h.action.replace("_", " ")}
              {h.details?.to !== undefined ? ` → ${String(h.details.to)}` : ""}
              {h.details?.reason ? ` (${String(h.details.reason)})` : ""}
            </li>
          ))}
        </ul>
      </details>
    </>
  );
}

function ClaimList({ title, claims, onJump }: { title: string; claims?: Claim[]; onJump: (i: number) => void }) {
  if (!claims?.length) return null;
  return (
    <div className="mb-3">
      <h3 className="text-sm font-medium text-zinc-500">{title}</h3>
      <ul className="mt-1 flex flex-col gap-1 text-sm">
        {claims.map((c, i) => (
          <li key={i}>
            {c.text}{" "}
            {c.turn_indices.map((t) => (
              <button key={t} type="button" onClick={() => onJump(t)} className="press tap ml-1 rounded px-1 text-xs text-teal-800 underline">
                #{t}
              </button>
            ))}
          </li>
        ))}
      </ul>
    </div>
  );
}

function CompetencyCard({
  c,
  onJump,
  canSeek,
  onSaved,
}: {
  c: Competency;
  onJump: (i: number) => void;
  canSeek: (i: number) => boolean;
  onSaved: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [rating, setRating] = useState(c.rating === null ? "" : String(c.rating));
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  async function save(e: React.FormEvent) {
    e.preventDefault();
    try {
      await hrFetch(`/hr/scores/${c.id}`, {
        method: "POST",
        body: JSON.stringify({ rating: rating === "" ? null : Number(rating), reason }),
      });
      setEditing(false);
      setReason("");
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save.");
    }
  }

  return (
    <li className="rounded-lg border border-zinc-200 bg-white p-3" data-testid={`competency-${c.competency_id}`}>
      <div className="flex items-baseline justify-between gap-2">
        <p className="font-medium">
          {c.name} <span className="text-xs font-normal text-zinc-500">weight {c.weight}</span>
        </p>
        <p className="tabular-nums">
          {c.rating === null ? <span className="text-sm text-zinc-500">Not evaluated</span> : <span className="font-semibold">{c.rating}/5</span>}
          {c.overridden_by_human && <span className="ml-1 text-xs text-teal-800">changed by HR</span>}
        </p>
      </div>
      {c.reasoning && <p className="mt-1 text-sm text-zinc-700">{c.reasoning}</p>}
      {c.evidence.map((e) => (
        <button
          key={`${e.turn_index}-${e.quote}`}
          type="button"
          onClick={() => onJump(e.turn_index)}
          className="press mt-2 block w-full rounded border-l-2 border-teal-600 bg-zinc-50 px-2 py-1.5 text-left text-sm"
          data-testid="quote"
          title={canSeek(e.turn_index) ? "Play this moment" : "Show in the transcript"}
        >
          “{e.quote}” <span className="text-xs text-teal-800">{canSeek(e.turn_index) ? "▶ play" : `#${e.turn_index}`}</span>
        </button>
      ))}
      {c.missing_information && <p className="mt-2 text-xs text-zinc-500">Missing: {c.missing_information}</p>}
      {c.override_reason && <p className="mt-1 text-xs text-zinc-500">HR reason: {c.override_reason}</p>}
      {!editing ? (
        <button type="button" onClick={() => setEditing(true)} className="press mt-2 text-xs text-zinc-600 underline">
          Change rating
        </button>
      ) : (
        <form onSubmit={save} className="mt-2 flex flex-col gap-2 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <select aria-label="New rating" value={rating} onChange={(e) => setRating(e.target.value)} className="h-10 rounded border border-zinc-300 px-2">
              <option value="">Not evaluated</option>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
            <input
              aria-label="Reason (required)"
              placeholder="Reason (required), e.g. turn 9 explains the async design"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              required
              className="h-10 min-w-0 flex-1 rounded border border-zinc-300 px-2"
            />
          </div>
          {error && <p role="alert" className="text-red-700">{error}</p>}
          <div className="flex gap-2">
            <button type="submit" className="press h-10 rounded bg-zinc-900 px-3 text-white">
              Save
            </button>
            <button type="button" onClick={() => setEditing(false)} className="press h-10 px-3 text-zinc-600">
              Cancel
            </button>
          </div>
        </form>
      )}
    </li>
  );
}

const ACTIONS: { action: string; label: string; needsReason: boolean; when: string[] }[] = [
  { action: "shortlist", label: "Shortlist", needsReason: false, when: ["scored", "needs_review", "not_selected"] },
  { action: "mark_reviewed", label: "Mark as checked", needsReason: false, when: ["needs_review"] },
  { action: "not_selected", label: "Do not select", needsReason: true, when: ["scored", "needs_review", "shortlisted"] },
  { action: "request_call", label: "Request another call", needsReason: true, when: ["scored", "needs_review"] },
];

function Actions({ d, onDone }: { d: Detail; onDone: () => void }) {
  const [pending, setPending] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const available = ACTIONS.filter((a) => a.when.includes(d.status));
  if (available.length === 0) return null;

  async function run(action: string) {
    setError("");
    try {
      await hrFetch(`/hr/candidates/${d.application_id}/decision`, {
        method: "POST",
        body: JSON.stringify({ action, reason }),
      });
      setPending(null);
      setReason("");
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save.");
    }
  }

  const chosen = ACTIONS.find((a) => a.action === pending);
  return (
    <div className="flex flex-col gap-2" data-testid="actions">
      <div className="flex flex-wrap gap-2">
        {available.map((a) => (
          <button
            key={a.action}
            type="button"
            onClick={() => (a.needsReason ? setPending(a.action) : run(a.action))}
            className={`press h-10 rounded-md px-3 text-sm ${a.action === "shortlist" ? "bg-zinc-900 text-white" : "border border-zinc-300"}`}
          >
            {a.label}
          </button>
        ))}
      </div>
      {chosen && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(chosen.action);
          }}
          className="flex flex-wrap gap-2 text-sm"
        >
          <input
            aria-label="Reason (required)"
            placeholder={`Reason for "${chosen.label}" (required)`}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
            autoFocus
            className="h-10 min-w-0 flex-1 rounded border border-zinc-300 px-2"
          />
          <button type="submit" className="press h-10 rounded bg-zinc-900 px-3 text-white">
            Confirm
          </button>
          <button type="button" onClick={() => setPending(null)} className="press h-10 px-3 text-zinc-600">
            Cancel
          </button>
        </form>
      )}
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    </div>
  );
}

function DeleteCandidate({ id, name, onDeleted }: { id: string; name: string; onDeleted: () => void }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [typed, setTyped] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function remove(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await hrFetch(`/hr/candidates/${id}/delete`, { method: "POST", body: JSON.stringify({ reason }) });
      onDeleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete.");
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="del-h" className="rounded-lg border border-red-200 p-3 text-sm">
      <h2 id="del-h" className="font-medium text-red-900">
        Delete this candidate
      </h2>
      <p className="mt-1 text-zinc-600">
        Removes the resume, the recording, the transcript, the scores and this history for good. Use
        it when the candidate asks, or when the data is no longer needed.
      </p>
      {!open ? (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="press mt-2 h-10 rounded-md border border-red-300 px-3 text-red-800"
          data-testid="delete-open"
        >
          Delete…
        </button>
      ) : (
        <form onSubmit={remove} className="mt-2 flex flex-col gap-2">
          <input
            aria-label="Reason (required)"
            placeholder="Reason (required), e.g. candidate asked by email"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
            minLength={3}
            className="h-10 rounded border border-zinc-300 px-2"
          />
          <label className="flex flex-col gap-1">
            <span>
              Type <strong>{name}</strong> to confirm. This cannot be undone.
            </span>
            <input
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              className="h-10 rounded border border-zinc-300 px-2"
              aria-label="Type the candidate's name to confirm"
            />
          </label>
          {error && (
            <p role="alert" className="text-red-700">
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={busy || typed.trim() !== name.trim() || reason.trim().length < 3}
              className="press h-10 rounded-md bg-red-700 px-3 text-white disabled:opacity-40"
              data-testid="delete-confirm"
            >
              {busy ? "Deleting…" : "Delete for good"}
            </button>
            <button type="button" onClick={() => setOpen(false)} className="press h-10 px-3 text-zinc-600">
              Cancel
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
