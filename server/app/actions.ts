"use server";

import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { ensureTable } from "@/lib/db";
import { SESSION_COOKIE, isValidSession } from "@/lib/session";

// Hides a box's strip from the dashboard until it sends a new message.
export async function hideBox(boxId: string): Promise<void> {
  await saveChoice(boxId, "hidden");
}

// Shows a box's strip, even when it is silent, until someone hides it again.
export async function showBox(boxId: string): Promise<void> {
  await saveChoice(boxId, "shown");
}

async function saveChoice(boxId: unknown, state: "hidden" | "shown"): Promise<void> {
  const id = await checkRequest(boxId);
  const sql = await ensureTable();
  await sql`
    INSERT INTO hidden_boxes (box_id, hidden_at, state) VALUES (${id}, now(), ${state})
    ON CONFLICT (box_id) DO UPDATE SET hidden_at = now(), state = ${state}`;
  revalidatePath("/");
}

// Only logged-in users may hide or show boxes, and only with a sensible box name.
async function checkRequest(boxId: unknown): Promise<string> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!(await isValidSession(token))) {
    throw new Error("Not logged in");
  }
  if (typeof boxId !== "string" || boxId.length === 0 || boxId.length > 100) {
    throw new Error("Invalid box name");
  }
  return boxId;
}
