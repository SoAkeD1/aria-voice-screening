"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Info = { retention_days: number; contact: string };

/** Read from the server, so the notice always matches how long data is really kept. */
export function RetentionLine() {
  const [info, setInfo] = useState<Info | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stopped = false;
    fetch(`${API_URL}/privacy`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((body: Info) => !stopped && setInfo(body))
      .catch(() => !stopped && setFailed(true));
    return () => {
      stopped = true;
    };
  }, []);

  if (failed) return <p>Your data is deleted automatically after a fixed period set by the hiring team.</p>;
  if (!info) return <p className="text-zinc-500">Loading…</p>;
  return (
    <div className="flex flex-col gap-2">
      <p>
        {info.retention_days > 0
          ? `Everything about your application (resume, recording, transcript and ratings) is deleted automatically ${info.retention_days} days after its last update.`
          : "Your data is kept until you or the hiring team ask for it to be deleted."}
      </p>
      <p>
        To ask for a copy, a correction or deletion sooner,{" "}
        {info.contact ? (
          <>
            write to <a className="underline" href={`mailto:${info.contact}`}>{info.contact}</a>.
          </>
        ) : (
          "contact the hiring team that invited you to apply."
        )}{" "}
        Deletion removes the resume, the audio, the transcript and the scores.
      </p>
    </div>
  );
}
