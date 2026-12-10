import { RetentionLine } from "./retention-line";

export const metadata = { title: "How your data is used · Aria" };

export default function PrivacyPage() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 px-6 py-16 text-zinc-800">
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium tracking-wide text-zinc-500">Aria</p>
        <h1 className="text-2xl font-semibold tracking-tight">How your data is used</h1>
        <p className="text-zinc-600">
          A plain-language summary for people who apply. Aria is an AI assistant that holds a short
          screening interview for the hiring team.
        </p>
      </div>

      <Section title="What we collect">
        <ul className="list-disc pl-5">
          <li>What you type on the form: name, email, phone number, city.</li>
          <li>Your resume file and the text in it.</li>
          <li>
            The screening call: a written transcript and, only if you say yes at the start of the
            call, an audio recording.
          </li>
          <li>The ratings and summary made from your answers.</li>
        </ul>
      </Section>

      <Section title="Why">
        <p>
          Only to screen your application for the role you applied for. Your resume is used to ask
          you relevant questions; your answers are rated against the same list of skills for every
          candidate.
        </p>
      </Section>

      <Section title="The role of AI">
        <ul className="list-disc pl-5">
          <li>Aria tells you at the start that she is an AI assistant.</li>
          <li>
            AI suggests ratings, each backed by a quote from what you said. It never rejects anyone.
            A person on the hiring team reads the evidence and makes every decision.
          </li>
          <li>
            Your name, college and city are hidden from the AI that rates your answers, to keep the
            rating about your skills.
          </li>
          <li>
            Your data is sent to the AI and voice providers that run the call (for example Google
            Gemini and LiveKit) to run the interview and the rating.
          </li>
        </ul>
      </Section>

      <Section title="Who can see it">
        <p>
          The hiring team, after logging in. Your status page shows you where your application is,
          never your scores.
        </p>
      </Section>

      <Section title="How long we keep it">
        <RetentionLine />
      </Section>

      <Section title="Your choices">
        <ul className="list-disc pl-5">
          <li>You can say no to the recording and still take the interview.</li>
          <li>You can stop the call at any time, or ask for another time.</li>
          <li>You can ask for a copy of your data, a correction, or for it to be deleted.</li>
        </ul>
      </Section>

      <p className="text-xs text-zinc-500">
        This notice describes how the software works. It is not legal advice and has not yet been
        reviewed by a lawyer for India&apos;s Digital Personal Data Protection Act.
      </p>
    </main>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="font-semibold">{title}</h2>
      <div className="text-sm leading-relaxed">{children}</div>
    </section>
  );
}
