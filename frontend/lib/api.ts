export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type JobStatus =
  | "pending"
  | "transcribing"
  | "detecting"
  | "generating_hooks"
  | "clipping"
  | "done"
  | "failed";

export interface Word {
  start: number;
  end: number;
  text: string;
}

export interface TranscriptSegment {
  start: number;
  end: number;
  text: string;
  words: Word[];
}

export interface Transcript {
  language: string;
  duration: number;
  segments: TranscriptSegment[];
}

export interface CaptionStyle {
  font: string;
  font_size: number;
  primary_color: string;
  outline_color: string;
  highlight_color: string;
  outline: number;
  shadow: number;
  alignment: number;
  margin_v: number;
}

export interface Clip {
  id: string;
  job_id: string;
  index: number;
  start: number;
  end: number;
  title: string;
  hook: string;
  score: number;
  aspect: "9:16" | "1:1" | "16:9";
  caption_style: CaptionStyle;
  words: Word[];
  raw_path?: string | null;
  rendered_path?: string | null;
  thumbnail_path?: string | null;
}

export interface Job {
  id: string;
  status: JobStatus;
  progress: number;
  message: string;
  source_path: string;
  source_filename: string;
  duration: number;
  transcript?: Transcript | null;
  clips: Clip[];
  error?: string | null;
}

export const fileUrl = (relPath?: string | null) =>
  relPath ? `${API_URL}/files/${relPath}` : "";

export const fetcher = async <T>(path: string): Promise<T> => {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
};

export async function uploadVideo(file: File): Promise<{ job_id: string }> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API_URL}/api/upload`, {
    method: "POST",
    body: fd,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function editClip(
  jobId: string,
  clipId: string,
  patch: Partial<{
    start: number;
    end: number;
    title: string;
    hook: string;
    aspect: Clip["aspect"];
    caption_style: Partial<CaptionStyle>;
    words: Word[];
    rerender: boolean;
  }>,
): Promise<Clip> {
  const res = await fetch(
    `${API_URL}/api/jobs/${jobId}/clips/${clipId}/edit`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    },
  );
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function rerenderClip(jobId: string, clipId: string) {
  const res = await fetch(
    `${API_URL}/api/jobs/${jobId}/clips/${clipId}/rerender`,
    { method: "POST" },
  );
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export const downloadUrl = (jobId: string, clipId: string) =>
  `${API_URL}/api/jobs/${jobId}/clips/${clipId}/download`;
