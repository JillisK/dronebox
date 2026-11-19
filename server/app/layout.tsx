import type { Metadata } from "next";
import { Atkinson_Hyperlegible, B612 } from "next/font/google";
import "./globals.css";

// Text: Atkinson Hyperlegible, made for readability.
// Data: B612, made by Airbus for cockpit displays.
const textFont = Atkinson_Hyperlegible({
  variable: "--font-text",
  subsets: ["latin"],
  weight: ["400", "700"],
});

const dataFont = B612({
  variable: "--font-data",
  subsets: ["latin"],
  weight: ["400", "700"],
});

export const metadata: Metadata = {
  title: "Drone sample box",
  description: "Live position and message log of the medical sample box.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${textFont.variable} ${dataFont.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
