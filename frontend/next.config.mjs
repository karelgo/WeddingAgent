/** @type {import('next').NextConfig} */

// /api/* is proxied to the backend at RUNTIME by app/api/[...path]/route.ts
// (reads BACKEND_INTERNAL_URL per request), so the browser/phone only ever talk
// to the frontend origin. We avoid next.config rewrites because their
// destination is baked at build time and would ignore the runtime env.
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
};

export default nextConfig;
