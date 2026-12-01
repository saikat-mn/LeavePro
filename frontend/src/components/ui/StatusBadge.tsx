import { cn } from '@/lib/utils'
import type { LeaveStatus } from '@/types'

const STATUS_CONFIG: Record<LeaveStatus, { label: string; classes: string }> = {
  PENDING: { label: 'Pending', classes: 'bg-amber-50 text-amber-700 border-amber-200' },
  APPROVED: { label: 'Approved', classes: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  REJECTED: { label: 'Rejected', classes: 'bg-red-50 text-red-700 border-red-200' },
  CANCELLED: { label: 'Cancelled', classes: 'bg-slate-100 text-slate-600 border-slate-200' },
}

export default function StatusBadge({ status }: { status: LeaveStatus }) {
  const cfg = STATUS_CONFIG[status] ?? { label: status, classes: 'bg-slate-100 text-slate-600 border-slate-200' }
  return (
    <span className={cn('inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold', cfg.classes)}>
      {cfg.label}
    </span>
  )
}
