import { ensureTable } from "@/lib/db";

const MAX_READINGS = 50;

type Reading = {
  info: { msg_id: string; box_id: string; time: string };
};

export async function POST(request: Request) {
  // 1. Check the key
  const key = process.env.API_KEY;
  const auth = request.headers.get("authorization");
  if (!key || auth !== `Bearer ${key}`) {
    return Response.json({ error: "unauthorized" }, { status: 401 });
  }

  // 2. Read the message
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "invalid JSON" }, { status: 400 });
  }

  // 3. Check that it holds 1 to 50 readings, each with an id, box and time
  const readings = (body as { readings?: unknown } | null)?.readings;
  if (
    !Array.isArray(readings) ||
    readings.length === 0 ||
    readings.length > MAX_READINGS ||
    !readings.every(isReading)
  ) {
    return Response.json({ error: "invalid readings" }, { status: 400 });
  }

  // 4. Store each reading; one that was already stored is skipped
  const sql = await ensureTable();
  for (const reading of readings) {
    await sql`
      INSERT INTO readings (id, box_id, box_time, data)
      VALUES (${reading.info.msg_id}, ${reading.info.box_id}, ${reading.info.time}, ${JSON.stringify(reading)}::jsonb)
      ON CONFLICT (id) DO NOTHING`;
  }

  console.log(`stored ${readings.length} reading(s) from ${readings[0].info.box_id}`);
  return Response.json({ accepted: readings.length });
}

function isReading(value: unknown): value is Reading {
  if (typeof value !== "object" || value === null) return false;
  const info = (value as { info?: unknown }).info;
  if (typeof info !== "object" || info === null) return false;
  const { msg_id, box_id, time } = info as Record<string, unknown>;
  return (
    isShortText(msg_id) &&
    isShortText(box_id) &&
    typeof time === "string" &&
    !Number.isNaN(Date.parse(time))
  );
}

function isShortText(value: unknown): value is string {
  return typeof value === "string" && value.length > 0 && value.length <= 100;
}
