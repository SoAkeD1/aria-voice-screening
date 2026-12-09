import { ApiStatus } from "./api-status";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center gap-6 px-6 py-24">
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium tracking-wide text-zinc-500">Aria</p>
        <h1 className="text-2xl font-semibold tracking-tight">Candidate screening</h1>
        <p className="text-zinc-600 dark:text-zinc-400">
          Candidates apply on the <a className="underline" href="/apply">application page</a>. This page confirms that
          the web app runs and can reach the API.
        </p>
      </div>
      <ApiStatus />
    </main>
  );
}
