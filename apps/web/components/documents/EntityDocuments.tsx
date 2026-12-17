"use client"

import { useId, useState } from "react"
import { useDropzone } from "react-dropzone"
import { Upload, File, Loader2, X, Download, Trash2, AlertTriangle, CheckCircle2, Clock } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { Badge } from "@/components/ui/badge"
import {
    AlertDialog,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { cn } from "@/lib/utils"
import type { Attachment } from "@/lib/api/attachments"

interface EntityDocumentsProps {
    attachments: Attachment[]
    isLoading: boolean
    isError?: boolean
    onRetry: () => unknown
    onUpload: (file: File) => Promise<unknown>
    onDownload: (id: string) => void
    onDelete: (id: string) => Promise<unknown>
    isUploading: boolean
    isDownloading: boolean
    isDeleting: boolean
    canEdit?: boolean
    inputLabel?: string
    listLabel?: string
    loadingLabel?: string
    emptyLabel?: string
    emptyDescription?: string
    className?: string
}

const ALLOWED_EXTENSIONS = ["pdf", "png", "jpg", "jpeg", "doc", "docx", "xls", "xlsx"]
const ALLOWED_EXTENSION_SET = new Set(ALLOWED_EXTENSIONS)
const MAX_FILE_SIZE = 25 * 1024 * 1024 // 25 MB

type UploadAcceptedFile = (file: File) => Promise<void>

function uploadAcceptedFilesSequentially(
    files: File[],
    uploadAcceptedFile: UploadAcceptedFile,
): Promise<void> {
    return files.reduce<Promise<void>>(
        (previousUpload, file) => previousUpload.then(() => uploadAcceptedFile(file)),
        Promise.resolve(),
    )
}

function formatFileSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function getScanStatusBadge(status: string, quarantined: boolean) {
    if (quarantined && status !== "infected" && status !== "error") {
        return (
            <Badge variant="outline" className="text-yellow-600 border-yellow-300 bg-yellow-50">
                <Clock className="size-3 mr-1" aria-hidden="true" />
                Scanning
            </Badge>
        )
    }

    switch (status) {
        case "clean":
            return (
                <Badge variant="outline" className="text-green-600 border-green-300 bg-green-50">
                    <CheckCircle2 className="size-3 mr-1" aria-hidden="true" />
                    Clean
                </Badge>
            )
        case "infected":
            return (
                <Badge variant="destructive">
                    <AlertTriangle className="size-3 mr-1" aria-hidden="true" />
                    Infected
                </Badge>
            )
        case "error":
            return (
                <Badge variant="outline" className="text-orange-600 border-orange-300 bg-orange-50">
                    <AlertTriangle className="size-3 mr-1" aria-hidden="true" />
                    Scan Error
                </Badge>
            )
        default:
            return (
                <Badge variant="outline" className="text-yellow-600 border-yellow-300 bg-yellow-50">
                    <Clock className="size-3 mr-1" aria-hidden="true" />
                    Pending
                </Badge>
            )
    }
}

export function EntityDocuments({
    attachments, isLoading, isError = false, onRetry, onUpload, onDownload, onDelete,
    isUploading, isDownloading, isDeleting, canEdit = true,
    inputLabel = "Upload attachments", listLabel = "Attachments",
    loadingLabel = "Loading attachments…", emptyLabel = "No attachments yet",
    emptyDescription, className,
}: EntityDocumentsProps) {
    const [uploadProgress, setUploadProgress] = useState<number | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [liveMessage, setLiveMessage] = useState("")
    const [deleteTarget, setDeleteTarget] = useState<string | null>(null)
    const dropzoneInputId = useId()

    const onDrop = (acceptedFiles: File[]) => {
        setError(null)

        void uploadAcceptedFilesSequentially(acceptedFiles, async (file) => {
            // Validate extension
            const ext = file.name.split(".").pop()?.toLowerCase()
            if (!ext || !ALLOWED_EXTENSION_SET.has(ext)) {
                const message = `File type .${ext} not allowed`
                setError(message)
                setLiveMessage(message)
                return
            }

            // Validate size
            if (file.size > MAX_FILE_SIZE) {
                const message = "File exceeds 25 MB limit"
                setError(message)
                setLiveMessage(message)
                return
            }

            try {
                setLiveMessage(`Uploading ${file.name}`)
                setUploadProgress(0)
                await onUpload(file)
                setUploadProgress(100)
                setLiveMessage(`Uploaded ${file.name}`)
                setTimeout(() => setUploadProgress(null), 1000)
            } catch (err) {
                const message = err instanceof Error ? err.message : "Upload failed"
                setError(message)
                setLiveMessage(message)
                setUploadProgress(null)
            }
        })
    }

    const { getRootProps, getInputProps, isDragActive, open } = useDropzone({
        onDrop,
        onDropRejected: (rejected) => {
            const first = rejected[0]
            if (!first) return
            const message = first.errors.some((item) => item.code === "file-too-large")
                ? "File exceeds 25 MB limit"
                : "File type not allowed"
            setError(message)
            setLiveMessage(message)
        },
        disabled: !canEdit || isUploading,
        noClick: true,
        noKeyboard: true,
        // react-dropzone 19.2 added paste-to-upload. Keep uploads to drop and the file picker.
        noPaste: true,
        accept: {
            "application/pdf": [".pdf"],
            "image/*": [".png", ".jpg", ".jpeg"],
            "application/msword": [".doc"],
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
            "application/vnd.ms-excel": [".xls"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
        },
        maxSize: MAX_FILE_SIZE,
    })

    const handleDownload = (attachmentId: string) => {
        onDownload(attachmentId)
    }

    const handleDelete = (attachmentId: string) => {
        setDeleteTarget(attachmentId)
    }

    const confirmDelete = async () => {
        if (!deleteTarget) return
        setError(null)
        try {
            await onDelete(deleteTarget)
            setDeleteTarget(null)
        } catch (err) {
            const message = err instanceof Error ? err.message : "Delete failed"
            setError(message)
            setLiveMessage(message)
        }
    }

    const deleteTargetName = attachments.find((attachment) => attachment.id === deleteTarget)?.filename

    return (
        <div className={cn("space-y-4", className)}>
            <div aria-live="polite" className="sr-only">
                {liveMessage}
            </div>

            {/* Upload Zone */}
            {canEdit && <div
                {...getRootProps({
                    role: "button",
                    "aria-label": "Upload attachments",
                    tabIndex: 0,
                    onClick: (event) => {
                        event.preventDefault()
                        open()
                    },
                    onKeyDown: (event) => {
                        if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault()
                            open()
                        }
                    },
                })}
                className={cn(
                    "border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/60 focus-visible:ring-offset-2",
                    isDragActive
                        ? "border-primary bg-primary/5"
                        : "border-muted-foreground/25 hover:border-primary/50"
                )}
            >
                <Input
                    {...getInputProps({
                        id: dropzoneInputId,
                        name: "record_attachments",
                        "aria-label": inputLabel,
                    })}
                />
                <Upload className="size-8 mx-auto mb-2 text-muted-foreground" aria-hidden="true" />
                {isDragActive ? (
                    <p className="text-sm text-primary">Drop files here…</p>
                ) : (
                    <>
                        <p className="text-sm text-muted-foreground">
                            Drag & drop files here, or click to select
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">
                            PDF, images, Word, Excel • Max 25 MB
                        </p>
                    </>
                )}
            </div>}

            {/* Upload Progress */}
            {uploadProgress !== null && (
                <div className="flex items-center gap-3">
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                    <Progress value={uploadProgress} className="flex-1" />
                    <span className="text-sm text-muted-foreground">{uploadProgress}%</span>
                </div>
            )}

            {/* Error */}
            {error && (
                <div role="alert" className="flex items-center gap-2 text-sm text-destructive">
                    <AlertTriangle className="size-4" aria-hidden="true" />
                    {error}
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setError(null)}
                        aria-label="Dismiss upload error"
                    >
                        <X className="size-4" aria-hidden="true" />
                    </Button>
                </div>
            )}

            {/* Attachments List */}
            {isLoading ? (
                <div role="status" className="flex items-center justify-center gap-2 py-4">
                    <span>{loadingLabel}</span>
                    <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
                </div>
            ) : isError ? (
                <div className="flex items-center justify-between gap-4">
                    <p className="text-sm text-destructive">Failed to load documents.</p>
                    <Button variant="outline" size="sm" onClick={() => { void onRetry() }}>Retry</Button>
                </div>
            ) : attachments.length > 0 ? (
                <ul className="space-y-2" aria-label={listLabel}>
                    {attachments.map((attachment: Attachment) => (
                        <li
                            key={attachment.id}
                            className="flex items-center gap-3 p-3 rounded-lg border bg-card"
                        >
                            <File className="size-5 text-muted-foreground shrink-0" aria-hidden="true" />

                            <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium truncate">{attachment.filename}</p>
                                <p className="text-xs text-muted-foreground">
                                    {formatFileSize(attachment.file_size)}
                                </p>
                            </div>

                            {getScanStatusBadge(attachment.scan_status, attachment.quarantined)}

                            <div className="flex items-center gap-1">
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleDownload(attachment.id)}
                                    disabled={attachment.quarantined || ["infected", "error"].includes(attachment.scan_status) || isDownloading}
                                    title={attachment.quarantined ? "Pending virus scan" : "Download"}
                                    aria-label={`Download ${attachment.filename}`}
                                >
                                    <Download className="size-4" aria-hidden="true" />
                                </Button>
                                {canEdit && <Button
                                    variant="destructive-ghost"
                                    size="sm"
                                    onClick={() => handleDelete(attachment.id)}
                                    disabled={isDeleting}
                                    className="text-muted-foreground"
                                    aria-label={`Delete ${attachment.filename}`}
                                >
                                    <Trash2 className="size-4" aria-hidden="true" />
                                </Button>}
                            </div>
                        </li>
                    ))}
                </ul>
            ) : (
                <div className="rounded-lg border bg-muted/20 py-8 px-4 text-center">
                    <File className="size-7 text-muted-foreground/70 mx-auto mb-2" aria-hidden="true" />
                    <p className="text-sm font-medium text-muted-foreground">{emptyLabel}</p>
                    {emptyDescription && <p className="text-xs text-muted-foreground/80 mt-1">{emptyDescription}</p>}
                </div>
            )}

            {/* Delete Confirmation Dialog */}
            <AlertDialog open={deleteTarget !== null} onOpenChange={(open) => !open && setDeleteTarget(null)}>
                <AlertDialogContent>
                    <AlertDialogHeader>
                        <AlertDialogTitle>Delete Attachment</AlertDialogTitle>
                        <AlertDialogDescription>
                            {deleteTargetName ? (
                                <>
                                    This will permanently delete <strong>{deleteTargetName}</strong>.
                                </>
                            ) : (
                                <>This will permanently delete this file.</>
                            )}
                        </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                        <AlertDialogCancel disabled={isDeleting}>Cancel</AlertDialogCancel>
                        <Button
                            variant="destructive"
                            onClick={() => { void confirmDelete() }}
                            disabled={isDeleting}
                        >
                            {isDeleting && (
                                <Loader2 className="mr-2 size-4 animate-spin" aria-hidden="true" />
                            )}
                            Delete
                        </Button>
                    </AlertDialogFooter>
                </AlertDialogContent>
            </AlertDialog>
        </div>
    )
}
