export async function POST(request: Request) {
  // 1. Check the key
  const key = process.env.API_KEY;
  const auth = request.headers.get("authorization");
  if (!key || auth !== `Bearer ${key}`) {
    return Response.json({ error: "unauthorized" }, { status: 401 });
  }

  // 2. Read the message
  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "invalid JSON" }, { status: 400 });
  }

  // 3. Log it (visible in Vercel Logs) and reply
  console.log("received:", JSON.stringify(body));
  return Response.json({ accepted: body.readings?.length ?? 0 });
}