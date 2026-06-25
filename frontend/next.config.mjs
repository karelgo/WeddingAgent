/** @type {import('next').NextConfig} */

// The Next server proxies /api/* to the backend (server-side). The browser — and
// your phone — only ever talk to the frontend origin, so there's a single thing
// to expose through a tunnel, and no CORS. Set BACKEND_INTERNAL_URL to the
// backend reachable from the Next server (inside Docker: http://backend:8000).
const backend = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";

const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

export default nextConfig;
