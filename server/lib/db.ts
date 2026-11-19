import { neon, type NeonQueryFunction } from "@neondatabase/serverless";

type Sql = NeonQueryFunction<false, false>;

let ready: Promise<Sql> | null = null;

// Connects to the database and makes sure the readings table exists.
// The setup runs once per server instance; after that the same connection is reused.
export function ensureTable(): Promise<Sql> {
  ready ??= setUp().catch((error) => {
    ready = null; // try again on the next request
    throw error;
  });
  return ready;
}

async function setUp(): Promise<Sql> {
  const url = process.env.DATABASE_URL;
  if (!url) {
    throw new Error("DATABASE_URL is not set");
  }
  const sql = neon(url);

  // id is the msg_id from the box, so a message that is sent twice is stored once.
  // box_time is the time in the message, received_at is when the server got it.
  await sql`
    CREATE TABLE IF NOT EXISTS readings (
      id          text PRIMARY KEY,
      box_id      text NOT NULL,
      box_time    timestamptz,
      received_at timestamptz NOT NULL DEFAULT now(),
      data        jsonb NOT NULL
    )`;
  await sql`CREATE INDEX IF NOT EXISTS readings_box_time_idx ON readings (box_time DESC)`;

  // Boxes someone hid from the dashboard. A box shows again as soon as it
  // sends a message that arrived after hidden_at.
  await sql`
    CREATE TABLE IF NOT EXISTS hidden_boxes (
      box_id    text PRIMARY KEY,
      hidden_at timestamptz NOT NULL DEFAULT now()
    )`;

  return sql;
}
