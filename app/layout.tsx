import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Worship Night — Presentation Control",
  description: "Hệ thống điều khiển lời bài hát đồng bộ cho màn hình IT và màn hình khán giả.",
  openGraph: {
    title: "Worship Night — Presentation Control",
    description: "Điều khiển 5 bài hát theo flow, đồng bộ trực tiếp với màn hình khán giả.",
    images: ["/og.png"],
  },
  twitter: {
    card: "summary_large_image",
    title: "Worship Night — Presentation Control",
    description: "Điều khiển 5 bài hát theo flow, đồng bộ trực tiếp với màn hình khán giả.",
    images: ["/og.png"],
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
