import type { NextConfig } from "next";
const config: NextConfig = {
  output: "export",
  poweredByHeader: false,
  devIndicators: false,
  reactStrictMode: true,
  agentRules: false,
  experimental: { agentUpgrade: false },
  images: { unoptimized: true },
};
export default config;
