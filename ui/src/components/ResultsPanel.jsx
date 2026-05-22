import { AlertTriangle, CheckCircle2, Clock, Calendar, Save } from 'lucide-react'
import FieldRow from './FieldRow'

const dateValidityStyles = {
  valid: { color: 'text-green-700 bg-green-50', icon: CheckCircle2, label: 'Valid' },
  stale: { color: 'text-amber-700 bg-amber-50', icon: Clock, label: 'Stale (>6 months)' },
  post_dated: { color: 'text-blue-700 bg-blue-50', icon: Calendar, label: 'Post-dated' },
  invalid: { color: 'text-red-700 bg-red-50', icon: AlertTriangle, label: 'Invalid' },
}

export default function ResultsPanel({ data, imageUrl, editedFields = {}, onFieldEdit, onSave, isSaved = false, hasEdits = false }) {
  const fc = data.field_confidence || {}
  const reviewSet = new Set(data.review_recommended_fields || [])

  const isEditable = (field) => reviewSet.has(field)
  const isEdited = (field) => Object.prototype.hasOwnProperty.call(editedFields, field)
  const handleEdit = (field) => (newValue) => onFieldEdit?.(field, newValue)

  const dateValidity = data.date_validity ? dateValidityStyles[data.date_validity] : null
  const DateIcon = dateValidity?.icon

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Left: Image */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <h2 className="text-sm font-semibold text-gray-700 mb-3">Check Image</h2>
        {imageUrl && (
          <img
            src={imageUrl}
            alt="Uploaded check"
            className="w-full rounded-lg border border-gray-200"
          />
        )}
      </div>

      {/* Right: Fields */}
      <div className="space-y-4">
        {/* Summary */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-gray-700">Extraction Summary</h2>
            {reviewSet.size > 0 ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-700 bg-amber-50 px-2 py-1 rounded-full">
                <AlertTriangle size={14} /> {reviewSet.size} field{reviewSet.size > 1 ? 's' : ''} need review
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-green-700 bg-green-50 px-2 py-1 rounded-full">
                <CheckCircle2 size={14} /> All fields verified
              </span>
            )}
          </div>
          {data.amount_consistent === false && (
            <div className="mt-3 p-4 bg-red-50 border-l-4 border-red-500 rounded-md flex items-start gap-3">
              <AlertTriangle className="text-red-600 shrink-0 mt-0.5" size={20} />
              <div className="flex-1">
                <p className="text-sm font-semibold text-red-800">Amount mismatch detected — please review</p>
                <p className="text-sm text-red-700 mt-1">
                  Numeric amount <strong>${data.amount_numeric}</strong> doesn't match the written amount{' '}
                  <strong>${data.amount_words_numeric}</strong>.
                </p>
              </div>
            </div>
          )}
          {dateValidity && data.date_validity !== 'valid' && (
            <div className={`mt-3 p-3 rounded-md text-sm flex items-center gap-2 ${dateValidity.color}`}>
              {DateIcon && <DateIcon size={16} />}
              <span>
                <strong>Date status:</strong> {dateValidity.label}
              </span>
            </div>
          )}
        </div>

        {/* Bank Info */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-4 py-2 bg-gray-50 border-b border-gray-200">
            <h3 className="text-xs font-semibold text-gray-700 uppercase">Bank Information</h3>
          </div>
          <FieldRow label="Bank Name" value={data.bank_name} edited={isEdited('bank_name')} onSave={handleEdit('bank_name')} />
          <FieldRow label="Routing Number" value={data.routing_number} confidence={fc.routing_number} highlight={reviewSet.has('routing_number')} editable={isEditable('routing_number')} edited={isEdited('routing_number')} onSave={handleEdit('routing_number')} />
          <FieldRow label="Account Number" value={data.account_number} confidence={fc.account_number} highlight={reviewSet.has('account_number')} editable={isEditable('account_number')} edited={isEdited('account_number')} onSave={handleEdit('account_number')} />
          <FieldRow label="Check Number" value={data.check_number} confidence={fc.check_number} highlight={reviewSet.has('check_number')} editable={isEditable('check_number')} edited={isEdited('check_number')} onSave={handleEdit('check_number')} />
        </div>

        {/* Transaction */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-4 py-2 bg-gray-50 border-b border-gray-200">
            <h3 className="text-xs font-semibold text-gray-700 uppercase">Transaction Details</h3>
          </div>
          <FieldRow
            label="Date"
            value={data.date_iso ? `${data.date_iso} (${data.date || ''})` : data.date}
            confidence={fc.date}
            highlight={reviewSet.has('date')}
            editable={isEditable('date')}
            edited={isEdited('date')}
            onSave={handleEdit('date')}
          />
          <FieldRow label="Amount" value={data.amount_numeric} prefix="$" confidence={fc.amount_numeric} highlight={reviewSet.has('amount_numeric')} editable={isEditable('amount_numeric')} edited={isEdited('amount_numeric')} onSave={handleEdit('amount_numeric')} />
          <FieldRow label="Amount in Words" value={data.amount_words} confidence={fc.amount_words} highlight={reviewSet.has('amount_words')} editable={isEditable('amount_words')} edited={isEdited('amount_words')} onSave={handleEdit('amount_words')} />
        </div>

        {/* Parties */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-4 py-2 bg-gray-50 border-b border-gray-200">
            <h3 className="text-xs font-semibold text-gray-700 uppercase">Parties</h3>
          </div>
          <FieldRow label="Payee" value={data.payee} confidence={fc.payee} highlight={reviewSet.has('payee')} editable={isEditable('payee')} edited={isEdited('payee')} onSave={handleEdit('payee')} />
          <FieldRow label="Payee Address" value={data.payee_address} confidence={fc.payee_address} highlight={reviewSet.has('payee_address')} editable={isEditable('payee_address')} edited={isEdited('payee_address')} onSave={handleEdit('payee_address')} />
        </div>

        {/* Save action */}
        <div className="flex items-center justify-end gap-3 pt-2">
          {isSaved && (
            <span className="inline-flex items-center gap-1 text-sm font-medium text-green-700">
              <CheckCircle2 size={16} /> Saved
            </span>
          )}
          <button
            onClick={onSave}
            disabled={!hasEdits && isSaved}
            className="flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white bg-green-600 rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed shadow-sm"
          >
            <Save size={16} /> Save
          </button>
        </div>
      </div>
    </div>
  )
}
