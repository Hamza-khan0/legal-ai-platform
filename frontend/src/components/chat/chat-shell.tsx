import { MessageComposer } from "@/components/chat/message-composer";
import { MessageList } from "@/components/chat/message-list";

export function ChatShell() {
  return (
    <main className="flex flex-1 flex-col">
      <section className="mx-auto flex w-full max-w-4xl flex-1 flex-col px-4 py-8 md:px-6">
        <MessageList />
        <MessageComposer />
        <p className="mx-auto mt-4 max-w-3xl text-center text-xs leading-5 text-slate-500">
          This platform assists legal professionals with research and drafting. It does not
          independently replace professional judgment, jurisdiction-specific review, or lawyer
          responsibility for final work product.
        </p>
      </section>
    </main>
  );
}

