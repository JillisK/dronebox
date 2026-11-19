// The "entry ticket" a browser gets after logging in, kept in a cookie.
// It is a code calculated from PAGE_PASSWORD, so the password itself is never
// in the cookie, and changing PAGE_PASSWORD makes every old ticket invalid.

export const SESSION_COOKIE = "dronebox_session";
export const SESSION_DAYS = 30;

export async function sessionToken(password: string): Promise<string> {
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(password),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign("HMAC", key, encoder.encode("drone-box-session-v1"));
  return Array.from(new Uint8Array(signature), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export async function isValidSession(cookieValue: string | undefined): Promise<boolean> {
  const password = process.env.PAGE_PASSWORD;
  if (!password || !cookieValue) return false;
  return safeEqual(cookieValue, await sessionToken(password));
}

// Compares two texts in a way that takes the same time wherever they differ,
// so the time it takes gives no hint about the right value.
export function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let difference = 0;
  for (let i = 0; i < a.length; i++) {
    difference |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return difference === 0;
}
