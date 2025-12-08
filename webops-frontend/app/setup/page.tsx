"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { signOut } from "next-auth/react";

type SettingsForm = {
  GROQ_API_KEY: string;
  GITHUB_API_KEY: string;
  GITHUB_REPO: string;
  DOCKERHUB_USERNAME: string;
  DOCKERHUB_PASSWORD: string;
  DOCKERHUB_REPO: string;
  DOCKERFILE_DIR: string;
  REPO_PATH: string;
};

const defaultValues: SettingsForm = {
  GROQ_API_KEY: "",
  GITHUB_API_KEY: "",
  GITHUB_REPO: "",
  DOCKERHUB_USERNAME: "",
  DOCKERHUB_PASSWORD: "",
  DOCKERHUB_REPO: "",
  DOCKERFILE_DIR: ".",
  REPO_PATH: "",
};

export default function SetupPage() {
  const [form, setForm] = useState<SettingsForm>(defaultValues);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  const handleChange =
    (key: keyof SettingsForm) =>
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setForm((prev) => ({ ...prev, [key]: e.target.value }));
    };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const res = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(data.error ?? "Failed to save settings");
      } else {
        router.push("/chat");
      }
    } catch (err) {
      setError("Unexpected error saving settings");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen flex-col bg-neutral-950 text-neutral-100">
      <header className="flex items-center justify-between border-b border-neutral-800 px-6 py-4">
        <div>
          <h1 className="text-lg font-semibold">Environment Setup</h1>
          <p className="text-xs text-neutral-400">
            Configure keys for your Agentic WebOps backend.
          </p>
        </div>
        <button
          onClick={() => signOut({ callbackUrl: "/" })}
          className="text-xs text-neutral-400 hover:text-neutral-200"
        >
          Sign out
        </button>
      </header>

      <div className="mx-auto w-full max-w-3xl flex-1 px-4 py-6">
        <form
          onSubmit={handleSubmit}
          className="space-y-6 rounded-2xl border border-neutral-800 bg-neutral-900/60 p-6 shadow-lg"
        >
          <section className="space-y-3">
            <h2 className="text-sm font-medium text-neutral-200">LLM / Groq</h2>
            <div className="grid gap-3">
              <Field
                label="GROQ_API_KEY"
                type="password"
                value={form.GROQ_API_KEY}
                onChange={handleChange("GROQ_API_KEY")}
              />
            </div>
          </section>

          <section className="space-y-3">
            <h2 className="text-sm font-medium text-neutral-200">
              GitHub Actions / GitOps
            </h2>
            <div className="grid gap-3">
              <Field
                label="GITHUB_API_KEY"
                type="password"
                value={form.GITHUB_API_KEY}
                onChange={handleChange("GITHUB_API_KEY")}
              />
              <Field
                label="GITHUB_REPO"
                value={form.GITHUB_REPO}
                onChange={handleChange("GITHUB_REPO")}
                helper='Format: "username/repo"'
              />
            </div>
          </section>

          <section className="space-y-3">
            <h2 className="text-sm font-medium text-neutral-200">
              DockerHub Deployment
            </h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field
                label="DOCKERHUB_USERNAME"
                value={form.DOCKERHUB_USERNAME}
                onChange={handleChange("DOCKERHUB_USERNAME")}
              />
              <Field
                label="DOCKERHUB_PASSWORD"
                type="password"
                value={form.DOCKERHUB_PASSWORD}
                onChange={handleChange("DOCKERHUB_PASSWORD")}
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field
                label="DOCKERHUB_REPO"
                value={form.DOCKERHUB_REPO}
                onChange={handleChange("DOCKERHUB_REPO")}
              />
              <Field
                label="DOCKERFILE_DIR"
                value={form.DOCKERFILE_DIR}
                onChange={handleChange("DOCKERFILE_DIR")}
                helper="Path to directory containing Dockerfile"
              />
            </div>
          </section>

          <section className="space-y-3">
            <h2 className="text-sm font-medium text-neutral-200">
              K8s YAML Agent / GitPython
            </h2>
            <Field
              label="REPO_PATH"
              value={form.REPO_PATH}
              onChange={handleChange("REPO_PATH")}
              helper="Local path used by your backend agent"
            />
          </section>

          {error && (
            <p className="text-sm text-red-400 rounded-md bg-red-950/40 px-3 py-2 border border-red-900/80">
              {error}
            </p>
          )}

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-60"
            >
              {loading ? "Saving..." : "Save & Continue to Chat"}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}

type FieldProps = {
  label: string;
  value: string;
  type?: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  helper?: string;
};

function Field({ label, value, type = "text", onChange, helper }: FieldProps) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs font-medium text-neutral-300">{label}</label>
      <input
        type={type}
        value={value}
        onChange={onChange}
        className="rounded-lg border border-neutral-700 bg-neutral-900 px-3 py-2 text-sm text-neutral-100 placeholder:text-neutral-500 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
        autoComplete="off"
      />
      {helper && (
        <span className="text-[11px] text-neutral-500">{helper}</span>
      )}
    </div>
  );
}
