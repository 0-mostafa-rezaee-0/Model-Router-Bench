<h1 align="center">Frontend</h1>

# 1. Purpose

A small Next.js dashboard: the benchmark tables and a playground that shows each routing decision step by step.

# 2. Contents

| Path | What it is |
| --- | --- |
| [`app/`](app/) | Pages, layout and styles (App Router) |
| [`lib/`](lib/) | Typed API client and the bundled results snapshot |
| `package.json` | Scripts: `dev`, `build`, `start`, `typecheck` |
| `tsconfig.json`, `next.config.mjs`, `next-env.d.ts` | TypeScript and Next.js settings |

# 3. Usage

```bash
cd frontend
npm ci
npm run dev          # http://localhost:3000, expects the API at http://localhost:8000
```

Set `NEXT_PUBLIC_API_URL` to point at another API. Without a running API the tables fall back to the bundled snapshot, so the dashboard can be deployed on its own; the playground needs the API.
