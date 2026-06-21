"use client";

import { Paperclip, Send } from "lucide-react";
import { useState } from "react";

export function MessageComposer() {
  const [value, setValue] = useState("");

  return (
    <form
      className="mx-auto w-full max-w-3xl rounded-lg border border-slate-200 bg-white p-3 shadow-sm"
      onSubmit={(event) => event.preventDefault()}
    >
      <label className="sr-only" htmlFor="legal-query">
        Legal query
      </label>
      <textarea
        className="min-h-28 w-full resize-none rounded-md border border-transparent px-3 py-2 text-base leading-6 outline-none transition placeholder:text-slate-400 focus:border-slate-300"
        id="legal-query"
        onChange={(event) => setValue(event.target.value)}
        placeholder="Describe the legal question, matter facts, or document you want to draft..."
        value={value}
      />
      <div className="mt-3 flex items-center justify-between gap-3 border-t border-slate-100 pt-3">
        <button
          aria-label="Attach document"
          className="flex h-10 w-10 items-center justify-center rounded-md text-slate-600 transition hover:bg-slate-100 hover:text-slate-950"
          title="Attach document"
          type="button"
        >
          <Paperclip className="h-5 w-5" aria-hidden="true" />
        </button>
        <button
          aria-label="Send query"
          className="flex h-10 w-10 items-center justify-center rounded-md bg-slate-950 text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
          disabled={!value.trim()}
          title="Send query"
          type="submit"
        >
          <Send className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </form>
  );
}

