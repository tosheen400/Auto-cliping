"use client";

import Link from "next/link";
import useSWR from "swr";
import { fetcher, type Job } from "@/lib/api";

export default function JobsListPage() {
  const { data, error, isLoading } = useSWR<Job[]>("/api/jobs", fetcher, {
    refreshInterval: 3000,
  });

  if (isLoading) return <p className="text-white/60">Loading…</p>;
  if (error) return <p className="text-red-400">Failed to load jobs</p>;
  if (!data?.length)
    return (
      <div className="card text-white/70">
        No jobs yet. <Link href="/" className="text-accent">Upload a video</Link>
        .
      </div>
    );

  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-semibold tracking-tight">Jobs</h1>
      <ul className="space-y-2">
        {data.map((j) => (
          <li key={j.id}>
            <Link
              href={`/jobs/${j.id}`}
              className="card flex items-center justify-between hover:border-accent"
            >
              <div>
                <div className="font-medium">{j.source_filename}</div>
                <div className="text-xs text-white/60">{j.id}</div>
              </div>
              <div className="text-right">
                <div className="text-sm capitalize">{j.status}</div>
                <div className="text-xs text-white/60">
                  {Math.round(j.progress * 100)}%
                </div>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
