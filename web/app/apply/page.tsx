import { ApplyForm } from "./apply-form";

export const metadata = { title: "Apply · Aria" };

export default function ApplyPage() {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col gap-8 px-6 py-16">
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium tracking-wide text-zinc-500">Aria</p>
        <h1 className="text-2xl font-semibold tracking-tight">Apply for a role</h1>
        <p className="text-zinc-600 dark:text-zinc-400">
          After you apply, Aria, an AI assistant, reads your resume and prepares a short voice
          interview of about 10 minutes. A person on the hiring team makes every decision.
        </p>
      </div>
      <ApplyForm />
    </main>
  );
}
