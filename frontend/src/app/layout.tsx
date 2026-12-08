import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, Manrope } from "next/font/google";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import BottomNav from "@/components/BottomNav";
import NavBar from "@/components/NavBar";
import { ConfirmProvider } from "@/components/ui/ConfirmDialog";
import { ToastProvider } from "@/components/ui/Toast";
import { AuthProvider } from "@/contexts/AuthContext";

const manrope = Manrope({ subsets: ["latin", "latin-ext"], variable: "--font-sans" });
const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
});

const SITE_URL = "https://fish-cast.vercel.app";
const DESCRIPTION =
  "İstanbul Boğazı kıyı balıkçıları için veri temelli av kararı: bugün nereye, hangi türe, hangi teknikle, saat kaçta?";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "FishCast — İstanbul Kıyı Balıkçılığı", template: "%s — FishCast" },
  description: DESCRIPTION,
  applicationName: "FishCast",
  keywords: ["balık", "İstanbul", "Boğaz", "kıyı balıkçılığı", "lüfer", "çinekop", "istavrit", "mera", "FastAPI"],
  openGraph: {
    type: "website",
    locale: "tr_TR",
    url: SITE_URL,
    siteName: "FishCast",
    title: "FishCast — İstanbul Kıyı Balıkçılığı",
    description: DESCRIPTION,
  },
  twitter: { card: "summary_large_image", title: "FishCast", description: DESCRIPTION },
  appleWebApp: { capable: true, title: "FishCast", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  themeColor: "#04070f",
  colorScheme: "dark",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="tr">
      <body className={`${manrope.variable} ${plexMono.variable} antialiased`}>
        <a href="#icerik" className="skip-link">
          İçeriğe atla
        </a>
        <AuthProvider>
          <ToastProvider>
            <ConfirmProvider>
              <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
                <div className="absolute inset-0 bg-[radial-gradient(circle_at_10%_0%,rgba(104,184,176,0.18),transparent_28%),radial-gradient(circle_at_88%_14%,rgba(210,176,122,0.12),transparent_22%),linear-gradient(180deg,rgba(6,16,25,0.22),rgba(6,16,25,0.85))]" />
                <div className="absolute inset-0 opacity-[0.18] [background-image:linear-gradient(rgba(255,255,255,0.025)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.018)_1px,transparent_1px)] [background-size:72px_72px]" />
                <div className="absolute left-[-10%] top-[-8rem] h-[22rem] w-[22rem] rounded-full bg-[rgba(104,184,176,0.12)] blur-[110px]" />
                <div className="absolute right-[-8%] top-[6rem] h-[18rem] w-[18rem] rounded-full bg-[rgba(210,176,122,0.12)] blur-[96px]" />
              </div>

              <div className="relative z-10 min-h-screen">
                <NavBar />
                <main id="icerik" tabIndex={-1} className="mx-auto w-full max-w-[1440px] px-4 pb-28 pt-6 outline-none sm:px-6 lg:px-8 lg:pb-16">
                  {children}
                </main>
                <BottomNav />
              </div>
            </ConfirmProvider>
          </ToastProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
