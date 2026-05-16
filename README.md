# Auto-Clipping

AI-powered tool that turns long videos (podcasts, streams, lectures) into short, shareable clips with subtitles, AI-generated hooks, and a manual editor.

## Features

- **Auto-clipping** — split long videos into standalone short clips
- **Subtitles** — word-level captions burned into video (Whisper)
- **Moment detection** — finds energy spikes, laughter, key topics
- **AI hooks** — LLM-generated catchy titles per clip
- **Manual edit mode** — trim, restyle, re-caption before export

## Architecture

```
Auto-cliping/
├── backend/      FastAPI + Celery worker pipeline
├── frontend/     Next.js + TypeScript + Tailwind
└── docker-compose.yml
```

### Pipeline

```
upload → transcribe (Whisper) → detect moments → cut clips
       → generate hooks (LLM) → burn subtitles (ffmpeg) → ready
```

## Quick start

```bash
cp .env.example .env       # add your OPENAI_API_KEY (optional)
docker-compose up --build
```

Open http://localhost:3000

## Stack

- **Backend**: Python 3.11, FastAPI, Celery, Redis, ffmpeg, faster-whisper, OpenAI
- **Frontend**: Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS
- **Storage**: Local filesystem (swap for S3 in production)

## Development

See [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md).

## Hosting on Android (Termux)

See [`TERMUX.md`](TERMUX.md) for a step-by-step guide. Note: Termux can't run local Whisper, so you must use the OpenAI transcription provider on Android.
