import { useState, useMemo } from 'react'
import { FileText, Loader2, ArrowLeft, Download, Save, CheckCircle2 } from 'lucide-react'
import UploadZone from './components/UploadZone'
import ResultsPanel from './components/ResultsPanel'
import { extractCheck } from './api/checkApi'

export default function App() {
  const [file, setFile] = useState(null)
  const [imageUrl, setImageUrl] = useState(null)
  const [result, setResult] = useState(null)
  const [editedFields, setEditedFields] = useState({})
  const [savedResult, setSavedResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const finalData = useMemo(() => {
    if (!result) return null
    const merged = { ...result, ...editedFields }
    // Recompute review list: edited fields are considered verified
    if (Object.keys(editedFields).length > 0) {
      merged.review_recommended_fields = (result.review_recommended_fields || []).filter(
        (field) => !Object.prototype.hasOwnProperty.call(editedFields, field)
      )
      merged.field_confidence = { ...result.field_confidence }
      Object.keys(editedFields).forEach((field) => {
        merged.field_confidence[field] = 100
      })
    }
    // Recompute amount consistency if amount fields were edited
    if (
      Object.prototype.hasOwnProperty.call(editedFields, 'amount_numeric') ||
      Object.prototype.hasOwnProperty.call(editedFields, 'amount_words_numeric')
    ) {
      const normalize = (val) =>
        val ? String(val).replace(/[$,\s]/g, '') : null
      const a = normalize(merged.amount_numeric)
      const b = normalize(merged.amount_words_numeric)
      if (a && b) {
        merged.amount_consistent = parseFloat(a) === parseFloat(b)
      }
    }
    merged.edited_fields = Object.keys(editedFields)
    return merged
  }, [result, editedFields])

  const hasEdits = Object.keys(editedFields).length > 0

  const handleFileSelect = async (selectedFile) => {
    setFile(selectedFile)
    setImageUrl(URL.createObjectURL(selectedFile))
    setError(null)
    setLoading(true)
    setEditedFields({})
    setSavedResult(null)

    try {
      const data = await extractCheck(selectedFile)
      setResult(data)
    } catch (err) {
      setError(err.message || 'Failed to extract check data')
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setFile(null)
    setImageUrl(null)
    setResult(null)
    setEditedFields({})
    setSavedResult(null)
    setError(null)
  }

  const handleFieldEdit = (field, newValue) => {
    setSavedResult(null)
    setEditedFields((prev) => ({ ...prev, [field]: newValue }))
  }

  const handleSaveFinal = () => {
    setSavedResult(finalData)
  }

  const handleExport = () => {
    const data = savedResult || finalData
    if (!data) return
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `check_${data.check_number || 'extraction'}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-primary-900 rounded-lg">
              <FileText className="text-white" size={20} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-gray-900">Check Data Extraction</h1>
              <p className="text-xs text-gray-500">Automated bank check OCR & field extraction</p>
            </div>
          </div>
          {result && (
            <div className="flex items-center gap-2">
              <button
                onClick={handleExport}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                <Download size={16} /> Export JSON
              </button>
              <button
                onClick={handleReset}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700"
              >
                <ArrowLeft size={16} /> New Check
              </button>
            </div>
          )}
        </div>
      </header>

      {/* Main */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {!result && !loading && (
          <div className="max-w-2xl mx-auto">
            <div className="text-center mb-6">
              <h2 className="text-2xl font-bold text-gray-900">Upload a Check</h2>
              <p className="text-sm text-gray-500 mt-1">
                We'll extract the date, amount, payee, routing/account numbers, and more.
              </p>
            </div>
            <UploadZone onFileSelect={handleFileSelect} disabled={loading} />
            {error && (
              <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md text-sm text-red-700">
                {error}
              </div>
            )}
          </div>
        )}

        {loading && (
          <div className="flex flex-col items-center justify-center py-20">
            <Loader2 className="text-primary-600 animate-spin" size={48} />
            <p className="mt-4 text-base font-medium text-gray-900">Processing check...</p>
            <p className="text-sm text-gray-500 mt-1">Running OCR and extracting fields</p>
          </div>
        )}

        {result && !loading && (
          <ResultsPanel
            data={finalData}
            imageUrl={imageUrl}
            editedFields={editedFields}
            onFieldEdit={handleFieldEdit}
            onSave={handleSaveFinal}
            isSaved={!!savedResult}
            hasEdits={hasEdits}
          />
        )}
      </main>
    </div>
  )
}
