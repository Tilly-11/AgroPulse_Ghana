import "./globals.css";
import Shell from "@/components/ui/Shell";
export const metadata = { title: "AgroPulse Ghana", manifest: "/manifest.json" };
export const viewport = { themeColor: "#14532D" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body className="bg-slate-50 text-base text-slate-900"><Shell>{children}</Shell></body></html>;
}
