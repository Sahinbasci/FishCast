/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "images.unsplash.com" },
    ],
  },
  // Next 16.5 geliştirme sunucusu depoya AGENTS.md yazmasın: iki ayrı üretici var,
  // ikisi de kapatılır (kurallar dosyası + sürüm yükseltme talimatları).
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
};

export default nextConfig;
