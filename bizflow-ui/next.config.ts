import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  typedRoutes: true,
  allowedDevOrigins: [
    "192.168.1.222",
    "192.168.1.222:3000",
    "10.60.250.75",
    "10.60.250.75:3000",
    "localhost:3000",
  ],
};

export default nextConfig;
