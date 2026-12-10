"use client";

import {
  LiveKitRoom,
  RoomAudioRenderer,
  StartAudio,
  useConnectionState,
  useLocalParticipant,
  useRoomContext,
  useTranscriptions,
  useVoiceAssistant,
} from "@livekit/components-react";
import { ConnectionState, DisconnectReason } from "livekit-client";
import Link from "next/link";
import { use, useEffect, useRef, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Join = { url: string; token: string; room: string; rejoin?: boolean };
type Stage = "setup" | "joining" | "in_call" | "dropped" | "ended";

export function CallView({
  idPromise,
  keyPromise,
}: {
  idPromise: Promise<string>;
  keyPromise: Promise<string>;
}) {
  const id = use(idPromise);
  const linkKey = use(keyPromise);
  const [stage, setStage] = useState<Stage>("setup");
  const [join, setJoin] = useState<Join | null>(null);
  const [error, setError] = useState("");

  async function start() {
    setError("");
    setStage("joining");
    try {
      const url = `${API_URL}/applications/${encodeURIComponent(id)}/call?k=${encodeURIComponent(linkKey)}`;
      const res = await fetch(url, { method: "POST" });
      const body = await res.json();
      if (!res.ok) throw new Error(body?.detail?.message ?? "Could not start the call.");
      setJoin(body);
      setStage("in_call");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the call.");
      setStage("setup");
    }
  }

  if (stage === "dropped") {
    // The line dropped or the page was left by accident: Aria waits up to 10 minutes.
    return (
      <div className="flex flex-col gap-3" data-testid="call-dropped">
        <p role="status">
          You left the call. You can rejoin within 10 minutes and Aria will carry on where you
          stopped.
        </p>
        <button
          type="button"
          onClick={start}
          className="self-start rounded-md bg-zinc-900 px-4 py-2 text-white"
          data-testid="rejoin-call"
        >
          Rejoin the call
        </button>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </div>
    );
  }

  if (stage === "ended") {
    return (
      <div className="flex flex-col gap-3" data-testid="call-ended">
        <p role="status">The call has ended. Thank you for your time.</p>
        <Link className="text-sm underline" href={`/applications/${id}`}>
          See your application status
        </Link>
      </div>
    );
  }

  if (stage === "in_call" && join) {
    return (
      <LiveKitRoom
        serverUrl={join.url}
        token={join.token}
        connect
        audio
        video={false}
        onDisconnected={(reason) =>
          // Aria closes the room when the interview is over; anything else is a drop.
          setStage(reason === DisconnectReason.ROOM_DELETED ? "ended" : "dropped")
        }
        onError={(e) => setError(e.message)}
        className="flex flex-col gap-4"
      >
        <RoomAudioRenderer />
        <InCall />
        {error && <p className="text-sm text-red-700">{error}</p>}
      </LiveKitRoom>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <p className="text-zinc-700">
        Aria, an AI assistant, will ask you a few questions about your experience. It takes about
        eight minutes. A person on the hiring team reviews every call.
      </p>
      <MicTest />
      <button
        type="button"
        onClick={start}
        disabled={stage === "joining"}
        className="rounded-md bg-zinc-900 px-4 py-2 text-white disabled:opacity-50"
        data-testid="join-call"
      >
        {stage === "joining" ? "Connecting…" : "Join the call"}
      </button>
      {error && (
        <p role="alert" className="text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}

/** Lets the candidate check that the microphone works before joining. */
function MicTest() {
  const [level, setLevel] = useState(0);
  const [state, setState] = useState<"idle" | "on" | "denied">("idle");
  const stopRef = useRef<() => void>(() => {});

  useEffect(() => () => stopRef.current(), []);

  async function test() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = new AudioContext();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      ctx.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.fftSize);
      let frame = 0;
      const tick = () => {
        analyser.getByteTimeDomainData(data);
        let peak = 0;
        for (const v of data) peak = Math.max(peak, Math.abs(v - 128));
        setLevel(Math.min(1, peak / 64));
        frame = requestAnimationFrame(tick);
      };
      tick();
      setState("on");
      stopRef.current = () => {
        cancelAnimationFrame(frame);
        stream.getTracks().forEach((t) => t.stop());
        ctx.close();
      };
      setTimeout(() => {
        stopRef.current();
        setState("idle");
        setLevel(0);
      }, 10000);
    } catch {
      setState("denied");
    }
  }

  return (
    <div className="flex flex-col gap-2 rounded-md border border-zinc-200 p-3">
      <div className="flex items-center gap-3">
        <button type="button" onClick={test} className="rounded-md border px-3 py-1 text-sm">
          Test microphone
        </button>
        <div className="h-2 flex-1 overflow-hidden rounded bg-zinc-100" aria-hidden>
          <div className="h-full bg-green-600 transition-all" style={{ width: `${level * 100}%` }} />
        </div>
      </div>
      <p className="text-xs text-zinc-500">
        {state === "on"
          ? "Say something: the bar should move."
          : state === "denied"
            ? "Microphone access was blocked. Allow it in your browser's address bar, then try again."
            : "Optional: check your microphone before joining."}
      </p>
    </div>
  );
}

const AGENT_STATE: Record<string, string> = {
  connecting: "Aria is joining…",
  initializing: "Aria is joining…",
  listening: "Aria is listening",
  thinking: "Aria is thinking",
  speaking: "Aria is speaking",
};

function InCall() {
  const connection = useConnectionState();
  const { state } = useVoiceAssistant();
  const room = useRoomContext();
  const { localParticipant, isMicrophoneEnabled } = useLocalParticipant();
  const transcriptions = useTranscriptions();
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [transcriptions.length]);

  const connectionLabel =
    connection === ConnectionState.Connected
      ? "Connected"
      : connection === ConnectionState.Reconnecting || connection === ConnectionState.SignalReconnecting
        ? "Reconnecting…"
        : connection === ConnectionState.Connecting
          ? "Connecting…"
          : "Disconnected";

  return (
    <>
      <div className="flex items-center justify-between text-sm">
        <span data-testid="connection-state" data-state={connection}>
          {connectionLabel}
        </span>
        <span className="text-zinc-500" data-testid="agent-state">
          {AGENT_STATE[state] ?? ""}
        </span>
      </div>
      <StartAudio label="Click to hear Aria" className="rounded-md border px-3 py-1 text-sm" />
      <div
        className="h-72 overflow-y-auto rounded-md border border-zinc-200 p-3 text-sm"
        aria-live="polite"
        data-testid="captions"
      >
        {transcriptions.length === 0 && <p className="text-zinc-400">Captions appear here.</p>}
        {transcriptions.map((t) => {
          const mine = t.participantInfo.identity === localParticipant.identity;
          return (
            <p key={t.streamInfo.id} className={mine ? "mb-2 text-right" : "mb-2"}>
              <span className="mr-1 font-medium">{mine ? "You:" : "Aria:"}</span>
              {t.text}
            </p>
          );
        })}
        <div ref={endRef} />
      </div>
      <div className="flex gap-3">
        <button
          type="button"
          onClick={() => localParticipant.setMicrophoneEnabled(!isMicrophoneEnabled)}
          className="flex-1 rounded-md border px-4 py-2"
          data-testid="mute"
          aria-pressed={!isMicrophoneEnabled}
        >
          {isMicrophoneEnabled ? "Mute" : "Unmute"}
        </button>
        <button
          type="button"
          onClick={() => room.disconnect()}
          className="flex-1 rounded-md bg-red-700 px-4 py-2 text-white"
          data-testid="end-call"
        >
          End call
        </button>
      </div>
    </>
  );
}
