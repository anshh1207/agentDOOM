import { Bell, Check, CheckCheck } from "lucide-react";

export function NotificationsDrawer({
  open,
  notifications,
  unreadCount,
  onClose,
  onMarkRead,
  onMarkAllRead,
}) {
  if (!open) return null;

  return (
    <div className="absolute right-0 top-12 z-50 w-80 sm:w-96 rounded-xl border border-zinc-800 bg-zinc-900 shadow-2xl shadow-black/80">
      <div className="flex items-center justify-between border-b border-zinc-800 px-4 py-3">
        <div className="flex items-center gap-2">
          <Bell className="h-4 w-4 text-pink-400" />
          <span className="text-sm font-semibold text-white">
            Notifications
          </span>
          {unreadCount > 0 && (
            <span className="rounded-full bg-pink-500/20 px-2 py-0.5 text-xs font-semibold text-pink-300">
              {unreadCount} new
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {unreadCount > 0 && (
            <button
              type="button"
              onClick={onMarkAllRead}
              className="inline-flex items-center gap-1 text-xs font-medium text-pink-400 hover:text-pink-300"
            >
              <CheckCheck className="h-3.5 w-3.5" />
              Mark all read
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            className="text-xs text-zinc-400 hover:text-zinc-200"
          >
            Close
          </button>
        </div>
      </div>

      <div className="max-h-80 overflow-y-auto divide-y divide-zinc-800">
        {notifications.length === 0 ? (
          <p className="px-4 py-8 text-center text-xs text-zinc-400">
            No notifications yet.
          </p>
        ) : (
          notifications.map((n) => (
            <div
              key={n.notification_id}
              className={`flex items-start justify-between gap-3 px-4 py-3 text-xs ${
                n.is_read ? "bg-zinc-900 text-zinc-400" : "bg-pink-950/30 text-zinc-100"
              }`}
            >
              <div className="space-y-0.5">
                <span className="inline-block rounded bg-zinc-800 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-pink-300">
                  {n.notification_type}
                </span>
                <p className="leading-relaxed">{n.message}</p>
                <p className="text-[11px] text-zinc-500">
                  {new Date(n.created_at).toLocaleString()}
                </p>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  onClick={() => onMarkRead(n.notification_id)}
                  title="Mark as read"
                  className="shrink-0 rounded-md p-1 text-pink-400 hover:bg-pink-500/20"
                >
                  <Check className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
