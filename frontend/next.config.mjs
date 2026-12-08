/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "images.unsplash.com" },
    ],
  },
  experimental: {
    // Next 16.5 geliştirme sunucusunun AGENTS.md dosyası üretmesini kapatır.
    agentUpgrade: false,
  },
};

export default nextConfig;
