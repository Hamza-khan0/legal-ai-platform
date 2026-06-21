import { ChatShell } from "@/components/chat/chat-shell";
import { AppShell } from "@/components/layout/app-shell";

export default function Home() {
  return (
    <AppShell>
      <ChatShell />
    </AppShell>
  );
}
