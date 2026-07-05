import type { Metadata } from "next";
import { IBM_Plex_Mono, Manrope } from "next/font/google";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import { AuthProvider } from "@/contexts/AuthContext";
import NavBar from "@/components/NavBar";

const manrope = Manrope({ subsets: ["latin", "latin-ext"], variable: "--font-sans" });
const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "FishCast — İstanbul Kıyı Balıkçılığı",
  description: "İstanbul Boğazı kıyı balıkçıları için veri temelli av karar destek sistemi",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="tr">
      <body className={`${manrope.variable} ${plexMono.variable} antialiased`}>
        <AuthProvider>
          <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_10%_0%,rgba(104,184,176,0.18),transparent_28%),radial-gradient(circle_at_88%_14%,rgba(210,176,122,0.12),transparent_22%),linear-gradient(180deg,rgba(6,16,25,0.22),rgba(6,16,25,0.85))]" />
            <div className="absolute inset-0 opacity-[0.18] [background-image:linear-gradient(rgba(255,255,255,0.025)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.018)_1px,transparent_1px)] [background-size:72px_72px]" />
            <div className="absolute left-[-10%] top-[-8rem] h-[22rem] w-[22rem] rounded-full bg-[rgba(104,184,176,0.12)] blur-[110px]" />
            <div className="absolute right-[-8%] top-[6rem] h-[18rem] w-[18rem] rounded-full bg-[rgba(210,176,122,0.12)] blur-[96px]" />
          </div>

          <div className="relative z-10 min-h-screen">
            <NavBar />
            <main className="mx-auto w-full max-w-[1440px] px-4 pb-16 pt-6 sm:px-6 lg:px-8">
              {children}
            </main>
          </div>
        </AuthProvider>
      </body>
    </html>
  );
}
