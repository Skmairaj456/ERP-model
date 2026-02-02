import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Production: remove X-Powered-By header
  poweredByHeader: false,
  // Security and production best practices
  reactStrictMode: true,
  // Optional: compress responses (default true in production)
  compress: true,
  // Headers for security (applied to all routes)
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-XSS-Protection", value: "1; mode=block" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
