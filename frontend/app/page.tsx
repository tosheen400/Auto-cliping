"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { uploadVideo } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const { job_id } = await uploadVideo(file);
      router.push(`/jobs/${job_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-10">
      <section className="space-y-4">
        <h1 className="text-3xl font-semibold tracking-tight">
          Turn long videos into short, shareable clips.
        </h1>
        <p className="max-w-2xl text-white/70">
          Upload a podcast, lecture, or stream. We&apos;ll transcribe it,
          surface the best moments, write hooks, and burn in word-level
          subtitles. Then fine-tune any clip in the manual editor.
        </p>
      </section>

      <form onSubmit={handleUpload} className="card space-y-4">
        <label className="block text-sm font-medium">Source video</label>
        <input
          type="file"
          accept="video/*"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="input file:mr-3 file:rounded file:border-0 file:bg-accent file:px-3 file:py-1 file:text-white"
        />
        {error && <p className="text-sm text-red-400">{error}</p>}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={!file || busy}
            className="btn-primary"
          >
            {busy ? "Uploading…" : "Upload & auto-clip"}
          </button>
        </div>
      </form>

      <section className="grid gap-4 md:grid-cols-3">
        {[
          { t: "Auto-clip", d: "Best moments cut into 30-90s clips." },
          { t: "Subtitles", d: "Word-level captions, karaoke highlight." },
          { t: "AI hooks", d: "LLM-generated titles + opening lines." },
        ].map((f) => (
          <div key={f.t} className="card">
            <div className="text-sm font-semibold text-accent">{f.t}</div>
            <div className="mt-1 text-sm text-white/70">{f.d}</div>
          </div>
        ))}
      </section>
    </div>
  );
}
