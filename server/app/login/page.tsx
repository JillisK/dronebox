"use client";

import { useActionState } from "react";
import { Masthead } from "../components/Masthead";
import { logIn, type LoginState } from "./actions";

const startState: LoginState = {};

export default function LoginPage() {
  const [state, formAction, pending] = useActionState(logIn, startState);
  const failed = Boolean(state.error);

  return (
    <>
      <Masthead />

      <main className="login">
        {/* One strip, like the box strips on the dashboard. The edge turns red on a wrong password. */}
        <form action={formAction} className="login-strip" data-failed={failed}>
          <div className="login-edge" aria-hidden="true" />
          <div className="login-body">
            <h1>Drone sample box</h1>
            <p className="login-lead">Please log in to see where the box is.</p>

            <label htmlFor="password">Password</label>
            <input
              id="password"
              name="password"
              type="password"
              className="login-input"
              autoComplete="current-password"
              required
              autoFocus
              aria-invalid={failed}
              aria-describedby={failed ? "login-error" : undefined}
            />
            {failed && (
              <p id="login-error" className="login-error" role="alert">
                {state.error}
              </p>
            )}

            <button type="submit" className="button button-wide" disabled={pending}>
              {pending ? "Logging in…" : "Log in"}
            </button>
          </div>
        </form>
      </main>
    </>
  );
}
