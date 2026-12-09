import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, Manrope } from "next/font/google";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import BottomNav from "@/components/BottomNav";
import NavBar from "@/components/NavBar";
import { ConfirmProvider } from "@/components/ui/ConfirmDialog";
import { ToastProvider } from "@/components/ui/Toast";
import { AuthProvider } from "@/contexts/AuthContext";
import { THEME_COLORS, THEME_INIT_SCRIPT } from "@/lib/theme";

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
  themeColor: THEME_COLORS.dark,
  colorScheme: "dark light",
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
    // data-theme ilk boyamadan önce THEME_INIT_SCRIPT tarafından kesinleştirilir;
    // sunucu çıktısıyla farkı beklenen bir durum olduğundan hidrasyon uyarısı bastırılır.
    <html lang="tr" data-theme="dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className={`${manrope.variable} ${plexMono.variable} antialiased`}>
        <a href="#icerik" className="skip-link">
          İçeriğe atla
        </a>
        <AuthProvider>
          <ToastProvider>
            <ConfirmProvider>
              <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
                <div className="app-backdrop-glow absolute inset-0" />
                <div className="app-backdrop-grid absolute inset-0" />
                <div className="app-backdrop-blob absolute left-[-10%] top-[-8rem] h-[22rem] w-[22rem] rounded-full bg-[rgba(104,184,176,0.12)] blur-[110px]" />
                <div className="app-backdrop-blob absolute right-[-8%] top-[6rem] h-[18rem] w-[18rem] rounded-full bg-[rgba(210,176,122,0.12)] blur-[96px]" />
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
