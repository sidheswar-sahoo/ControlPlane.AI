const STYLES: Record<string, string> = {
  ALLOW: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  MONITOR: "bg-sky-500/15 text-sky-400 border-sky-500/30",
  MODIFY: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  BLOCK: "bg-red-500/15 text-red-400 border-red-500/30",
  HUMAN_REVIEW: "bg-purple-500/15 text-purple-400 border-purple-500/30",
};

export default function DecisionBadge({ decision }: { decision: string }) {
  const style = STYLES[decision] || "bg-slate-500/15 text-slate-400 border-slate-500/30";
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold border ${style}`}>
      {decision.replace("_", " ")}
    </span>
  );
}
