import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Legal AI Platform",
  description: "Country-agnostic legal research and drafting workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
