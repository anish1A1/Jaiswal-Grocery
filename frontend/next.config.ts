import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */

  // Updated frontend/next.config.ts so Next.js <Image /> allows product and category photos served from our Django backend:
  images: {
    remotePatterns: [
      {
        protocol: "http",
        hostname: "127.0.0.1",
        port: "8000",
        pathname: "/media/**",
      }, {
        protocol: "https",
        hostname: "localhost",
        port: "8000",
        pathname: "/media/**",
      }
    ]
  },
  experimental: {
    agentFeedback: true,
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
