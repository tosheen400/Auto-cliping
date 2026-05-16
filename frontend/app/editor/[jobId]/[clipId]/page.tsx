"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import useSWR from "swr";
import {
  editClip,
  fetcher,
  fileUrl,
  rerenderClip,
  type CaptionStyle,
  type Clip,
  type Job,
} from "@/lib/api";

const ASPECTS: Clip["aspect"][] = ["9:16", "1:1", "16:9"];

export default function EditorPage() {
  const { jobId, clipId } = useParams<{ jobId: string; clipId: string }>();
  const { data: job, mutate } = useSWR<Job>(
    jobId ? `/api/jobs/${jobId}` : null,
    fetcher,
    { refreshInterval: 4000 },
  );

  const clip = job?.clips.find((c) => c.id === clipId);

  // Local edit buffers
  const [start, setStart] = useState<number>(0);
  const [end, setEnd] = useState<number>(0);
  const [title, setTitle] = useState("");
  const [hook, setHook] = useState("");
  const [aspect, setAspect] = useState<Clip["aspect"]>("9:16");
  const [style, setStyle] = useState<CaptionStyle | null>(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!clip) return;
    setStart(clip.start);
    setEnd(clip.end);
    setTitle(clip.title);
    setHook(clip.hook);
    setAspect(clip.aspect);
    setStyle(clip.caption_style);
  }, [clip?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!job || !clip || !style) {
    return <p className="text-white/60">Loading editor…</p>;
  }

  const dirty =
    start !== clip.start ||
    end !== clip.end ||
    title !== clip.title ||
    hook !== clip.hook ||
    aspect !== clip.aspect ||
    JSON.stringify(style) !== JSON.stringify(clip.caption_style);

  async function save(rerender = true) {
    if (!clip) return;
    setSaving(true);
    setMsg(null);
    try {
      await editClip(jobId, clipId, {
        start,
        end,
        title,
        hook,
        aspect,
        caption_style: style!,
        rerender,
      });
      setMsg(rerender ? "Saved — re-rendering…" : "Saved");
      mutate();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function regen() {
    setSaving(true);
    try {
      await rerenderClip(jobId, clipId);
      setMsg("Re-rendering…");
      mutate();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <div className="space-y-4">
        <div className="aspect-[9/16] max-h-[80vh] overflow-hidden rounded-xl border border-border bg-black">
          {clip.rendered_path ? (
            <video
              key={clip.rendered_path}
              src={fileUrl(clip.rendered_path)}
              controls
              className="h-full w-full"
              poster={fileUrl(clip.thumbnail_path)}
            />
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-white/50">
              Rendering…
            </div>
          )}
        </div>

        <div className="card space-y-2">
          <div className="text-sm font-semibold">Transcript (this clip)</div>
          <div className="max-h-48 overflow-auto text-sm leading-relaxed text-white/80">
            {clip.words.length === 0 ? (
              <span className="text-white/50">No word timings</span>
            ) : (
              clip.words.map((w, i) => (
                <span key={i} className="mr-1">
                  {w.text}
                </span>
              ))
            )}
          </div>
        </div>
      </div>

      <aside className="space-y-4">
        <section className="card space-y-3">
          <h3 className="text-sm font-semibold">Trim</h3>
          <div className="grid grid-cols-2 gap-2">
            <label className="text-xs text-white/60">
              Start (s)
              <input
                type="number"
                step="0.1"
                value={start}
                onChange={(e) => setStart(parseFloat(e.target.value))}
                className="input mt-1"
              />
            </label>
            <label className="text-xs text-white/60">
              End (s)
              <input
                type="number"
                step="0.1"
                value={end}
                onChange={(e) => setEnd(parseFloat(e.target.value))}
                className="input mt-1"
              />
            </label>
          </div>
          <p className="text-xs text-white/50">
            Length: {(end - start).toFixed(1)}s · Source: {job.duration.toFixed(1)}s
          </p>
        </section>

        <section className="card space-y-3">
          <h3 className="text-sm font-semibold">Hook & title</h3>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Title"
            className="input"
          />
          <textarea
            value={hook}
            onChange={(e) => setHook(e.target.value)}
            placeholder="Opening hook line"
            rows={3}
            className="textarea"
          />
        </section>

        <section className="card space-y-3">
          <h3 className="text-sm font-semibold">Format</h3>
          <div className="flex gap-2">
            {ASPECTS.map((a) => (
              <button
                key={a}
                type="button"
                onClick={() => setAspect(a)}
                className={
                  "flex-1 rounded-md border px-3 py-2 text-sm " +
                  (aspect === a
                    ? "border-accent bg-accent text-white"
                    : "border-border bg-bg text-white/80")
                }
              >
                {a}
              </button>
            ))}
          </div>
        </section>

        <section className="card space-y-3">
          <h3 className="text-sm font-semibold">Caption style</h3>
          <label className="block text-xs text-white/60">
            Font size
            <input
              type="number"
              value={style.font_size}
              onChange={(e) =>
                setStyle({ ...style, font_size: parseInt(e.target.value, 10) })
              }
              className="input mt-1"
            />
          </label>
          <label className="block text-xs text-white/60">
            Outline thickness
            <input
              type="number"
              value={style.outline}
              onChange={(e) =>
                setStyle({ ...style, outline: parseInt(e.target.value, 10) })
              }
              className="input mt-1"
            />
          </label>
          <label className="block text-xs text-white/60">
            Bottom margin
            <input
              type="number"
              value={style.margin_v}
              onChange={(e) =>
                setStyle({ ...style, margin_v: parseInt(e.target.value, 10) })
              }
              className="input mt-1"
            />
          </label>
          <label className="block text-xs text-white/60">
            Highlight color (ASS, e.g. &amp;H0000FFFF for yellow)
            <input
              value={style.highlight_color}
              onChange={(e) =>
                setStyle({ ...style, highlight_color: e.target.value })
              }
              className="input mt-1"
            />
          </label>
        </section>

        <div className="flex flex-col gap-2">
          <button
            onClick={() => save(true)}
            disabled={saving || !dirty}
            className="btn-primary"
          >
            {saving ? "Saving…" : "Save & re-render"}
          </button>
          <button
            onClick={() => save(false)}
            disabled={saving || !dirty}
            className="btn-ghost"
          >
            Save without re-render
          </button>
          <button onClick={regen} disabled={saving} className="btn-ghost">
            Re-render only
          </button>
          {msg && <p className="text-xs text-white/60">{msg}</p>}
        </div>
      </aside>
    </div>
  );
}
