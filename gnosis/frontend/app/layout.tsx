import type { Metadata } from "next";
import { Fraunces, IBM_Plex_Sans, IBM_Plex_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-fraunces",
  weight: ["400", "500", "600"],
  style: ["normal", "italic"],
});

const plexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  variable: "--font-plex-sans",
  weight: ["400", "500", "600"],
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  variable: "--font-plex-mono",
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Gnosis",
  description: "An interdisciplinary adaptive learning system",
};

const navItems = [
  { href: "/", label: "Subjects" },
  { href: "/upload", label: "Upload syllabus" },
  { href: "/plan", label: "Study plan" },
  { href: "/analytics", label: "Progress" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${fraunces.variable} ${plexSans.variable} ${plexMono.variable}`}>
      <body className="font-body bg-paper min-h-screen">
        <header className="border-b border-ink/20 bg-paper/95 sticky top-0 z-10 backdrop-blur-sm">
          <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
            <Link href="/" className="font-display italic text-2xl tracking-tight">
              Gnosis
            </Link>
            <nav className="flex gap-6 text-sm">
              {navItems.map((item) => (
                <Link key={item.href} href={item.href} className="hover:text-brick transition-colors">
                  {item.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <main className="max-w-5xl mx-auto px-6 py-10">{children}</main>
      </body>
    </html>
  );
}
