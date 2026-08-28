import type { Metadata, Viewport } from "next"
import { Inter, JetBrains_Mono } from "next/font/google"
import { Providers } from "./providers"
import "./globals.css"

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
  weight: ["400", "500", "600", "700"], // Ensure all weights are loaded
})

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
  weight: ["400", "500", "600", "700"],
})

export const metadata: Metadata = {
  title: {
    default: "BizFlow - Business Management Platform",
    template: "%s | BizFlow",
  },
  description: "Production-grade multi-tenant business management SaaS platform",
  keywords: ["business management", "SaaS", "multi-tenant", "ERP", "CRM", "inventory", "sales", "finance"],
  authors: [{ name: "BizFlow", url: "https://bizflow.dev" }],
  robots: {
    index: true,
    follow: true,
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "https://bizflow.dev",
    title: "BizFlow - Business Management Platform",
    description: "Production-grade multi-tenant business management SaaS platform",
    siteName: "BizFlow",
  },
  twitter: {
    card: "summary_large_image",
    title: "BizFlow - Business Management Platform",
    description: "Production-grade multi-tenant business management SaaS platform",
  },
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#2563EB",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" data-scroll-behavior="smooth" suppressHydrationWarning>
      <body className={`${inter.variable} ${jetbrainsMono.variable} font-sans antialiased`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  )
}