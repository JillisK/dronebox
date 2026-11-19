# Drone box server

The web server for the drone sample box. It receives the box's messages, stores them in a Neon (Postgres) database and shows them on a dashboard. It is a Next.js project that runs on Vercel.

## What it does

- `POST /api/readings`: the box sends its messages here, with the header `Authorization: Bearer <API_KEY>`. Each message is stored once, by its `info.msg_id`.
- `/`: the dashboard, with the latest position of each box and the newest 100 messages. Only visible after logging in.
- `/login`: the login page. After logging in, the browser stays logged in for 30 days.

## Settings

Put these in `.env.local` for testing on your own computer, and in Vercel under Settings → Environment Variables for the online version. Never commit them.

| Name | What it is |
| --- | --- |
| `API_KEY` | The key the box sends, the same as `api_key` in the box's `config.json` |
| `DATABASE_URL` | The Neon connection string, from Vercel → Storage → the database |
| `PAGE_PASSWORD` | The password for the dashboard. Changing it logs everyone out |

## Running it locally

```
npm install
npm run dev
```

Then open http://localhost:3000. The `readings` table is created automatically on the first request.

## Files

- `app/page.tsx`: the dashboard
- `app/login/`: the login page, logging in and logging out
- `app/api/readings/route.ts`: receives and stores the box's messages
- `proxy.ts`: sends visitors who are not logged in to `/login`
- `lib/db.ts`: the database connection and the `readings` table
- `lib/session.ts`: the login cookie
