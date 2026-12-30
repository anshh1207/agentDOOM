import { useState } from "react";
import {
  Bell,
  Briefcase,
  Flame,
  LogOut,
  MessageSquare,
} from "lucide-react";
import { BadgePill } from "./BadgePill";
import { NotificationsDrawer } from "./NotificationsDrawer";

export function Navbar({
  user,
  employeeProfile,
  companyProfile,
  tabs,
  activeTab,
  onSelectTab,
  unreadMessages = 0,
  unreadNotifications = 0,
  notifications = [],
  onMarkNotificationRead,
  onMarkAllNotificationsRead,
  onSignOut,
}) {
  const [notifOpen, setNotifOpen] = useState(false);

  const completionScore = employeeProfile?.profile_completion_score ?? 0;

  return (
    <header className="sticky top-0 z-40 border-b border-zinc-800 bg-black/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-pink-600 to-rose-500 text-white shadow-sm shadow-pink-950/60">
            <Briefcase className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="bg-gradient-to-r from-white via-pink-200 to-pink-400 bg-clip-text text-base font-bold tracking-tight text-transparent">
                agentDOOM
              </span>
              <span className="rounded-md bg-pink-500/15 px-2 py-0.5 text-[11px] font-semibold text-pink-300 ring-1 ring-inset ring-pink-500/30">
                {user?.role === "Administration" ? "Company Portal" : "Talent Portal"}
              </span>
            </div>
            <p className="text-xs text-zinc-400">
              {user?.role === "Administration"
                ? companyProfile?.company_name || user?.name
                : user?.name}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Activity Streak Flame */}
          <div
            className="inline-flex items-center gap-1.5 rounded-full bg-pink-500/15 px-3 py-1 text-xs font-semibold text-pink-300 ring-1 ring-pink-500/30"
            title="Daily Activity Streak"
          >
            <Flame className="h-4 w-4 text-pink-400" />
            <span>{user?.activity_streak ?? 0}d streak</span>
          </div>

          {/* Employee Profile Completion Progress Bar OR Company Verification Badge */}
          {user?.role === "Employee" && employeeProfile && (
            <button
              type="button"
              onClick={() => onSelectTab("profile")}
              className="hidden sm:flex items-center gap-2.5 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-1.5 hover:border-pink-500/40"
              title="Click to complete your profile"
            >
              <div className="text-left">
                <p className="text-[11px] font-medium text-zinc-400">
                  Profile Score
                </p>
                <div className="mt-0.5 flex items-center gap-2">
                  <div className="h-1.5 w-20 overflow-hidden rounded-full bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-pink-500 to-rose-400 transition-all"
                      style={{ width: `${completionScore}%` }}
                    />
                  </div>
                  <span className="text-xs font-bold text-white">
                    {completionScore}%
                  </span>
                </div>
              </div>
            </button>
          )}

          {user?.role === "Administration" && companyProfile && (
            <BadgePill
              badgeType={companyProfile.badge_type}
              verificationStatus={companyProfile.verification_status}
            />
          )}

          {/* Unread Direct Messages Badge */}
          <button
            type="button"
            onClick={() => onSelectTab("messages")}
            className="relative rounded-lg border border-zinc-800 bg-zinc-900 p-2 text-zinc-300 hover:border-pink-500/40 hover:text-pink-300"
            title="Direct Inbox"
          >
            <MessageSquare className="h-4 w-4" />
            {unreadMessages > 0 && (
              <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-gradient-to-r from-pink-600 to-rose-500 px-1 text-[10px] font-bold text-white">
                {unreadMessages}
              </span>
            )}
          </button>

          {/* Notifications Bell */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setNotifOpen((prev) => !prev)}
              className="relative rounded-lg border border-zinc-800 bg-zinc-900 p-2 text-zinc-300 hover:border-pink-500/40 hover:text-pink-300"
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadNotifications > 0 && (
                <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-pink-600 px-1 text-[10px] font-bold text-white">
                  {unreadNotifications}
                </span>
              )}
            </button>
            <NotificationsDrawer
              open={notifOpen}
              notifications={notifications}
              unreadCount={unreadNotifications}
              onClose={() => setNotifOpen(false)}
              onMarkRead={onMarkNotificationRead}
              onMarkAllRead={onMarkAllNotificationsRead}
            />
          </div>

          <button
            type="button"
            onClick={onSignOut}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-1.5 text-xs font-semibold text-zinc-200 hover:border-pink-500/40 hover:text-pink-300"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 pb-2 sm:px-6">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTab(tab.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                active
                  ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white shadow-sm"
                  : "text-zinc-400 hover:bg-zinc-900 hover:text-pink-300"
              }`}
            >
              {Icon && <Icon className="h-3.5 w-3.5" />}
              {tab.label}
              {tab.badge > 0 && (
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[10px] ${
                    active ? "bg-white/20 text-white" : "bg-pink-500/20 text-pink-300"
                  }`}
                >
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>
    </header>
  );
}
