import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Model Router Bench",
  description: "Pick the cheapest model that is good enough.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <span className="brand">Model Router Bench</span>
          <span className="muted small">quality · latency · cost</span>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
