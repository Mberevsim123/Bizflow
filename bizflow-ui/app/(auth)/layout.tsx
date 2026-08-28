import type { ReactNode } from "react"

interface AuthPageLayoutProps {
  children: ReactNode
}

export default function AuthRootLayout({ children }: AuthPageLayoutProps) {
  return <div className="min-h-screen w-full bg-background">{children}</div>
}