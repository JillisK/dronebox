import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE, isValidSession } from "@/lib/session";

// Only logged-in browsers see the dashboard. Everyone else is sent to /login.
export async function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // The box sends its readings with its own key; the route checks that key.
  if (request.method === "POST" && pathname === "/api/readings") {
    return NextResponse.next();
  }

  // The login page itself has to be reachable without logging in.
  if (pathname === "/login") {
    return NextResponse.next();
  }

  if (await isValidSession(request.cookies.get(SESSION_COOKIE)?.value)) {
    return NextResponse.next();
  }

  if (request.method === "GET" || request.method === "HEAD") {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return new NextResponse("Please log in.", { status: 401 });
}

export const config = {
  matcher: ["/((?!_next/|logos/|favicon.ico).*)"],
};
