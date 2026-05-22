import { CheckCircle2, AlertTriangle, AlertCircle, MinusCircle } from 'lucide-react'

export default function ConfidenceBadge({ score }) {
  if (score === null || score === undefined) {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-gray-400">
        <MinusCircle size={14} /> N/A
      </span>
    )
  }

  if (score > 80) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-green-700 bg-green-50 px-2 py-0.5 rounded-full">
        <CheckCircle2 size={14} /> {score.toFixed(0)}%
      </span>
    )
  }

  if (score >= 70) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full">
        <AlertTriangle size={14} /> {score.toFixed(0)}%
      </span>
    )
  }

  return (
    <span className="inline-flex items-center gap-1 text-xs font-medium text-red-700 bg-red-50 px-2 py-0.5 rounded-full">
      <AlertCircle size={14} /> {score.toFixed(0)}%
    </span>
  )
}
