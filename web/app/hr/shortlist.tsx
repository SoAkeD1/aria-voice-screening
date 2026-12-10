"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { API_URL, ApiError, FLAG_NAMES, hrFetch, type Listing, type Row, STATUS_NAMES } from "./api";

type Filters = { status: string; max_notice_days: string; flag: string };
const EMPTY: Filters = { status: "", max_notice_days: "", flag: "" };

export function Shortlist() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [data, setData] = useState<Listing | null>(null);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState<Filters>(EMPTY);

  const [version, setVersion] = useState(0);
  const load = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let stopped = false;
    const q = new URLSearchParams(
      Object.entries(filters).filter(([, v]) => v !== "") as [string, string][],
    );
    async function fetchList() {
      try {
        const body = await hrFetch<Listing>(`/hr/candidates?${q}`);
        if (stopped) return;
        setData(body);
        setError("");
      } catch (e) {
        if (stopped) return;
        if (e instanceof ApiError && e.status === 401) router.replace("/hr/login");
        else setError(e instanceof Error ? e.message : "Could not load candidates.");
      }
    }
    fetchList();
    // New calls are scored in the background: refresh quietly every 20 s.
    const timer = setInterval(fetchList, 20000);
    return () => {
      stopped = true;
      clearInterval(timer);
    };
  }, [filters, router, version]);

  useEffect(() => {
    hrFetch<{ email: string }>("/hr/me")
      .then((me) => setEmail(me.email))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/hr/login");
      });
  }, [router]);


  async function logout() {
    await hrFetch("/hr/logout", { method: "POST" }).catch(() => {});
    router.replace("/hr/login");
  }

  const total = data ? data.ranked.length + data.needs_review.length : 0;
  const filtered = filters !== EMPTY && Object.values(filters).some(Boolean);

  return (
    <>
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium tracking-wide text-zinc-500">Aria · AI Engineer</p>
          <h1 className="text-2xl font-semibold tracking-tight">Screened candidates</h1>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <a
            href={`${API_URL}/hr/export.csv`}
            className="press inline-flex h-10 items-center rounded-md border border-zinc-300 px-3"
            data-testid="export-csv"
          >
            Export CSV
          </a>
          <button
            type="button"
            onClick={logout}
            className="press h-10 rounded-md px-3 text-zinc-600"
            title={email}
          >
            Log out
          </button>
        </div>
      </header>

      <FilterBar filters={filters} onChange={setFilters} />

      {error && (
        <div role="alert" className="flex items-center justify-between rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {error}
          <button type="button" onClick={load} className="press rounded px-2 py-1 underline">
            Try again
          </button>
        </div>
      )}

      {!data && !error && <Skeleton />}

      {data && total === 0 && (
        <div className="rounded-lg border border-dashed border-zinc-300 p-10 text-center" data-testid="empty">
          <p className="font-medium">{filtered ? "No candidates match these filters." : "No screened candidates yet."}</p>
          <p className="mt-1 text-sm text-zinc-500">
            {filtered
              ? "Clear a filter to see more."
              : "Finished calls appear here by themselves once they are scored."}
          </p>
        </div>
      )}

      {data && data.needs_review.length > 0 && (
        <section aria-labelledby="review-h" className="rounded-lg border border-amber-300 bg-amber-50/60 p-4" data-testid="needs-review">
          <h2 id="review-h" className="font-semibold">
            Needs a person to check <span className="font-normal text-zinc-600">({data.needs_review.length})</span>
          </h2>
          <p className="mb-3 text-sm text-zinc-600">
            Aria was not confident enough to rank these. Open each one and confirm or correct it.
          </p>
          <CandidateTable rows={data.needs_review} review />
        </section>
      )}

      {data && data.ranked.length > 0 && (
        <section aria-labelledby="ranked-h" data-testid="ranked">
          <h2 id="ranked-h" className="mb-3 font-semibold">
            Ranked by score <span className="font-normal text-zinc-600">({data.ranked.length})</span>
          </h2>
          <CandidateTable rows={data.ranked} />
          <p className="mt-2 text-xs text-zinc-500">
            Ties go to technical depth, then ownership. Logistics are flags only and never change the score.
          </p>
        </section>
      )}

      {data && data.in_progress.length > 0 && (
        <details className="text-sm text-zinc-600">
          <summary className="cursor-pointer py-2">Not scored yet ({data.in_progress.length})</summary>
          <ul className="mt-1 flex flex-col gap-1">
            {data.in_progress.map((p) => (
              <li key={p.application_id}>
                {p.name}: {p.status.replace("_", " ")}
                {p.status_reason ? `, ${p.status_reason}` : ""}
              </li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

function FilterBar({ filters, onChange }: { filters: Filters; onChange: (f: Filters) => void }) {
  const set = (k: keyof Filters) => (e: React.ChangeEvent<HTMLSelectElement>) =>
    onChange({ ...filters, [k]: e.target.value });
  const cls = "h-10 rounded-md border border-zinc-300 bg-white px-2 text-sm";
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Filters">
      <select aria-label="Status" value={filters.status} onChange={set("status")} className={cls}>
        <option value="">Any status</option>
        {Object.entries(STATUS_NAMES)
          .filter(([k]) => k !== "ready")
          .map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
      </select>
      <select aria-label="Notice period" value={filters.max_notice_days} onChange={set("max_notice_days")} className={cls}>
        <option value="">Any notice period</option>
        <option value="0">Immediate</option>
        <option value="30">30 days or less</option>
        <option value="60">60 days or less</option>
      </select>
      <select aria-label="Logistics flags" value={filters.flag} onChange={set("flag")} className={cls}>
        <option value="">Any flags</option>
        <option value="none">No flags</option>
        {Object.entries(FLAG_NAMES).map(([k, v]) => (
          <option key={k} value={k}>
            Flag: {v}
          </option>
        ))}
      </select>
      {Object.values(filters).some(Boolean) && (
        <button type="button" onClick={() => onChange(EMPTY)} className="press h-10 px-2 text-sm text-zinc-600 underline">
          Clear filters
        </button>
      )}
    </div>
  );
}

function Score({ value }: { value: number | null }) {
  if (value === null) return <span className="text-zinc-500">No score</span>;
  return <span className="font-semibold tabular-nums">{Math.round(value)}</span>;
}

function Flags({ flags }: { flags: string[] }) {
  if (flags.length === 0) return <span className="text-zinc-500">None</span>;
  return (
    <span className="flex flex-wrap gap-1">
      {flags.map((f) => (
        <span key={f} className="rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-900">
          {FLAG_NAMES[f] ?? f}
        </span>
      ))}
    </span>
  );
}

function CandidateTable({ rows, review = false }: { rows: Row[]; review?: boolean }) {
  return (
    <>
      {/* Laptop: one row per candidate */}
      <div className="hidden overflow-hidden rounded-lg border border-zinc-200 bg-white md:block">
        <table className="w-full text-left text-sm">
          <thead className="bg-zinc-50 text-xs uppercase tracking-wide text-zinc-500">
            <tr>
              <th className="w-12 px-3 py-2">{review ? "" : "Rank"}</th>
              <th className="px-3 py-2">Candidate</th>
              <th className="w-20 px-3 py-2">Score</th>
              <th className="px-3 py-2">Logistics</th>
              <th className="px-3 py-2">{review ? "Why it needs a check" : "Top strength / concern"}</th>
              <th className="w-28 px-3 py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.application_id} className="row-link border-t border-zinc-100 align-top">
                <td className="px-3 py-3 tabular-nums text-zinc-500">{r.rank ?? ""}</td>
                <td className="px-3 py-3">
                  <Link href={`/hr/candidates/${r.application_id}`} className="font-medium underline-offset-2 hover:underline" data-testid="candidate-link">
                    {r.name}
                  </Link>
                  {r.is_demo && <span className="ml-2 rounded bg-zinc-100 px-1.5 text-xs text-zinc-600">demo</span>}
                </td>
                <td className="px-3 py-3">
                  <Score value={r.score} />
                </td>
                <td className="px-3 py-3">
                  <Flags flags={r.flags} />
                </td>
                <td className="max-w-md px-3 py-3 text-zinc-700">
                  {review ? (
                    <span>{r.review_reasons[0] ?? "Low coverage"}</span>
                  ) : (
                    <>
                      <p>{r.top_strength || "—"}</p>
                      {r.top_concern && <p className="mt-1 text-zinc-500">Concern: {r.top_concern}</p>}
                    </>
                  )}
                </td>
                <td className="px-3 py-3">{STATUS_NAMES[r.status] ?? r.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {/* Phone: one card per candidate */}
      <ul className="flex flex-col gap-2 md:hidden">
        {rows.map((r) => (
          <li key={r.application_id}>
            <Link
              href={`/hr/candidates/${r.application_id}`}
              className="press block rounded-lg border border-zinc-200 bg-white p-3"
            >
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-medium">
                  {r.rank ? `${r.rank}. ` : ""}
                  {r.name}
                </span>
                <Score value={r.score} />
              </div>
              <p className="mt-1 text-sm text-zinc-600">{review ? r.review_reasons[0] ?? "Low coverage" : r.top_strength}</p>
              <div className="mt-2 flex items-center justify-between text-xs text-zinc-500">
                <Flags flags={r.flags} />
                <span>{STATUS_NAMES[r.status] ?? r.status}</span>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

function Skeleton() {
  return (
    <div aria-busy="true" aria-label="Loading candidates" className="flex flex-col gap-2">
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-14 rounded-lg bg-zinc-100" />
      ))}
    </div>
  );
}
