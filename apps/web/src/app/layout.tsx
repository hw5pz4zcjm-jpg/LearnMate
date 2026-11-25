import type { Metadata } from "next";
import { getLocale } from "@/lib/i18n";
import "./globals.css";
import "./guided-study.css";

export const metadata: Metadata = { title: "LearnMate" };

export default async function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang={await getLocale()}><body>{children}</body></html>;
}
