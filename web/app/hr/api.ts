// HR API helper. The session is an HttpOnly cookie set by the API, so every request sends
// credentials. The API checks the login on every call; these pages hold no secrets.

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function hrFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...init,
      credentials: "include",
      headers: init.body ? { "Content-Type": "application/json", ...init.headers } : init.headers,
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check your connection and try again.");
  }
  if (!res.ok) {
    let message = `Request failed (${res.status}).`;
    try {
      const body = await res.json();
      message = body?.detail?.message ?? message;
    } catch {}
    throw new ApiError(res.status, message);
  }
  return res.json() as Promise<T>;
}

export type Row = {
  application_id: string;
  name: string;
  is_demo: boolean;
  role: string;
  role_key: string;
  status: string;
  status_reason: string | null;
  score: number | null;
  coverage_pct: number | null;
  ratings: Record<string, number | null>;
  logistics: Record<string, string>;
  flags: string[];
  notice_days: number | null;
  top_strength: string;
  top_concern: string;
  review_reasons: string[];
  rank?: number;
};

export type Listing = {
  needs_review: Row[];
  ranked: Row[];
  in_progress: { application_id: string; name: string; status: string; status_reason: string | null }[];
};

export const FLAG_NAMES: Record<string, string> = {
  H01: "Experience",
  H02: "Location",
  H03: "Office days",
  H04: "CTC",
  H05: "Notice",
  H06: "Joining",
  H07: "Role interest",
};

export const STATUS_NAMES: Record<string, string> = {
  scored: "Scored",
  needs_review: "Needs review",
  shortlisted: "Shortlisted",
  not_selected: "Not selected",
  ready: "Call requested",
};
