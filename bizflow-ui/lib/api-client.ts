import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { useOrganizationStore } from "@/stores";
import { generateUUID } from "@/lib/utils";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface ExtendedAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
  skipToast?: boolean;
}

interface ErrorResponse {
  detail?: string | Record<string, unknown>;
  message?: string | Record<string, unknown>;
  error?: string | Record<string, unknown>;
  errors?: Record<string, string[]>;
  status?: number;
}

interface ParsedAPIError {
  message: string;
  errors: Record<string, string[]>;
  status: number;
}

interface BizFlowAxiosError extends AxiosError {
  parsedError?: ParsedAPIError;
}

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    Accept: "application/json",
  },
  timeout: 30000,
  withCredentials: true,
});

function getCookieValue(key: string): string | null {
  if (typeof document === "undefined") return null;

  const match = document.cookie.match(
    new RegExp(`(?:^|; )${key}=([^;]*)`)
  );

  return match ? decodeURIComponent(match[1]) : null;
}

function getOrganizationId(): string | null {
  return useOrganizationStore.getState().currentOrganization?.id || null;
}

function isAuthEndpoint(url?: string): boolean {
  if (!url) return false;
  return /\/auth\/(login|register|refresh|password-reset|verify\/phone|verify\/email)/.test(url);
}

function extractErrorMessage(data: unknown, fallback: string): string {
  if (!data) return fallback;
  if (typeof data === "string") return data;

  if (typeof data === "object") {
    const error = data as Record<string, unknown>;

    if (typeof error.message === "string") return error.message;
    if (typeof error.detail === "string") return error.detail;
    if (typeof error.error === "string") return error.error;

    if (typeof error.message === "object") {
      return extractErrorMessage(error.message, fallback);
    }

    if (typeof error.detail === "object") {
      return extractErrorMessage(error.detail, fallback);
    }

    if (typeof error.error === "object") {
      return extractErrorMessage(error.error, fallback);
    }
  }

  return fallback;
}

apiClient.interceptors.request.use(
  (config: ExtendedAxiosRequestConfig) => {
    const token = getCookieValue("bizflow_token");
    const organizationId = getOrganizationId();

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    if (organizationId) {
      config.headers["X-Organization-ID"] = organizationId;
    }

    config.headers["X-Request-ID"] = generateUUID();

    // Let Axios/browser generate the multipart boundary for FormData.
    if (
      typeof FormData !== "undefined" &&
      config.data instanceof FormData
    ) {
      config.headers.delete("Content-Type");
    }

    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest =
      error.config as ExtendedAxiosRequestConfig | undefined;

    if (!originalRequest) {
      return Promise.reject(error);
    }

    if (
      error.response?.status === 401 &&
      !originalRequest._retry &&
      !isAuthEndpoint(originalRequest.url)
    ) {
      originalRequest._retry = true;

      try {
        const refreshToken = getCookieValue("bizflow_refresh_token");

        if (refreshToken) {
          const response = await axios.post(`${API_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          });

          const data = response.data.data || response.data;
          const accessToken = data.access_token;

          if (accessToken) {
            setAuthToken(accessToken);
            originalRequest.headers.Authorization = `Bearer ${accessToken}`;

            const organizationId = getOrganizationId();

            if (organizationId) {
              originalRequest.headers["X-Organization-ID"] =
                organizationId;
            }

            return apiClient(originalRequest);
          }
        }

        clearAuth();
        notifyAuthExpired();
        redirectToLogin();
      } catch {
        clearAuth();
        notifyAuthExpired();
        redirectToLogin();
      }
    }

    if (error.response?.data) {
      const errorData = error.response.data as ErrorResponse;

      (error as BizFlowAxiosError).parsedError = {
        message: extractErrorMessage(
          errorData,
          "An unexpected error occurred"
        ),
        errors: errorData.errors || {},
        status: error.response.status,
      };
    }

    if (error.response?.status === 403) {
      const errorMessage = extractErrorMessage(
        error.response.data,
        "You don't have permission to perform this action."
      );

      const isGetRequest =
        originalRequest.method?.toLowerCase() === "get";

      if (
        typeof window !== "undefined" &&
        !isGetRequest &&
        !originalRequest.skipToast
      ) {
        import("sonner").then(({ toast }) => {
          toast.error("Permission Denied", {
            description: errorMessage,
            duration: 5000,
          });
        });
      }
    }

    return Promise.reject(error);
  }
);

export function setAuthToken(token: string): void {
  if (typeof document === "undefined") return;

  const isProd = process.env.NODE_ENV === "production";

  document.cookie =
    `bizflow_token=${encodeURIComponent(token)}; ` +
    `path=/; max-age=3600; SameSite=Lax${isProd ? "; Secure" : ""}`;

  apiClient.defaults.headers.common.Authorization = `Bearer ${token}`;
}

export function setRefreshToken(token: string): void {
  if (typeof document === "undefined") return;

  const isProd = process.env.NODE_ENV === "production";

  document.cookie =
    `bizflow_refresh_token=${encodeURIComponent(token)}; ` +
    `path=/; max-age=604800; SameSite=Lax${isProd ? "; Secure" : ""}`;
}

export function clearAuth(): void {
  if (typeof document === "undefined") return;

  document.cookie =
    "bizflow_token=; path=/; max-age=0; SameSite=Lax";

  document.cookie =
    "bizflow_refresh_token=; path=/; max-age=0; SameSite=Lax";

  delete apiClient.defaults.headers.common.Authorization;
  delete apiClient.defaults.headers.common["X-Organization-ID"];
}

export function getAuthToken(): string | null {
  return getCookieValue("bizflow_token");
}

function redirectToLogin(): void {
  if (
    typeof window !== "undefined" &&
    !window.location.pathname.startsWith("/login")
  ) {
    const currentPath = encodeURIComponent(
      window.location.pathname + window.location.search
    );

    window.location.replace(`/login?redirect=${currentPath}`);
  }
}

function notifyAuthExpired(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event("bizflow:auth-expired"));
}

export function updateOrganizationContext(
  organizationId: string | null
): void {
  if (organizationId) {
    apiClient.defaults.headers.common["X-Organization-ID"] =
      organizationId;
  } else {
    delete apiClient.defaults.headers.common["X-Organization-ID"];
  }
}
