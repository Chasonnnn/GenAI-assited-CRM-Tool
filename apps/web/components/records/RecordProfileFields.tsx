"use client"

import * as React from "react"
import { flushSync } from "react-dom"
import { Button } from "@/components/ui/button"
import { EMPTY_VALUE_LABEL, EmptyValue } from "@/components/ui/empty-value"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { CheckIcon, EyeIcon, PencilIcon, XIcon } from "lucide-react"
import { formatHeight } from "@/components/surrogates/detail/surrogate-detail-utils"
import { serializeHeightSelection, splitHeightFt } from "@/lib/height"
import { formatRace } from "@/lib/formatters"
import { useRecordEditing } from "@/components/records/RecordEditingContext"
import { getSelectLabel, humanizeSelectKey } from "@/lib/select-labels"
import { useFocusWhen } from "@/lib/hooks/use-focus-when"
import { useInlineEditorFocus } from "@/lib/hooks/use-inline-editor-focus"

const RACE_OPTIONS = [
    "american_indian_or_alaska_native",
    "asian",
    "black_or_african_american",
    "hispanic_or_latino",
    "native_hawaiian_or_other_pacific_islander",
    "white",
    "other_please_specify",
] as const

const RACE_OPTION_ALIASES: Record<string, (typeof RACE_OPTIONS)[number]> = {
    american_indian_alaska_native: "american_indian_or_alaska_native",
    black_african_american: "black_or_african_american",
    native_hawaiian_or_pacific_islander: "native_hawaiian_or_other_pacific_islander",
    native_hawaiian_or_other_pacific_islanders: "native_hawaiian_or_other_pacific_islander",
    other: "other_please_specify",
    other_please_specified: "other_please_specify",
}

function normalizeRaceOptionKey(value: string | null | undefined): string {
    const normalized = value?.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") ?? ""
    if (!normalized) return ""
    const aliased = RACE_OPTION_ALIASES[normalized] ?? normalized
    return RACE_OPTIONS.includes(aliased as (typeof RACE_OPTIONS)[number]) ? aliased : ""
}

type SelectOption = {
    value: string
    label: string
}

/** One label helper for the display, the trigger and the read-only name; never the raw key. */
function formatSelectValue(
    value: string | null | undefined,
    options: readonly SelectOption[],
    placeholder: string
) {
    return getSelectLabel(value, options, {
        emptyLabel: placeholder,
        unknownLabel: humanizeSelectKey(value) ?? "Unknown",
    })
}

// These editors have no blur save: only Enter, Escape, the Save and Cancel buttons and a saving
// selection close them, so each save and cancel handler requests the focus return.

/** Escape on an editor control cancels the edit; Escape in an open list only closes the list. */
function isEditorEscape(event: React.KeyboardEvent<HTMLElement>) {
    const target = event.target as Element
    return (
        event.key === "Escape" &&
        event.currentTarget.contains(target) &&
        target.closest('[aria-expanded="true"]') === null
    )
}

/** Read-only fields render a disabled button; its name carries the value so it is not hidden. */
function readOnlyFieldName(label: string, valueText: string | null | undefined) {
    return `${label}: ${valueText || EMPTY_VALUE_LABEL}`
}

export function PersonalInfoRow({
    label,
    children,
}: {
    label: string
    children: React.ReactNode
}) {
    return (
        <div className="grid gap-1 sm:grid-cols-[8.25rem_minmax(0,1fr)] sm:items-center">
            <span className="text-sm text-muted-foreground">{label}:</span>
            <div className="min-w-0 text-sm">{children}</div>
        </div>
    )
}

export function InlineSelectField({
    value,
    options,
    onSave,
    label,
    placeholder = "Not provided",
    saveOnSelect = true,
    triggerClassName = "w-48",
}: {
    value: string | null | undefined
    options: readonly SelectOption[]
    onSave: (value: string | null) => Promise<void>
    label: string
    placeholder?: string
    saveOnSelect?: boolean
    triggerClassName?: string
}) {
    const canEdit = useRecordEditing()
    const [isEditing, setIsEditing] = React.useState(false)
    const [editValue, setEditValue] = React.useState(value ?? "")
    const [isSaving, setIsSaving] = React.useState(false)
    const [error, setError] = React.useState<string | null>(null)
    const triggerRef = React.useRef<HTMLButtonElement>(null)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn } =
        useInlineEditorFocus<HTMLButtonElement>(isEditing)

    useFocusWhen(triggerRef, canEdit && isEditing)

    const displayText = value ? formatSelectValue(value, options, placeholder) : null
    const displayValue = displayText ?? <EmptyValue />

    const handleStartEdit = () => {
        setEditValue(value ?? "")
        setError(null)
        setIsEditing(true)
    }

    const handleCancel = () => {
        requestReturn()
        returnFocusOnClose()
        setEditValue(value ?? "")
        setError(null)
        setIsEditing(false)
    }

    const handleSave = async (nextValue = editValue) => {
        requestReturn()
        if (!canEdit || isSaving) return
        const normalizedValue = nextValue || null
        if ((value ?? "") === (nextValue ?? "")) {
            returnFocusOnClose()
            setIsEditing(false)
            return
        }

        setIsSaving(true)
        const finishSaving = () => setIsSaving(false)
        try {
            await onSave(normalizedValue)
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            finishSaving()
        } catch (err) {
            // Commit now so the controls are enabled again before one takes focus back.
            flushSync(() => {
                setError(err instanceof Error ? err.message : `Failed to save ${label}`)
                finishSaving()
            })
            keepFocusIn(triggerRef.current)
        }
    }

    if (!canEdit || !isEditing) {
        return (
            <Button unstyled
                ref={returnTargetRef}
                type="button"
                className="group -mx-1 flex w-fit cursor-pointer items-center gap-1 rounded px-1 transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                disabled={!canEdit}
                onClick={handleStartEdit}
                aria-label={canEdit ? `Edit ${label}` : readOnlyFieldName(label, displayText)}
            >
                <span>{displayValue}</span>
                <PencilIcon
                    className="size-3 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                    aria-hidden="true"
                />
            </Button>
        )
    }

    return (
        <div
            className="space-y-1"
            {...editorProps}
            onKeyDown={(event) => {
                if (!isSaving && isEditorEscape(event)) handleCancel()
            }}
        >
            <div className="flex max-w-full flex-wrap items-center gap-1">
                <Select
                    value={editValue}
                    onValueChange={(nextValue) => {
                        const normalizedValue = nextValue ?? ""
                        setEditValue(normalizedValue)
                        if (saveOnSelect) {
                            void handleSave(normalizedValue)
                        }
                    }}
                    disabled={isSaving}
                >
                    <SelectTrigger
                        ref={triggerRef}
                        aria-label={label}
                        size="sm"
                        className={triggerClassName}
                    >
                        <SelectValue>
                            {(selectedValue: string | null) =>
                                formatSelectValue(selectedValue, options, placeholder)
                            }
                        </SelectValue>
                    </SelectTrigger>
                    <SelectContent className={triggerClassName}>
                        <SelectGroup>
                            <SelectItem value="">{placeholder}</SelectItem>
                            {options.map((option) => (
                                <SelectItem key={option.value} value={option.value}>
                                    {option.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>
                {!saveOnSelect && (
                    <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="size-6"
                        onClick={() => void handleSave()}
                        disabled={isSaving}
                        aria-label={`Save ${label}`}
                    >
                        <CheckIcon className="size-3 text-green-600" aria-hidden="true" />
                    </Button>
                )}
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleCancel}
                    disabled={isSaving}
                    aria-label={`Cancel ${label}`}
                >
                    <XIcon className="size-3 text-destructive" aria-hidden="true" />
                </Button>
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
        </div>
    )
}

export function ProfileMetric({
    icon: Icon,
    label,
    primary,
    secondary,
    warning,
    badge,
}: {
    icon: React.ComponentType<{ className?: string }>
    label: string
    primary: React.ReactNode
    secondary?: React.ReactNode
    warning?: React.ReactNode
    badge?: React.ReactNode
}) {
    return (
        <div className="grid h-full grid-cols-[2.25rem_minmax(0,1fr)] gap-3 rounded-lg p-2">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-rose-100/65 text-rose-900 dark:bg-rose-950/40 dark:text-rose-100">
                <Icon className="size-4" />
            </div>
            <div className="min-w-0 space-y-0.5">
                <div className="flex items-center gap-1.5">
                    <span className="text-sm text-muted-foreground">{label}:</span>
                    {warning}
                </div>
                <div className="min-w-0 text-sm text-foreground">{primary}</div>
                {secondary && <div className="text-xs text-muted-foreground">{secondary}</div>}
                {badge}
            </div>
        </div>
    )
}

export function InlineHeightField({
    value,
    onSave,
}: {
    value: number | string | null | undefined
    onSave: (value: number | null) => Promise<void>
}) {
    const canEdit = useRecordEditing()
    const [isEditing, setIsEditing] = React.useState(false)
    const [feet, setFeet] = React.useState("")
    const [inches, setInches] = React.useState("")
    const [isSaving, setIsSaving] = React.useState(false)
    const [error, setError] = React.useState<string | null>(null)
    const triggerRef = React.useRef<HTMLButtonElement>(null)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn } =
        useInlineEditorFocus<HTMLButtonElement>(isEditing)

    useFocusWhen(triggerRef, canEdit && isEditing)

    // formatHeight returns "-" for unparseable or non-positive heights.
    const formattedHeight = value != null ? formatHeight(value) : null
    const displayText = formattedHeight && formattedHeight !== "-" ? formattedHeight : null
    const displayValue = displayText ?? <EmptyValue />

    const handleStartEdit = () => {
        const selection = splitHeightFt(value)
        setFeet(selection.feet)
        setInches(selection.inches)
        setError(null)
        setIsEditing(true)
    }

    const handleCancel = () => {
        requestReturn()
        returnFocusOnClose()
        const selection = splitHeightFt(value)
        setFeet(selection.feet)
        setInches(selection.inches)
        setError(null)
        setIsEditing(false)
    }

    const handleSave = async () => {
        requestReturn()
        if (!canEdit || isSaving) return
        const nextValue = serializeHeightSelection(feet, inches)
        if ((feet !== "" || inches !== "") && nextValue === null) {
            setError("Invalid height")
            return
        }

        setIsSaving(true)
        const finishSaving = () => setIsSaving(false)
        try {
            await onSave(nextValue)
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            finishSaving()
        } catch (err) {
            // Commit now so the controls are enabled again before one takes focus back.
            flushSync(() => {
                setError(err instanceof Error ? err.message : "Failed to save")
                finishSaving()
            })
            keepFocusIn(triggerRef.current)
        }
    }

    if (!canEdit || !isEditing) {
        return (
            <Button unstyled
                ref={returnTargetRef}
                type="button"
                className="group -mx-1 flex cursor-pointer items-center gap-1 rounded px-1 transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                disabled={!canEdit}
                onClick={handleStartEdit}
                aria-label={canEdit ? "Edit Height" : readOnlyFieldName("Height", displayText)}
            >
                <span>{displayValue}</span>
                <PencilIcon
                    className="size-3 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                    aria-hidden="true"
                />
            </Button>
        )
    }

    return (
        <div
            className="space-y-1"
            {...editorProps}
            onKeyDown={(event) => {
                if (!isSaving && isEditorEscape(event)) handleCancel()
            }}
        >
            <div className="flex flex-wrap items-center gap-1">
                <Select
                    value={feet}
                    onValueChange={(value) => {
                        const next = value ?? ""
                        setFeet(next)
                        // Clearing feet clears the height, matching the Edit dialog.
                        if (!next) setInches("")
                    }}
                    disabled={isSaving}
                >
                    <SelectTrigger
                        ref={triggerRef} aria-label="Height feet" size="sm" className="w-20">
                        <SelectValue>
                            {(value: string | null) => (value ? `${value} ft` : "ft")}
                        </SelectValue>
                    </SelectTrigger>
                    <SelectContent className="w-24">
                        <SelectGroup>
                            {/* An explicit clear choice, not a placeholder row. */}
                            <SelectItem value="">{EMPTY_VALUE_LABEL}</SelectItem>
                            {Array.from({ length: 9 }, (_, option) => option).map((option) => (
                                <SelectItem key={`inline-height-feet-${option}`} value={String(option)}>
                                    {option} ft
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>
                <Select
                    value={inches || null}
                    onValueChange={(value) => setInches(value ?? "")}
                    disabled={isSaving || !feet}
                >
                    <SelectTrigger aria-label="Height inches" size="sm" className="w-20">
                        <SelectValue>
                            {(value: string | null) => (value ? `${value} in` : "in")}
                        </SelectValue>
                    </SelectTrigger>
                    <SelectContent className="w-24">
                        <SelectGroup>
                            {Array.from({ length: 12 }, (_, option) => option).map((option) => (
                                <SelectItem key={`inline-height-inches-${option}`} value={String(option)}>
                                    {option} in
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleSave}
                    disabled={isSaving}
                    aria-label="Save Height"
                >
                    <CheckIcon className="size-3 text-green-600" aria-hidden="true" />
                </Button>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleCancel}
                    disabled={isSaving}
                    aria-label="Cancel Height"
                >
                    <XIcon className="size-3 text-destructive" aria-hidden="true" />
                </Button>
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
        </div>
    )
}

export function InlineRaceField({
    value,
    onSave,
}: {
    value: string | null | undefined
    onSave: (value: string | null) => Promise<void>
}) {
    const canEdit = useRecordEditing()
    const [isEditing, setIsEditing] = React.useState(false)
    const [editValue, setEditValue] = React.useState(() => normalizeRaceOptionKey(value))
    const [isSaving, setIsSaving] = React.useState(false)
    const [error, setError] = React.useState<string | null>(null)
    const triggerRef = React.useRef<HTMLButtonElement>(null)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn } =
        useInlineEditorFocus<HTMLButtonElement>(isEditing)

    useFocusWhen(triggerRef, canEdit && isEditing)

    const displayValue = formatRace(value)
    const fieldLabel = "Race / Ethnicity"

    const handleStartEdit = () => {
        setEditValue(normalizeRaceOptionKey(value))
        setError(null)
        setIsEditing(true)
    }

    const handleCancel = () => {
        requestReturn()
        returnFocusOnClose()
        setEditValue(normalizeRaceOptionKey(value))
        setError(null)
        setIsEditing(false)
    }

    const handleSave = async () => {
        requestReturn()
        if (!canEdit || isSaving) return
        const currentValue = normalizeRaceOptionKey(value)
        if (editValue === currentValue) {
            returnFocusOnClose()
            setIsEditing(false)
            return
        }

        setIsSaving(true)
        const finishSaving = () => setIsSaving(false)
        try {
            await onSave(editValue || null)
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            finishSaving()
        } catch (err) {
            // Commit now so the controls are enabled again before one takes focus back.
            flushSync(() => {
                setError(err instanceof Error ? err.message : "Failed to save")
                finishSaving()
            })
            keepFocusIn(triggerRef.current)
        }
    }

    if (!canEdit || !isEditing) {
        return (
            <Button unstyled
                ref={returnTargetRef}
                type="button"
                className="group -mx-1 flex w-fit cursor-pointer items-center gap-1 rounded px-1 transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                disabled={!canEdit}
                onClick={handleStartEdit}
                aria-label={canEdit ? `Edit ${fieldLabel}` : readOnlyFieldName(fieldLabel, displayValue)}
            >
                <span>{displayValue || <EmptyValue />}</span>
                <PencilIcon
                    className="size-3 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                    aria-hidden="true"
                />
            </Button>
        )
    }

    return (
        <div
            className="space-y-1"
            {...editorProps}
            onKeyDown={(event) => {
                if (!isSaving && isEditorEscape(event)) handleCancel()
            }}
        >
            <div className="flex max-w-full flex-wrap items-center gap-1">
                <Select
                    value={editValue}
                    onValueChange={(value) => setEditValue(value ?? "")}
                    disabled={isSaving}
                >
                    <SelectTrigger
                        ref={triggerRef}
                        aria-label={fieldLabel}
                        size="sm"
                        className="w-64 max-w-full"
                    >
                        <SelectValue>
                            {(value: string | null) => (value ? formatRace(value) : "No race selected")}
                        </SelectValue>
                    </SelectTrigger>
                    <SelectContent className="w-64 max-w-full">
                        <SelectGroup>
                            <SelectItem value="">No race selected</SelectItem>
                            {RACE_OPTIONS.map((raceKey) => (
                                <SelectItem key={raceKey} value={raceKey}>
                                    {formatRace(raceKey)}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleSave}
                    disabled={isSaving}
                    aria-label={`Save ${fieldLabel}`}
                >
                    <CheckIcon className="size-3 text-green-600" aria-hidden="true" />
                </Button>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleCancel}
                    disabled={isSaving}
                    aria-label={`Cancel ${fieldLabel}`}
                >
                    <XIcon className="size-3 text-destructive" aria-hidden="true" />
                </Button>
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
        </div>
    )
}

export function InlineWeightField({
    value,
    onSave,
}: {
    value: number | null | undefined
    onSave: (value: number | null) => Promise<void>
}) {
    const canEdit = useRecordEditing()
    const [isEditing, setIsEditing] = React.useState(false)
    const [editValue, setEditValue] = React.useState("")
    const [isSaving, setIsSaving] = React.useState(false)
    const [error, setError] = React.useState<string | null>(null)
    const inputRef = React.useRef<HTMLInputElement>(null)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn } =
        useInlineEditorFocus<HTMLButtonElement>(isEditing)

    useFocusWhen(inputRef, canEdit && isEditing)

    const handleStartEdit = () => {
        setEditValue("")
        setError(null)
        setIsEditing(true)
    }

    const handleCancel = () => {
        requestReturn()
        returnFocusOnClose()
        setEditValue("")
        setError(null)
        setIsEditing(false)
    }

    const handleSave = async () => {
        requestReturn()
        if (!canEdit || isSaving) return
        const trimmed = editValue.trim()
        if (!trimmed) {
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            return
        }
        const parsed = trimmed ? Number(trimmed) : null
        if (parsed !== null && (!Number.isFinite(parsed) || parsed < 0)) {
            setError("Enter a valid weight")
            return
        }
        if (parsed === value) {
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            return
        }

        setIsSaving(true)
        const finishSaving = () => setIsSaving(false)
        try {
            await onSave(parsed)
            returnFocusOnClose()
            setIsEditing(false)
            setError(null)
            finishSaving()
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to save")
            finishSaving()
            keepFocusIn(inputRef.current)
        }
    }

    if (!canEdit || !isEditing) {
        return (
            <Button unstyled
                ref={returnTargetRef}
                type="button"
                className="group -mx-1 flex w-fit cursor-pointer items-center gap-1 rounded px-1 transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                disabled={!canEdit}
                onClick={handleStartEdit}
                aria-label={
                    canEdit ? "Edit Weight" : readOnlyFieldName("Weight", value != null ? `${value} lb` : null)
                }
            >
                <span>{value != null ? `${value} lb` : <EmptyValue />}</span>
                <PencilIcon
                    className="size-3 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                    aria-hidden="true"
                />
            </Button>
        )
    }

    return (
        <div className="space-y-1" {...editorProps}>
            <div className="flex items-center gap-1">
                <Input
                    ref={inputRef}
                    type="number"
                    min="0"
                    value={editValue}
                    onChange={(event) => setEditValue(event.target.value)}
                    onKeyDown={(event) => {
                        if (isSaving) return
                        if (event.key === "Enter") {
                            event.preventDefault()
                            void handleSave()
                        } else if (event.key === "Escape") {
                            handleCancel()
                        }
                    }}
                    className="h-7 w-24 text-sm"
                    // Read-only, not disabled, so the input keeps focus while the save is pending.
                    readOnly={isSaving}
                    aria-label="Weight"
                    placeholder={value != null ? String(value) : undefined}
                />
                <span className="text-sm text-muted-foreground">lb</span>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleSave}
                    disabled={isSaving}
                    aria-label="Save Weight"
                >
                    <CheckIcon className="size-3 text-green-600" aria-hidden="true" />
                </Button>
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    onClick={handleCancel}
                    disabled={isSaving}
                    aria-label="Cancel Weight"
                >
                    <XIcon className="size-3 text-destructive" aria-hidden="true" />
                </Button>
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
        </div>
    )
}

export function PersonalInfoColumn({
    title,
    icon: Icon,
    children,
}: {
    title: string
    icon: React.ComponentType<{ className?: string }>
    children: React.ReactNode
}) {
    return (
        <section className="flex h-full min-w-0 flex-col rounded-lg border border-border/70 bg-card p-4 shadow-sm">
            <h3 className="flex items-center gap-2 text-sm font-medium text-foreground">
                <Icon className="size-4 text-muted-foreground" />
                {title}
            </h3>
            <div className="mt-4 space-y-3">{children}</div>
        </section>
    )
}

export function SectionActionIcon({
    icon,
    tone = "default",
}: {
    icon: React.ReactNode
    tone?: "default" | "destructive"
}) {
    return (
        <span
            className={
                tone === "destructive"
                    ? "flex size-7 items-center justify-center rounded-full bg-destructive/10 text-destructive"
                    : "flex size-7 items-center justify-center rounded-full bg-muted text-muted-foreground"
            }
        >
            {icon}
        </span>
    )
}

export function getAgeLabel(dateOfBirth: string | null | undefined) {
    if (!dateOfBirth) return null
    const parsed = new Date(`${dateOfBirth}T00:00:00`)
    if (Number.isNaN(parsed.getTime())) return null
    const today = new Date()
    let age = today.getFullYear() - parsed.getFullYear()
    const monthDelta = today.getMonth() - parsed.getMonth()
    if (monthDelta < 0 || (monthDelta === 0 && today.getDate() < parsed.getDate())) {
        age -= 1
    }
    return `Age ${age}`
}

export function SsnField({
    label,
    maskedValue,
    revealedValue,
    onReveal,
    onSave,
    isRevealPending,
}: {
    label: string
    maskedValue: string | null | undefined
    revealedValue: string | null
    onReveal: () => Promise<void>
    onSave: (value: string | null) => Promise<void>
    isRevealPending: boolean
}) {
    const canEdit = useRecordEditing()
    const [isEditing, setIsEditing] = React.useState(false)
    const [editValue, setEditValue] = React.useState("")
    const [isSaving, setIsSaving] = React.useState(false)
    const [error, setError] = React.useState<string | null>(null)
    const inputRef = React.useRef<HTMLInputElement>(null)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn } =
        useInlineEditorFocus<HTMLButtonElement>(isEditing)

    useFocusWhen(inputRef, canEdit && isEditing)
    const displayValue = (canEdit && revealedValue) || maskedValue || <EmptyValue />

    const save = async () => {
        requestReturn()
        if (!canEdit || isSaving) return
        setIsSaving(true)
        const finishSaving = () => setIsSaving(false)
        try {
            await onSave(editValue.trim() || null)
            returnFocusOnClose()
            setEditValue("")
            setError(null)
            setIsEditing(false)
            finishSaving()
        } catch (err) {
            setError(err instanceof Error ? err.message : `Failed to save ${label}`)
            finishSaving()
            keepFocusIn(inputRef.current)
        }
    }

    const cancel = () => {
        requestReturn()
        returnFocusOnClose()
        setEditValue("")
        setError(null)
        setIsEditing(false)
    }

    if (canEdit && isEditing) {
        return (
            <div className="space-y-1" {...editorProps}>
                <div className="flex min-w-0 items-center gap-2">
                    <Input
                        ref={inputRef}
                        aria-label={label}
                        value={editValue}
                        onChange={(event) => setEditValue(event.target.value)}
                        onKeyDown={(event) => {
                            if (event.key === "Enter") {
                                event.preventDefault()
                                void save()
                            }
                            if (event.key === "Escape" && !isSaving) cancel()
                        }}
                        placeholder="XXX-XX-XXXX"
                        readOnly={isSaving}
                        className="h-7 min-w-0 rounded-md border border-input bg-background px-2 text-sm"
                    />
                    <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="size-7"
                        onClick={() => void save()}
                        disabled={isSaving}
                        aria-label={`Save ${label}`}
                    >
                        <CheckIcon className="size-3.5" aria-hidden="true" />
                    </Button>
                    <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="size-7"
                        onClick={cancel}
                        disabled={isSaving}
                        aria-label={`Cancel editing ${label}`}
                    >
                        <XIcon className="size-3.5" aria-hidden="true" />
                    </Button>
                </div>
                {error && <p className="text-xs text-destructive">{error}</p>}
            </div>
        )
    }

    return (
        <div className="flex min-w-0 items-center gap-1.5">
            <span className="shrink-0 whitespace-nowrap font-mono text-[13px] tabular-nums">
                {displayValue}
            </span>
            {maskedValue && !revealedValue && (
                <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-7"
                    onClick={() => void onReveal()}
                    disabled={!canEdit || isRevealPending}
                    aria-label={`Reveal ${label}`}
                >
                    <EyeIcon className="size-3.5" aria-hidden="true" />
                </Button>
            )}
            <Button
                type="button"
                variant="ghost"
                size="icon"
                className="size-7"
                onClick={() => {
                    setError(null)
                    setIsEditing(true)
                }}
                ref={returnTargetRef}
                disabled={!canEdit}
                aria-label={`Edit ${label}`}
            >
                <PencilIcon className="size-3.5" aria-hidden="true" />
            </Button>
        </div>
    )
}
