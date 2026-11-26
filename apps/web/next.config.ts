import { loadEnvConfig } from "@next/env";
import type { NextConfig } from "next";
import { resolve } from "node:path";

loadEnvConfig(resolve(process.cwd(), "../.."));
const apiOrigin = process.env.LEARNMATE_API_ORIGIN ?? "http://127.0.0.1:8000";

export default {
  ...(process.env.LEARNMATE_STANDALONE === "1" ? { output: "standalone" as const } : {}),
  agentRules: false,
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: apiOrigin + "/api/:path*" }];
  },
} satisfies NextConfig;
