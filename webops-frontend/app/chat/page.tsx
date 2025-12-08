"use client";

import { useState, useRef } from "react";
import { useSession, signOut } from "next-auth/react";
import { Plus, Send, MessageCircle } from "lucide-react";

type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
};

type Conversation = {
  id: string;
  title: string;
  messages: Message[];
};

export default function ChatPage() {
  const { data: session } = useSession();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const activeConversation =
    conversations.find((c) => c.id === activeId) ?? null;

  const startNewChat = () => {
    const id = crypto.randomUUID();
    const conv: Conversation = {
      id,
      title: "New Chat",
      messages: [],
    };
    setConversations((prev) => [conv, ...prev]);
    setActiveId(id);
    setInput("");
    if (textareaRef.current) textareaRef.current.style.height = "60px";
  };

  const adjustTextareaHeight = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "60px";
    const maxHeight = 300;
    el.style.height = Math.min(el.scrollHeight, maxHeight) + "px";
  };

  const handleSend = async () => {
    if (!input.trim() || !activeConversation) return;

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: input.trim(),
    };

    setSending(true);
    setInput("");

    if (textareaRef.current) textareaRef.current.style.height = "60px";

    setConversations((prev) =>
      prev.map((c) =>
        c.id === activeConversation.id
          ? { ...c, messages: [...c.messages, userMessage] }
          : c
      )
    );

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversationId: activeConversation.id,
          message: userMessage.content,
        }),
      });

      const data = await res.json();

      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.reply ?? "No response.",
      };

      setConversations((prev) =>
        prev.map((c) =>
          c.id === activeConversation.id
            ? {
                ...c,
                title:
                  c.messages.length === 0
                    ? userMessage.content.slice(0, 70)
                    : c.title,
                messages: [...c.messages, assistantMessage],
              }
            : c
        )
      );
    } catch (err) {
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "Backend connection error.",
      };

      setConversations((prev) =>
        prev.map((c) =>
          c.id === activeConversation.id
            ? { ...c, messages: [...c.messages, errorMessage] }
            : c
        )
      );
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <main className="flex h-screen bg-neutral-900 text-neutral-100 text-lg">

      {/* Sidebar — much larger */}
      <aside className="flex w-[320px] flex-col border-r border-neutral-800 bg-neutral-950/90">
        <div className="flex items-center justify-between px-5 py-5 border-b border-neutral-800">
          <button
            onClick={startNewChat}
            className="flex items-center gap-3 rounded-xl bg-neutral-800 px-4 py-3 text-base font-medium hover:bg-neutral-700"
          >
            <Plus className="h-5 w-5" />
            New Chat
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-2">
          {conversations.length === 0 && (
            <div className="text-[14px] text-neutral-500">
              No conversations yet. Start one!
            </div>
          )}

          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => setActiveId(conv.id)}
              className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-base hover:bg-neutral-800 ${
                conv.id === activeId ? "bg-neutral-800" : ""
              }`}
            >
              <MessageCircle className="h-5 w-5 text-neutral-400" />
              <span className="truncate text-neutral-200">{conv.title}</span>
            </button>
          ))}
        </div>

        <div className="border-t border-neutral-800 px-5 py-5 text-[14px] text-neutral-400 flex items-center justify-between">
          <span className="truncate max-w-[60%]">{session?.user?.email}</span>
          <button
            onClick={() => signOut({ callbackUrl: "/" })}
            className="hover:text-neutral-200"
          >
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Chat Area */}
      <section className="flex flex-1 flex-col items-center">

        <header className="flex w-full max-w-[1050px] items-center justify-between border-b border-neutral-800 px-10 py-6">
          <div>
            <h1 className="text-2xl font-semibold">Agentic WebOps Chat Console</h1>
            <p className="text-sm text-neutral-400">
              Ask your agent to build, deploy & operate your apps.
            </p>
          </div>
        </header>

        <div className="flex-1 w-full max-w-[1050px] overflow-y-auto px-10 py-8">
          {!activeConversation || activeConversation.messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center text-xl text-neutral-400">
              <p className="mb-2 text-neutral-200">Start a new conversation.</p>
              <p className="text-lg text-neutral-500">
                Describe your service, deployment, CI/CD, issues…
              </p>
            </div>
          ) : (
            <div className="flex flex-col gap-6">
              {activeConversation.messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex ${
                    m.role === "user" ? "justify-end" : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[75%] rounded-3xl px-6 py-4 text-lg leading-relaxed ${
                      m.role === "user"
                        ? "bg-emerald-600 text-white rounded-br-xl"
                        : "bg-neutral-800 text-neutral-100 rounded-bl-xl"
                    }`}
                  >
                    {m.content}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Input */}
        <div className="w-full max-w-[1050px] border-t border-neutral-800 px-10 py-6">
          <div className="flex flex-col gap-3">
            <div className="flex items-end gap-4">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => {
                  setInput(e.target.value);
                  adjustTextareaHeight();
                }}
                onKeyDown={handleKeyDown}
                placeholder="Describe what you want the WebOps agent to do..."
                className="min-h-[60px] max-h-[300px] flex-1 resize-none rounded-2xl border border-neutral-700 bg-neutral-900 px-5 py-4 text-lg placeholder:text-neutral-500 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || !activeConversation || sending}
                className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-600 text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                <Send className="h-6 w-6" />
              </button>
            </div>

            <p className="text-[13px] text-neutral-500">
              Press <kbd>Enter</kbd> to send · <kbd>Shift + Enter</kbd> for a new line
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
