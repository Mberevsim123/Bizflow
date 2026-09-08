
"use client";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import { usePathname } from "next/navigation";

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

export default function DashboardLayout({
  children,
}: DashboardLayoutProps) {
  const pathname =
    usePathname();

  const {
    sidebarOpen,
    setMobile,
  } = useAppStore();

  const {
    isLoading:
      orgLoading,
    setLoading:
      setOrgLoading,
  } =
    useOrganizationStore();

  const {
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
    setMounted(true);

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
            : "lg:ml-20"
        )}
      >
        {/* Dashboard header */}
        <div className="shrink-0">
          <Header />
        </div>

        {/* Dashboard content viewport */}
        <main
          className={cn(
            "min-h-0 min-w-0 flex-1 overflow-x-hidden",
            isWorkspaceRoute
              ? "overflow-y-hidden"
              : "overflow-y-auto",
            !isWorkspaceRoute &&
              "pb-[calc(4rem+env(safe-area-inset-bottom))] lg:pb-6"
          )}
        >
          <div
            className={cn(
              "container mx-auto px-4 md:px-6",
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

