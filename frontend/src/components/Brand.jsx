import { Files } from "lucide-react";

export default function Brand({ compact = false }) {
  return (
    <div className="flex items-center gap-2.5">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand text-white shadow-sm">
        <Files size={19} strokeWidth={2.2} />
      </span>
      {!compact && <span className="text-[17px] font-bold tracking-tight text-ink">CollabDocs</span>}
    </div>
  );
}
