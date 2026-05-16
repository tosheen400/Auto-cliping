# Frontend

Next.js 14 App Router + TypeScript + Tailwind.

## Pages

- `/`               Landing + upload
- `/jobs/[id]`      Job progress + clip gallery
- `/editor/[jobId]/[clipId]`  Manual editor (trim, restyle captions, regenerate hook)

## Run

```bash
npm install
npm run dev
```

`NEXT_PUBLIC_API_URL` must point at the backend (default `http://localhost:8000`).
