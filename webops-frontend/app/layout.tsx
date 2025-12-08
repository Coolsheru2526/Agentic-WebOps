import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "WebOps Agentic Chat",
  description: "Agentic AI WebOps console with chat-style interface",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className="h-full bg-neutral-900 text-neutral-100">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
