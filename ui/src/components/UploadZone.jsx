import { useDropzone } from 'react-dropzone'
import { Upload, FileImage } from 'lucide-react'

export default function UploadZone({ onFileSelect, disabled }) {
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg', '.bmp', '.tiff'],
    },
    multiple: false,
    disabled,
    onDrop: (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        onFileSelect(acceptedFiles[0])
      }
    },
  })

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors ${
        isDragActive
          ? 'border-primary-500 bg-primary-50'
          : 'border-gray-300 bg-white hover:border-primary-400 hover:bg-gray-50'
      } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
    >
      <input {...getInputProps()} />
      <div className="flex flex-col items-center gap-3">
        <div className="p-3 bg-primary-100 rounded-full">
          {isDragActive ? (
            <FileImage className="text-primary-600" size={32} />
          ) : (
            <Upload className="text-primary-600" size={32} />
          )}
        </div>
        <div>
          <p className="text-base font-medium text-gray-900">
            {isDragActive ? 'Drop your check here' : 'Drag & drop a check image'}
          </p>
          <p className="text-sm text-gray-500 mt-1">
            or <span className="text-primary-600 font-medium">click to browse</span>
          </p>
          <p className="text-xs text-gray-400 mt-3">Supports JPG, PNG, BMP, TIFF</p>
        </div>
      </div>
    </div>
  )
}
