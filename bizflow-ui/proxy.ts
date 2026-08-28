import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

const PUBLIC_ROUTES = [
  "/",
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
  "/verify-email",
  "/verify-phone",
  "/health",
]

const AUTH_ROUTES = [
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
]

function isPublicRoute(pathname: string): boolean {
  return PUBLIC_ROUTES.some((route) => {
    if (route === "/") return pathname === "/"
    return pathname === route || pathname.startsWith(`${route}/`)
  })
}

function isAuthRoute(pathname: string): boolean {
  return AUTH_ROUTES.some((route) => {
    return pathname === route || pathname.startsWith(`${route}/`)
  })
}

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl

  // Determine auth state by evaluating the cookie set by setAuthToken
  const token = request.cookies.get("bizflow_token")?.value

  const authenticated = Boolean(token)
  const publicRoute = isPublicRoute(pathname)
  const authRoute = isAuthRoute(pathname)

  // 1. Authenticated users trying to access auth pages (login, register, etc.)
  if (authenticated && authRoute) {
    // Avoid redirect loop if already navigating to dashboard
    if (pathname !== "/dashboard") {
      return NextResponse.redirect(new URL("/dashboard", request.url))
    }
  }

  // 2. Unauthenticated users trying to access protected routes
  if (!authenticated && !publicRoute) {
    const loginUrl = new URL("/login", request.url)
    const redirectTarget = `${pathname}${search}`

    // Avoid setting redirect query if already pointing to login
    if (pathname !== "/login") {
      loginUrl.searchParams.set("redirect", redirectTarget)
      return NextResponse.redirect(loginUrl)
    }
  }

  return NextResponse.next()
}

export const config = {
  matcher: [
    /*
     * Match all request paths except for:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - api/ (backend API proxy routes)
     * - static assets (.svg, .png, .jpeg, etc.)
     */
    "/((?!_next/static|_next/image|favicon.ico|api|.*\\..*).*)",
  ],
}