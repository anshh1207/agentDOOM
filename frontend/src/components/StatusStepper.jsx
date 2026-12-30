import { CheckCircle2, Circle, XCircle } from "lucide-react";

const PIPELINE_STEPS = [
  "Applied",
  "Under Review",
  "Shortlisted",
  "Interview Scheduled",
  "Selected",
];

export function StatusStepper({ status, isWithdrawn }) {
  if (isWithdrawn) {
    return (
      <div className="inline-flex items-center gap-1.5 rounded-full bg-zinc-800 px-3 py-1 text-xs font-semibold text-zinc-300 ring-1 ring-zinc-700">
        <XCircle className="h-3.5 w-3.5 text-zinc-400" />
        Withdrawn (was {status})
      </div>
    );
  }

  if (status === "Rejected") {
    return (
      <div className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 px-3 py-1 text-xs font-semibold text-rose-300 ring-1 ring-rose-500/30">
        <XCircle className="h-3.5 w-3.5 text-rose-400" />
        Rejected
      </div>
    );
  }

  const activeIdx = PIPELINE_STEPS.indexOf(status);

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {PIPELINE_STEPS.map((step, idx) => {
        const done = idx <= activeIdx;
        const current = idx === activeIdx;
        return (
          <div key={step} className="flex items-center gap-1.5">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                current
                  ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white shadow-sm shadow-pink-950/50"
                  : done
                  ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
                  : "bg-zinc-800 text-zinc-400 ring-1 ring-zinc-700/60"
              }`}
            >
              {done ? (
                <CheckCircle2 className="h-3 w-3" />
              ) : (
                <Circle className="h-3 w-3" />
              )}
              {step}
            </span>
            {idx < PIPELINE_STEPS.length - 1 && (
              <span className="text-xs text-zinc-600">→</span>
            )}
          </div>
        );
      })}
    </div>
  );
}
