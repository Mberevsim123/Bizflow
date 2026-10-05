
"use client";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import {
  Breadcrumb,
  Header,
  MobileNav,
  Sidebar,
} from "@/components/layout";

import {
  useAppStore,
  useAuthStore,
  useOrganizationStore,
} from "@/stores";

import { Button } from "@/components/ui/button";
import { getAuthToken } from "@/lib/api-client";
import { cn } from "@/lib/utils";

interface DashboardLayoutProps {
  children: React.ReactNode;
}

/**
 * Routes that behave as self-contained workspaces.
 *
 * These pages manage their own internal scrolling and therefore must receive
 * a bounded height from the dashboard instead of participating in the normal
 * page-level vertical scroll flow.
 */
const WORKSPACE_ROUTES = [
  "/ai",
] as const;

const BUSINESS_ROUTE_PREFIXES = [
  "/access",
  "/ai",
  "/analytics",
  "/audit",
  "/billing",
  "/catalog",
  "/crm",
  "/finance",
  "/integrations",
  "/inventory",
  "/payments",
  "/purchasing",
  "/sales",
  "/settings",
] as const;

function requiresBusinessContext(pathname: string) {
  if (pathname === "/organization" || pathname === "/organization/create") {
    return false;
  }

  if (pathname.startsWith("/organization/")) {
    return true;
  }

  return BUSINESS_ROUTE_PREFIXES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );
}

export default function DashboardLayout({
  children,
}: DashboardLayoutProps) {
  const pathname =
    usePathname();
  const router =
    useRouter();

  const {
    sidebarOpen,
    setMobile,
  } = useAppStore();

  const {
    contextMode,
    currentOrganization,
    organizations,
    isLoading:
      orgLoading,
    setCurrentOrganization,
    setLoading:
      setOrgLoading,
  } =
    useOrganizationStore();

  const {
    isAuthenticated,
    isLoading:
      authLoading,
    setLoading:
      setAuthLoading,
  } =
    useAuthStore();

  const [
    mounted,
    setMounted,
  ] = useState(false);

  const isBusinessContext =
    contextMode ===
      "business" &&
    !!currentOrganization;

  const hasAuthToken =
    mounted &&
    !!getAuthToken();

  const needsBusinessContext =
    requiresBusinessContext(
      pathname
    );

  const isWorkspaceRoute =
    useMemo(
      () =>
        WORKSPACE_ROUTES.some(
          (route) =>
            pathname ===
              route ||
            pathname.startsWith(
              `${route}/`
            )
        ),
      [pathname]
    );

  // ---------------------------------------------------------------------------
  // Initial hydration safety
  // ---------------------------------------------------------------------------

  useEffect(() => {
    const mountedTimer =
      window.setTimeout(
        () => {
          setMounted(true);
        },
        0
      );

    const timer =
      window.setTimeout(
        () => {
          if (
            orgLoading
          ) {
            setOrgLoading(
              false
            );
          }

          if (
            authLoading
          ) {
            setAuthLoading(
              false
            );
          }
        },
        1500
      );

    return () => {
      window.clearTimeout(
        mountedTimer
      );
      window.clearTimeout(
        timer
      );
    };
  }, [
    authLoading,
    orgLoading,
    setAuthLoading,
    setOrgLoading,
  ]);

  // ---------------------------------------------------------------------------
  // Responsive sidebar state
  // ---------------------------------------------------------------------------

  useEffect(() => {
    const handleViewportChange =
      () => {
        const isMobile =
          window.innerWidth <
          1024;

        setMobile(
          isMobile
        );

        if (
          isMobile &&
          useAppStore.getState()
            .sidebarOpen
        ) {
          useAppStore
            .getState()
            .setSidebarOpen(
              false
            );
        }
      };

    handleViewportChange();

    window.addEventListener(
      "resize",
      handleViewportChange
    );

    return () => {
      window.removeEventListener(
        "resize",
        handleViewportChange
      );
    };
  }, [setMobile]);

  // ---------------------------------------------------------------------------
  // Close mobile sidebar after route navigation
  // ---------------------------------------------------------------------------

  useEffect(() => {
    if (
      window.innerWidth <
      1024
    ) {
      useAppStore
        .getState()
        .setSidebarOpen(
          false
        );
    }
  }, [pathname]);

  useEffect(() => {
    if (
      mounted &&
      !authLoading &&
      !isAuthenticated &&
      !hasAuthToken
    ) {
      const redirectTarget =
        pathname && pathname !== "/dashboard"
          ? pathname
          : "/dashboard";

      router.replace(
        `/login?redirect=${encodeURIComponent(
          redirectTarget
        )}`
      );
    }
  }, [
    authLoading,
    hasAuthToken,
    isAuthenticated,
    mounted,
    pathname,
    router,
  ]);

  useEffect(() => {
    if (
      mounted &&
      !orgLoading &&
      needsBusinessContext &&
      !isBusinessContext &&
      organizations.length > 0
    ) {
      setCurrentOrganization(
        organizations[0]
      );
    }
  }, [
    isBusinessContext,
    mounted,
    needsBusinessContext,
    orgLoading,
    organizations,
    setCurrentOrganization,
  ]);

  useEffect(() => {
    if (
      mounted &&
      !orgLoading &&
      needsBusinessContext &&
      !isBusinessContext &&
      organizations.length === 0
    ) {
      router.replace("/dashboard");
    }
  }, [
    isBusinessContext,
    mounted,
    needsBusinessContext,
    orgLoading,
    organizations.length,
    router,
  ]);

  // ---------------------------------------------------------------------------
  // Initial loading state
  // ---------------------------------------------------------------------------

  if (
    !mounted ||
    (
      authLoading &&
      orgLoading
    )
  ) {
    return (
      <div className="flex h-[100dvh] items-center justify-center overflow-hidden bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />

          <p className="text-xs font-medium text-muted-foreground">
            Loading
            workspace...
          </p>
        </div>
      </div>
    );
  }

  if (
    !isAuthenticated
    && !hasAuthToken
  ) {
    return (
      <div className="flex h-[100dvh] items-center justify-center overflow-hidden bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />

          <p className="text-xs font-medium text-muted-foreground">
            Redirecting
            to login...
          </p>
        </div>
      </div>
    );
  }

  if (
    needsBusinessContext &&
    !isBusinessContext
  ) {
    return (
      <div className="flex h-[100dvh] items-center justify-center overflow-hidden bg-background px-4">
        <div className="w-full max-w-md rounded-md border bg-card p-6 text-center shadow-sm">
          <p className="text-sm font-medium text-muted-foreground">
            Business workspace required
          </p>

          <h1 className="mt-2 text-xl font-semibold tracking-tight text-foreground">
            Select a business to continue
          </h1>

          <p className="mt-2 text-sm text-muted-foreground">
            This page is available inside a business workspace.
          </p>

          <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-center">
            <Button asChild>
              <Link href="/organization">
                Open Businesses
              </Link>
            </Button>

            <Button
              asChild
              variant="outline"
            >
              <Link href="/organization/create">
                Create Business
              </Link>
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-[100dvh] min-h-0 overflow-hidden bg-background antialiased">
      {/* Persistent dashboard sidebar */}
      <Sidebar />

      {/* Main dashboard column */}
      <div
        className={cn(
          "flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden transition-[margin] duration-300",
          sidebarOpen
            ? "lg:ml-64"
            : "lg:ml-[4.75rem]"
        )}
      >
        {/* Dashboard header */}
        <div className="shrink-0">
          <Header />
        </div>

        {/* Dashboard content viewport */}
        <main
          className={cn(
            "bf-workspace min-h-0 min-w-0 flex-1 overflow-x-hidden",
            isWorkspaceRoute
              ? "overflow-y-hidden"
              : "overflow-y-auto",
            !isWorkspaceRoute &&
              "pb-[calc(4rem+env(safe-area-inset-bottom))] lg:pb-6"
          )}
        >
          <div
            className={cn(
              "mx-auto w-full max-w-[1680px] px-4 md:px-6 2xl:px-8",
              isWorkspaceRoute
                ? "flex h-full min-h-0 flex-col py-4"
                : "py-4"
            )}
          >
            {/* Breadcrumb */}
            <div
              className={cn(
                "-mx-4 shrink-0 overflow-x-auto px-4 [-ms-overflow-style:none] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden",
                "md:mx-0 md:overflow-visible md:px-0",
                isWorkspaceRoute
                  ? "mb-4"
                  : "mb-4"
              )}
            >
              <Breadcrumb className="min-w-max" />
            </div>

            {/* Dashboard page */}
            <div
              className={cn(
                "min-w-0",
                isWorkspaceRoute
                  ? "min-h-0 flex-1 overflow-hidden"
                  : ""
              )}
            >
              {children}
            </div>
          </div>
        </main>

        {/* Mobile navigation */}
        <div className="shrink-0 lg:hidden">
          <MobileNav />
        </div>
      </div>
    </div>
  );
}
