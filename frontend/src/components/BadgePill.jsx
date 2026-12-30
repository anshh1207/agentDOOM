import { BadgeCheck, Clock, ShieldAlert } from "lucide-react";

export function BadgePill({ badgeType, verificationStatus }) {
  if (badgeType === "Blue_Tick") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 px-2.5 py-0.5 text-xs font-semibold text-sky-300 ring-1 ring-inset ring-sky-500/30">
        <BadgeCheck className="h-3.5 w-3.5 text-sky-400" />
        Blue Tick Verified
      </span>
    );
  }

  if (badgeType === "Yellow_Tick") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-semibold text-amber-300 ring-1 ring-inset ring-amber-500/30">
        <BadgeCheck className="h-3.5 w-3.5 text-amber-400" />
        Yellow Tick Startup
      </span>
    );
  }

  if (verificationStatus === "Rejected") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/15 px-2.5 py-0.5 text-xs font-medium text-rose-300 ring-1 ring-inset ring-rose-500/30">
        <ShieldAlert className="h-3.5 w-3.5" />
        Verification Rejected
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-zinc-800 px-2.5 py-0.5 text-xs font-medium text-zinc-300 ring-1 ring-inset ring-zinc-700">
      <Clock className="h-3.5 w-3.5 text-pink-400" />
      Pending Verification
    </span>
  );
}
