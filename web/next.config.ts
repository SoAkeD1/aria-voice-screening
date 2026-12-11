import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Public mode (scripts/start_public.cmd): the browser calls /api on this same address and Next
  // forwards it to the API, so one tunnel address serves both and the HR cookie stays first-party.
  async rewrites() {
    const target = process.env.API_PROXY_TARGET;
    return target ? [{ source: "/api/:path*", destination: `${target}/:path*` }] : [];
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
