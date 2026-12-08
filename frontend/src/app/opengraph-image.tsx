import { ImageResponse } from "next/og";

export const alt = "FishCast — İstanbul kıyı balıkçılığı için veri temelli av kararı";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/** Sosyal medya paylaşım görseli (Open Graph / Twitter). */
export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: 72,
          background: "linear-gradient(135deg, #04070f 0%, #0b1a24 55%, #0e3a4a 100%)",
          color: "#f4f7fb",
        }}
      >
        <div style={{ fontSize: 28, letterSpacing: 8, color: "#22d3ee" }}>İSTANBUL KIYI KARAR HATTI</div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 132, fontWeight: 800, letterSpacing: -5 }}>FishCast</div>
          <div style={{ fontSize: 40, color: "#b8c4d2", marginTop: 12 }}>
            Bugün nereye, hangi türe, hangi teknikle, saat kaçta?
          </div>
        </div>
        <div style={{ display: "flex", gap: 20, fontSize: 26, color: "#7d8ea2" }}>
          <span>16 mera</span>
          <span>·</span>
          <span>canlı hava ve deniz verisi</span>
          <span>·</span>
          <span>31 kural</span>
        </div>
      </div>
    ),
    size,
  );
}
