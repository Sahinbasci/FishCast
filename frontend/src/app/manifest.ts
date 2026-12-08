import type { MetadataRoute } from "next";

/** PWA bildirimi: ana ekrana eklenebilir, koyu temalı. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "FishCast — İstanbul Kıyı Balıkçılığı",
    short_name: "FishCast",
    description: "İstanbul Boğazı için veri temelli av kararı.",
    start_url: "/",
    display: "standalone",
    background_color: "#04070f",
    theme_color: "#04070f",
    lang: "tr",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
  };
}
