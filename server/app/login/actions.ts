"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { SESSION_COOKIE, SESSION_DAYS, safeEqual, sessionToken } from "@/lib/session";

export type LoginState = { error?: string };

// Runs on the server when the login form is sent.
export async function logIn(_previous: LoginState, formData: FormData): Promise<LoginState> {
  const password = process.env.PAGE_PASSWORD;
  if (!password) {
    return { error: "The page password is not set on the server yet." };
  }

  const entered = formData.get("password");
  if (typeof entered !== "string" || !safeEqual(entered, password)) {
    return { error: "That password is not correct." };
  }

  (await cookies()).set(SESSION_COOKIE, await sessionToken(password), {
    httpOnly: true, // page scripts can't read it
    secure: process.env.NODE_ENV === "production", // only over https once online
    sameSite: "lax",
    path: "/",
    maxAge: SESSION_DAYS * 24 * 60 * 60,
  });
  redirect("/");
}

// Runs on the server when "Log out" is clicked: removes the entry ticket.
export async function logOut(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
  redirect("/login");
}
