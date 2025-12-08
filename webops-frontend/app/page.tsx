"use client";

import { signIn, useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function HomePage() {
  const { data: session, status } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (session) {
      router.push("/setup");
    }
  }, [session, router]);

  if (status === "loading") {
    return (
      <main className="flex h-screen items-center justify-center">
        <div className="text-sm text-neutral-300">Loading...</div>
      </main>
    );
  }

  if (session) return null;

  return (
    <main className="flex h-screen items-center justify-center bg-gradient-to-br from-neutral-950 via-neutral-900 to-neutral-800">
      <div className="w-full max-w-md rounded-2xl bg-neutral-900/80 p-8 shadow-xl border border-neutral-800">
        <h1 className="mb-2 text-2xl font-semibold text-white">
          WebOps Agentic AI
        </h1>
        <p className="mb-6 text-sm text-neutral-400">
          Sign in to configure your WebOps environment and start chatting with
          your agentic assistant.
        </p>

        <button
          onClick={() => signIn("github", { callbackUrl: "/setup" })}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-neutral-700 bg-neutral-800 px-4 py-3 text-sm font-medium text-neutral-50 hover:bg-neutral-700 transition"
        >
          <span>Sign in with GitHub</span>
        </button>
      </div>
    </main>
  );
}
