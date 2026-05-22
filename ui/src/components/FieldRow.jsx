import { useState } from 'react'
import { Pencil, Check, X } from 'lucide-react'
import ConfidenceBadge from './ConfidenceBadge'

export default function FieldRow({
  label,
  value,
  prefix = '',
  confidence,
  highlight = false,
  editable = false,
  edited = false,
  onSave,
}) {
  const [isEditing, setIsEditing] = useState(false)
  const [draft, setDraft] = useState(value ?? '')

  const startEdit = () => {
    setDraft(value ?? '')
    setIsEditing(true)
  }

  const handleSave = () => {
    onSave?.(draft.trim() || null)
    setIsEditing(false)
  }

  const handleCancel = () => {
    setDraft(value ?? '')
    setIsEditing(false)
  }

  const displayValue = value ? `${prefix}${value}` : <span className="text-gray-400 italic">Not detected</span>

  return (
    <div
      className={`flex items-start justify-between gap-4 px-4 py-3 border-b border-gray-100 ${
        highlight ? 'bg-amber-50/40' : ''
      }`}
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <div className="text-xs uppercase tracking-wide text-gray-500 font-medium">{label}</div>
          {edited && (
            <span className="text-[10px] uppercase tracking-wide font-semibold text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded">
              Edited
            </span>
          )}
        </div>
        {isEditing ? (
          <div className="flex items-center gap-2 mt-1">
            <input
              type="text"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleSave()
                if (e.key === 'Escape') handleCancel()
              }}
              autoFocus
              className="flex-1 px-2 py-1 text-sm border border-primary-400 rounded focus:outline-none focus:ring-2 focus:ring-primary-300"
            />
            <button
              onClick={handleSave}
              className="p-1 text-green-700 hover:bg-green-50 rounded"
              title="Save"
            >
              <Check size={16} />
            </button>
            <button
              onClick={handleCancel}
              className="p-1 text-gray-500 hover:bg-gray-100 rounded"
              title="Cancel"
            >
              <X size={16} />
            </button>
          </div>
        ) : (
          <div
            className={`text-sm text-gray-900 mt-0.5 break-words ${
              onSave ? 'cursor-text hover:bg-gray-50 -mx-1 px-1 rounded' : ''
            }`}
            onDoubleClick={onSave ? startEdit : undefined}
            title={onSave ? 'Double-click to edit' : undefined}
          >
            {displayValue}
          </div>
        )}
      </div>
      <div className="shrink-0 mt-1 flex items-center gap-2">
        {confidence !== undefined && <ConfidenceBadge score={confidence} />}
        {editable && !isEditing && (
          <button
            onClick={startEdit}
            className="p-1 text-gray-500 hover:text-primary-600 hover:bg-primary-50 rounded"
            title={`Edit ${label}`}
          >
            <Pencil size={14} />
          </button>
        )}
      </div>
    </div>
  )
}
