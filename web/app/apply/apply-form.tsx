"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Role = { id: string; title: string; company: string; experience: string };
type Errors = Record<string, string>;

const input =
  "w-full rounded-md border border-zinc-300 bg-white px-3 py-2 text-sm outline-none focus:border-zinc-900 dark:border-zinc-700 dark:bg-zinc-900 dark:focus:border-zinc-100";

function Field({
  label,
  name,
  error,
  children,
}: {
  label: string;
  name: string;
  error?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={name} className="text-sm font-medium">
        {label}
      </label>
      {children}
      {error && (
        <p id={`${name}-error`} className="text-sm text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}

export function ApplyForm() {
  const router = useRouter();
  const [roles, setRoles] = useState<Role[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [errors, setErrors] = useState<Errors>({});
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/roles`)
      .then((r) => r.json())
      .then(setRoles)
      .catch(() => setLoadError(true));
  }, []);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});
    setMessage("");
    const data = new FormData(event.currentTarget);
    data.set("consent", data.get("consent") ? "true" : "false");
    setSending(true);
    try {
      const res = await fetch(`${API_URL}/applications`, { method: "POST", body: data });
      const body = await res.json();
      if (res.ok) {
        router.push(`/applications/${body.application_id}`);
        return;
      }
      setErrors(body.detail?.fields ?? {});
      setMessage(body.detail?.message ?? (body.detail?.fields ? "" : "Something went wrong."));
    } catch {
      setMessage("We could not reach the server. Please try again in a moment.");
    } finally {
      setSending(false);
    }
  }

  if (loadError) {
    return <p className="text-sm text-red-600">We could not load the open roles. Is the API running?</p>;
  }
  if (roles === null) return <p className="text-sm text-zinc-500">Loading open roles…</p>;

  const err = (name: string) =>
    errors[name] ? { "aria-invalid": true, "aria-describedby": `${name}-error` } : {};

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-5" noValidate>
      <Field label="Role" name="role_id" error={errors.role_id}>
        <select id="role_id" name="role_id" className={input} required {...err("role_id")}>
          {roles.map((r) => (
            <option key={r.id} value={r.id}>
              {r.title}, {r.company} ({r.experience})
            </option>
          ))}
        </select>
      </Field>
      <Field label="Full name" name="name" error={errors.name}>
        <input id="name" name="name" autoComplete="name" className={input} required {...err("name")} />
      </Field>
      <Field label="Email" name="email" error={errors.email}>
        <input id="email" name="email" type="email" autoComplete="email" className={input} required {...err("email")} />
      </Field>
      <Field label="Phone" name="phone" error={errors.phone}>
        <input id="phone" name="phone" type="tel" autoComplete="tel" className={input} required {...err("phone")} />
      </Field>
      <Field label="Current city" name="location" error={errors.location}>
        <input id="location" name="location" autoComplete="address-level2" className={input} required {...err("location")} />
      </Field>
      <Field label="Resume (PDF or Word, up to 5 MB)" name="resume" error={errors.resume}>
        <input
          id="resume"
          name="resume"
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          className="text-sm"
          required
          {...err("resume")}
        />
      </Field>
      <div className="flex flex-col gap-1">
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" name="consent" className="mt-1" {...err("consent")} />
          <span>
            I agree that Aria, an AI assistant, may read my resume and hold a voice screening
            interview with me. My answers will be transcribed and summarised for the hiring team.
            A person makes the final decision.{" "}
            <a href="/privacy" target="_blank" className="underline">
              How my data is used
            </a>
          </span>
        </label>
        {errors.consent && (
          <p id="consent-error" className="text-sm text-red-600">
            Please agree to the AI screening to continue.
          </p>
        )}
      </div>
      {message && (
        <p role="alert" className="text-sm text-red-600">
          {message}
        </p>
      )}
      <button
        type="submit"
        disabled={sending}
        className="rounded-md bg-zinc-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900"
      >
        {sending ? "Sending…" : "Apply"}
      </button>
    </form>
  );
}
