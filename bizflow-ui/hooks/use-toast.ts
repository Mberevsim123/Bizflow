"use client"

import { toast as sonnerToast } from "sonner"

type ToastOptions = {
  description?: string
}

function getErrorMessage(error: unknown): string {
  if (!error) return "An unexpected error occurred"
  if (typeof error === "string") return error
  if (typeof error === "object" && error !== null) {
    if ("message" in error && typeof error.message === "string") {
      return error.message
    }
    if ("detail" in error && typeof error.detail === "string") {
      return error.detail
    }
  }
  return "An unexpected error occurred"
}

const toast = {
  success: (message: string, description?: string) => {
    return sonnerToast.success(message, {
      description: description ? String(description) : undefined,
    })
  },

  error: (message: string, description?: string | unknown) => {
    const safeDescription = description ? getErrorMessage(description) : undefined
    return sonnerToast.error(message, {
      description: safeDescription,
    })
  },

  warning: (message: string, description?: string) => {
    return sonnerToast.warning(message, {
      description: description ? String(description) : undefined,
    })
  },

  info: (message: string, description?: string) => {
    return sonnerToast.info(message, {
      description: description ? String(description) : undefined,
    })
  },

  loading: (message: string, description?: string) => {
    return sonnerToast.loading(message, {
      description: description ? String(description) : undefined,
    })
  },

  dismiss: (id?: string | number) => {
    return sonnerToast.dismiss(id)
  },

  promise: sonnerToast.promise,
  custom: sonnerToast.custom,
  message: (message: string, options?: ToastOptions) => {
    return sonnerToast(message, options)
  },
}

export function useToast() {
  return {
    toast,
    success: toast.success,
    error: toast.error,
    warning: toast.warning,
    info: toast.info,
    loading: toast.loading,
    dismiss: toast.dismiss,
    promise: toast.promise,
    custom: toast.custom,
    message: toast.message,
  }
}

export { toast }