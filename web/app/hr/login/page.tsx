import { LoginForm } from "./login-form";

export const metadata = { title: "HR login · Aria" };

export default function LoginPage() {
  return (
    <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center gap-6 px-6 py-16">
      <div>
        <p className="text-sm font-medium tracking-wide text-zinc-500">Aria for hiring teams</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">Log in to see screenings</h1>
      </div>
      <LoginForm />
    </main>
  );
}
