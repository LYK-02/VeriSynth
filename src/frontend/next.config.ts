import type { NextConfig } from "next";

function buildCspHeader(): string {
  const configuredApiBase = process.env.NEXT_PUBLIC_API_BASE?.trim().replace(/^['"]+|['"]+$/g, "");
  let connectOrigins = "'self' http://localhost:8000 http://127.0.0.1:8000";
  if (configuredApiBase) {
    try {
      const apiOrigin = new URL(configuredApiBase).origin;
      connectOrigins = `'self' ${apiOrigin}`;
    } catch {
      connectOrigins = "'self'";
    }
  }
  const scriptSrc =
    process.env.NODE_ENV === "development"
      ? "'self' 'unsafe-inline' 'unsafe-eval'"
      : "'self' 'unsafe-inline'";

  return [
    "default-src 'self'",
    `script-src ${scriptSrc}`,
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob:",
    `connect-src ${connectOrigins}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: buildCspHeader() },
        ],
      },
    ];
  },
};

export default nextConfig;
