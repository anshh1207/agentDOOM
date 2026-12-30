import { useCallback, useEffect, useState } from "react";
import { MessageSquare, Send, UserCheck } from "lucide-react";
import { api } from "../api/client";
import { BadgePill } from "./BadgePill";

export function MessagingPanel({ currentUser, onUnreadCountChange }) {
  const [conversations, setConversations] = useState([]);
  const [directoryUsers, setDirectoryUsers] = useState([]);
  const [selectedPartner, setSelectedPartner] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [loadingThread, setLoadingThread] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadInbox = useCallback(async () => {
    try {
      const [convList, dir, unread] = await Promise.all([
        api.listConversations(),
        api.searchDirectory(""),
        api.getUnreadMessageCount(),
      ]);
      setConversations(convList || []);
      onUnreadCountChange?.(unread?.unread_count ?? 0);

      const candidates = [
        ...(dir?.employees || []).map((e) => ({
          user_id: e.user_id,
          name: e.name,
          role: "Employee",
          subtitle: e.headline || e.location || "Job Seeker",
        })),
        ...(dir?.companies || []).map((c) => ({
          user_id: c.user_id,
          name: c.company_name || c.name,
          role: "Administration",
          subtitle: c.industry || "Employer",
          badge_type: c.badge_type,
        })),
      ].filter((u) => u.user_id !== currentUser?.user_id);

      setDirectoryUsers(candidates);
    } catch (err) {
      setError(err.message);
    }
  }, [currentUser?.user_id, onUnreadCountChange]);

  useEffect(() => {
    loadInbox();
  }, [loadInbox]);

  const openThread = async (partner) => {
    setSelectedPartner(partner);
    setLoadingThread(true);
    setError("");
    try {
      const data = await api.openMessageThread(partner.user_id);
      setMessages(data.messages || []);
      setSelectedPartner(data.partner);
      const [convList, unread] = await Promise.all([
        api.listConversations(),
        api.getUnreadMessageCount(),
      ]);
      setConversations(convList || []);
      onUnreadCountChange?.(unread?.unread_count ?? 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingThread(false);
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!selectedPartner || !draft.trim()) return;
    setSending(true);
    setError("");
    try {
      const msg = await api.sendMessage({
        receiver_id: selectedPartner.user_id,
        content: draft.trim(),
      });
      setMessages((prev) => [...prev, msg]);
      setDraft("");
      const convList = await api.listConversations();
      setConversations(convList || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* Left Sidebar: Conversations & Quick Start */}
      <div className="space-y-4 lg:col-span-4">
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
          <h3 className="flex items-center gap-2 text-sm font-bold text-white">
            <MessageSquare className="h-4 w-4 text-pink-400" />
            Direct Conversations
          </h3>
          <div className="mt-3 divide-y divide-zinc-800">
            {conversations.length === 0 ? (
              <p className="py-4 text-xs text-zinc-400">
                No conversations yet. Pick someone below to start messaging.
              </p>
            ) : (
              conversations.map((conv) => {
                const active = selectedPartner?.user_id === conv.partner.user_id;
                return (
                  <button
                    key={conv.partner.user_id}
                    type="button"
                    onClick={() => openThread(conv.partner)}
                    className={`flex w-full items-start justify-between gap-2 rounded-lg p-2.5 text-left transition ${
                      active
                        ? "bg-pink-500/15 ring-1 ring-pink-500/40"
                        : "hover:bg-zinc-800/70"
                    }`}
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-white">
                        {conv.partner.company_name || conv.partner.name}
                      </p>
                      <p className="text-[11px] text-pink-300">{conv.partner.role}</p>
                      <p className="mt-1 truncate text-xs text-zinc-400">
                        {conv.last_message.content}
                      </p>
                    </div>
                    {conv.unread_count > 0 && (
                      <span className="shrink-0 rounded-full bg-gradient-to-r from-pink-600 to-rose-500 px-2 py-0.5 text-[10px] font-bold text-white">
                        {conv.unread_count}
                      </span>
                    )}
                  </button>
                );
              })
            )}
          </div>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
          <h4 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-zinc-400">
            <UserCheck className="h-3.5 w-3.5 text-pink-400" />
            Start New Chat
          </h4>
          <div className="mt-2 max-h-60 space-y-1.5 overflow-y-auto">
            {directoryUsers.map((person) => (
              <button
                key={person.user_id}
                type="button"
                onClick={() => openThread(person)}
                className="flex w-full items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950/60 px-3 py-2 text-left hover:border-pink-500/40"
              >
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-zinc-100">
                    {person.name}
                  </p>
                  <p className="truncate text-[11px] text-zinc-400">
                    {person.role} · {person.subtitle}
                  </p>
                </div>
                {person.badge_type && person.badge_type !== "None" && (
                  <BadgePill badgeType={person.badge_type} />
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Right Pane: Thread View */}
      <div className="flex h-[560px] flex-col rounded-xl border border-zinc-800 bg-zinc-900 shadow-sm lg:col-span-8">
        {selectedPartner ? (
          <>
            <div className="flex items-center justify-between border-b border-zinc-800 px-5 py-3.5">
              <div>
                <h3 className="text-sm font-bold text-white">
                  {selectedPartner.company_name || selectedPartner.name}
                </h3>
                <p className="text-xs text-pink-300">{selectedPartner.role}</p>
              </div>
              {selectedPartner.badge_type && selectedPartner.badge_type !== "None" && (
                <BadgePill badgeType={selectedPartner.badge_type} />
              )}
            </div>

            <div className="flex-1 space-y-3 overflow-y-auto p-5">
              {loadingThread ? (
                <p className="text-xs text-zinc-400">Loading messages...</p>
              ) : messages.length === 0 ? (
                <p className="text-center text-xs text-zinc-400">
                  Say hello to start this conversation!
                </p>
              ) : (
                messages.map((m) => {
                  const mine = m.sender_id === currentUser?.user_id;
                  return (
                    <div
                      key={m.message_id}
                      className={`flex ${mine ? "justify-end" : "justify-start"}`}
                    >
                      <div
                        className={`max-w-[75%] rounded-2xl px-4 py-2.5 text-xs leading-relaxed ${
                          mine
                            ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white"
                            : "border border-zinc-800 bg-zinc-950 text-zinc-100"
                        }`}
                      >
                        <p>{m.content}</p>
                        <p
                          className={`mt-1 text-[10px] ${
                            mine ? "text-pink-100" : "text-zinc-500"
                          }`}
                        >
                          {new Date(m.sent_at).toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                          {mine && m.is_read ? " · Read" : ""}
                        </p>
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            {error && (
              <p className="px-5 py-1 text-xs text-rose-400">{error}</p>
            )}

            <form
              onSubmit={handleSend}
              className="flex items-center gap-2 border-t border-zinc-800 p-3.5"
            >
              <input
                type="text"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="Write a direct message..."
                className="flex-1 rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sending || !draft.trim()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-4 py-2 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                Send
              </button>
            </form>
          </>
        ) : (
          <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
            <MessageSquare className="h-10 w-10 text-pink-500/50" />
            <p className="mt-2 text-sm font-semibold text-white">
              Select a conversation
            </p>
            <p className="mt-1 text-xs text-zinc-400">
              Message peers, candidates, or companies directly. Opening a thread automatically marks unread messages as read.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
