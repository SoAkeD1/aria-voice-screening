import { Shortlist } from "./shortlist";

export const metadata = { title: "Shortlist · Aria" };

export default function HrHome() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <Shortlist />
    </main>
  );
}
