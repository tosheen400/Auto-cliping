"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import useSWR from "swr";
import { downloadUrl, fetcher, fileUrl, type Job } from "@/lib/api";

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data, error, isLoading } = useSWR<Job>(
    id ? `/api/jobs/${id}` : null,
    fetcher,
    { refreshInterval: 2000 },
  );

  if (isLoading) return <p className="text-white/60">Loading…</p>;
  if (error) return <p className="text-red-400">Failed to load job</p>;
  if (!data) return null;

  const pct = Math.round(data.progress * 100);
  const isDone = data.status === "done";
  const isFailed = data.status === "failed";

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold">{data.source_filename}</h1>
          <span className="rounded-full bg-panel px-3 py-1 text-xs uppercase tracking-wide text-white/70">
            {data.status}
          </span>
        </div>
        {!isDone && !isFailed && (
          <>
            <div className="h-2 overflow-hidden rounded bg-panel">
              <div
                className="h-full bg-accent transition-all"
                style={{ width: `${pct}%` }}
              />
            </div>
            <p className="text-sm text-white/60">
              {pct}% — {data.message}
            </p>
          </>
        )}
        {isFailed && (
          <p className="text-sm text-red-400">{data.error || "Failed"}</p>
        )}
      </header>

      {data.clips.length > 0 && (
        <section>
          <h2 className="mb-3 text-lg font-semibold">
            Clips ({data.clips.length})
          </h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {data.clips.map((c) => (
              <div key={c.id} className="card flex flex-col gap-3">
                <div className="aspect-[9/16] overflow-hidden rounded-lg bg-black">
                  {c.rendered_path ? (
                    <video
                      src={fileUrl(c.rendered_path)}
                      controls
                      className="h-full w-full"
                      poster={fileUrl(c.thumbnail_path)}
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center text-xs text-white/50">
                      Rendering…
                    </div>
                  )}
                </div>
                <div className="space-y-1">
                  <div className="font-medium">{c.title || "Untitled"}</div>
                  <div className="text-xs text-white/60">
                    {c.start.toFixed(1)}s → {c.end.toFixed(1)}s ·{" "}
                    {(c.end - c.start).toFixed(1)}s · score{" "}
                    {c.score.toFixed(1)}
                  </div>
                  {c.hook && (
                    <p className="text-sm italic text-white/80">
                      &ldquo;{c.hook}&rdquo;
                    </p>
                  )}
                </div>
                <div className="mt-auto flex gap-2">
                  <Link
                    href={`/editor/${data.id}/${c.id}`}
                    className="btn-ghost flex-1"
                  >
                    Edit
                  </Link>
                  <a
                    href={downloadUrl(data.id, c.id)}
                    className="btn-primary flex-1"
                    aria-disabled={!c.rendered_path}
                  >
                    Download
                  </a>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
