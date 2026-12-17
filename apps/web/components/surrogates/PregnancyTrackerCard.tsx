"use client"

import { useId, useRef, useState, type Ref } from "react"
import { flushSync } from "react-dom"
import { HeartPulseIcon, Loader2Icon, PencilIcon, PlusIcon, XIcon } from "lucide-react"
import { parseISO, differenceInDays, addDays, format, isValid } from "date-fns"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { ConfirmDialog } from "@/components/ui/confirm-dialog"
import { InlineDateField } from "@/components/inline-date-field"
import { InlineEditField } from "@/components/inline-edit-field"
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import type { DeliveryBaby, SurrogateRead } from "@/lib/types/surrogate"
import { EmbryoStage, SurrogateUpdatePayload } from "@/lib/api/surrogates"
import {
    EMPTY_DELIVERY_BABY,
    MAX_DELIVERY_BABIES,
    type DeliveryBabyField,
    deliveryBabyHasValue,
    normalizeDeliveryBabies,
} from "@/lib/delivery-babies"

const EMBRYO_STAGE_OPTIONS: { value: EmbryoStage; label: string; embryoAgeDays: number | null }[] = [
    { value: "day_3", label: "Day 3 embryo", embryoAgeDays: 3 },
    { value: "day_5", label: "Day 5 blastocyst", embryoAgeDays: 5 },
    { value: "day_6", label: "Day 6 blastocyst", embryoAgeDays: 6 },
    { value: "unknown", label: "Unknown / not provided", embryoAgeDays: null },
]

function getEmbryoAgeDays(stage: EmbryoStage | null | undefined) {
    return EMBRYO_STAGE_OPTIONS.find((option) => option.value === stage)?.embryoAgeDays ?? null
}

function formatEmbryoStage(stage: EmbryoStage | null | undefined) {
    return EMBRYO_STAGE_OPTIONS.find((option) => option.value === stage)?.label ?? "Unknown / not provided"
}

interface PregnancyDataBase {
    daysSinceTransfer: number
}

interface KnownStagePregnancyData extends PregnancyDataBase {
    status: "known"
    gestationalDays: number
    gestationalWeeks: number
    dueDate: Date
    calculatedDueDate: Date
    trimester: "First" | "Second" | "Third"
    daysRemaining: number
    progress: number
}

interface UnknownStagePregnancyData extends PregnancyDataBase {
    status: "unknown"
    dueDate: Date | null
    daysRemaining: number | null
}

type PregnancyData = KnownStagePregnancyData | UnknownStagePregnancyData

function formatPostTransferDuration(daysSinceTransfer: number) {
    const weeks = Math.floor(daysSinceTransfer / 7)
    const days = daysSinceTransfer % 7
    return `(${weeks}w ${days}d post transfer)`
}

/**
 * Gestational age on the delivery date. It uses the transfer date and embryo stage, or, when the
 * stage is unknown, the manual due date (40w 0d). Null when neither is available.
 */
function getGestationalAgeAtDelivery(
    startDate: string | null | undefined,
    deliveryDate: string | null | undefined,
    embryoStage: EmbryoStage | null | undefined,
    dueDateOverride: string | null | undefined
): { weeks: number; days: number } | null {
    if (!deliveryDate) return null
    const delivered = parseISO(deliveryDate)
    if (!isValid(delivered)) return null

    let gestationalDays: number | null = null
    const embryoAgeDays = getEmbryoAgeDays(embryoStage)
    const start = startDate ? parseISO(startDate) : null
    if (start && isValid(start) && embryoAgeDays != null) {
        gestationalDays = differenceInDays(delivered, start) + 14 + embryoAgeDays
    } else if (dueDateOverride) {
        const dueDate = parseISO(dueDateOverride)
        if (isValid(dueDate)) gestationalDays = 280 - differenceInDays(dueDate, delivered)
    }

    if (gestationalDays == null || gestationalDays < 0) return null
    return { weeks: Math.floor(gestationalDays / 7), days: gestationalDays % 7 }
}

function DeliverySummary({ age }: { age: { weeks: number; days: number } }) {
    return (
        <div className="space-y-2">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Gestational Age
            </div>
            <div className="text-lg font-semibold">
                Delivered at {age.weeks}w {age.days}d
            </div>
        </div>
    )
}

function PregnancySummary({ pregnancy }: { pregnancy: PregnancyData }) {
    if (pregnancy.daysSinceTransfer < 0) return null

    return (
        <div className="space-y-2">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Gestational Age
            </div>
            {pregnancy.status === "known" ? (
                <div className="flex items-center gap-4">
                    <div className="text-center">
                        <div className="text-3xl font-bold text-primary">
                            {pregnancy.gestationalWeeks}
                        </div>
                        <div className="text-xs text-muted-foreground">weeks</div>
                    </div>
                    <div className="text-center">
                        <div className="text-3xl font-bold">
                            {pregnancy.gestationalDays % 7}
                        </div>
                        <div className="text-xs text-muted-foreground">days</div>
                    </div>
                    <div className="min-w-0 flex-1">
                        <div className="h-2 overflow-hidden rounded-full bg-muted">
                            <div
                                className="h-full rounded-full bg-pink-500 transition-all"
                                style={{ width: `${pregnancy.progress}%` }}
                            />
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">
                            {pregnancy.daysRemaining} days remaining
                        </div>
                    </div>
                </div>
            ) : (
                <div className="space-y-1">
                    <div className="text-3xl font-bold text-muted-foreground">—</div>
                    <div className="text-sm text-muted-foreground">
                        Unavailable until embryo stage is set
                    </div>
                </div>
            )}
        </div>
    )
}

function DueDateDisplay({
    readOnly,
    pregnancy,
    hasManualDueDate,
    isDelivered,
    onEdit,
}: {
    readOnly: boolean
    pregnancy: PregnancyData | null
    hasManualDueDate: boolean
    isDelivered: boolean
    onEdit: () => void
}) {
    if (!pregnancy?.dueDate) {
        return (
            <Button unstyled
                type="button"
                className="-mx-1 rounded px-1 text-left text-sm text-muted-foreground hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                onClick={onEdit}
                disabled={readOnly}
                aria-label="Edit due date"
            >
                Select embryo stage to calculate
            </Button>
        )
    }

    return (
        <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-medium">
                    {format(pregnancy.dueDate, "MMM d, yyyy")}
                </span>
                <Badge
                    variant={hasManualDueDate ? "outline" : "secondary"}
                    className="cursor-pointer select-none text-xs"
                    render={
                        <Button unstyled
                            type="button"
                            disabled={readOnly}
                aria-label="Edit due date"
                            className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                        />
                    }
                    onClick={onEdit}
                    title="Edit due date"
                >
                    {hasManualDueDate ? "manual" : "calculated"}
                </Badge>
            </div>
            {!isDelivered && pregnancy.status === "unknown" && pregnancy.daysRemaining != null && (
                <div className="text-xs text-muted-foreground">
                    {pregnancy.daysRemaining} days remaining · based on manual due date
                </div>
            )}
        </div>
    )
}

function usePregnancyTracker(
    startDate: string | null | undefined,
    dueDateOverride: string | null | undefined,
    embryoStage: EmbryoStage | null | undefined
): PregnancyData | null {
    if (!startDate) return null

    const start = parseISO(startDate)
    if (!isValid(start)) return null

    const today = new Date()
    const embryoAgeDays = getEmbryoAgeDays(embryoStage)
    const daysSinceTransfer = differenceInDays(today, start)

    if (embryoAgeDays == null) {
        let dueDate: Date | null = null
        if (dueDateOverride) {
            const parsed = parseISO(dueDateOverride)
            if (isValid(parsed)) {
                dueDate = parsed
            }
        }

        return {
            status: "unknown",
            daysSinceTransfer,
            dueDate,
            daysRemaining: dueDate
                ? Math.max(0, differenceInDays(dueDate, today))
                : null,
        }
    }

    // IVF gestational age starts two weeks before fertilization and includes
    // the embryo's age on transfer day.
    const gestationalDays = daysSinceTransfer + 14 + embryoAgeDays

    // Clamp weeks to 0 minimum (don't show negative weeks)
    const gestationalWeeks = Math.max(0, Math.floor(gestationalDays / 7))

    // Always calculate what due date would be (for "Reset to calculated")
    const calculatedDueDate = addDays(start, 266 - embryoAgeDays)

    // Due date: use override if provided and valid, else use calculated
    let dueDate = calculatedDueDate
    if (dueDateOverride) {
        const parsed = parseISO(dueDateOverride)
        if (isValid(parsed)) {
            dueDate = parsed
        }
    }

    // Trimester calculation (only meaningful for non-negative days)
    let trimester: 'First' | 'Second' | 'Third'
    if (gestationalWeeks < 13) trimester = 'First'
    else if (gestationalWeeks < 27) trimester = 'Second'
    else trimester = 'Third'

    const daysRemaining = Math.max(0, differenceInDays(dueDate, today))

    // Clamp progress to 0-100 (prevent negative progress bar)
    const progress = Math.max(0, Math.min(100, (gestationalDays / 280) * 100))

    return {
        status: "known",
        daysSinceTransfer,
        gestationalDays,
        gestationalWeeks,
        dueDate,
        calculatedDueDate,
        trimester,
        daysRemaining,
        progress,
    }
}

const DELIVERY_BABY_ROWS: { field: DeliveryBabyField; label: string }[] = [
    { field: "name", label: "Name" },
    { field: "gender", label: "Gender" },
    { field: "weight", label: "Weight" },
    { field: "length", label: "Length" },
]

function DeliveryBabyBlock({
    ref,
    number,
    baby,
    readOnly,
    canRemove,
    onSaveField,
    onRemove,
}: {
    ref?: Ref<HTMLDivElement>
    number: number
    baby: DeliveryBaby
    readOnly: boolean
    canRemove: boolean
    onSaveField: (field: DeliveryBabyField, value: string) => Promise<void>
    onRemove: () => void
}) {
    const headingId = useId()

    return (
        <div ref={ref} role="group" aria-labelledby={headingId} className="space-y-3">
            <div className="flex items-center justify-between gap-2">
                <div id={headingId} className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                    Baby {number}
                </div>
                {canRemove && (
                    <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="size-6"
                        onClick={onRemove}
                        aria-label={`Remove baby ${number}`}
                    >
                        <XIcon className="size-3 text-muted-foreground" aria-hidden="true" />
                    </Button>
                )}
            </div>
            {DELIVERY_BABY_ROWS.map(({ field, label }) => (
                <div key={field} className="flex items-center gap-2">
                    <span className="text-sm text-muted-foreground w-28 shrink-0">{label}:</span>
                    <InlineEditField
                        readOnly={readOnly}
                        value={baby[field] ?? undefined}
                        onSave={(value) => onSaveField(field, value)}
                        label={`Baby ${number} ${label.toLowerCase()}`}
                    />
                </div>
            ))}
        </div>
    )
}

/**
 * One block for each delivered baby. With no stored babies one empty block is shown. "Add baby"
 * adds an empty block that is saved only once a field in it has a value; every save sends the
 * whole list.
 */
function DeliveryBabiesSection({
    readOnly,
    savedBabies,
    onUpdate,
}: {
    readOnly: boolean
    savedBabies: DeliveryBaby[]
    onUpdate: (data: Partial<SurrogateUpdatePayload>) => Promise<void>
}) {
    // The unsaved block belongs to the list length it was added to; it goes away when the list changes.
    const [pendingAfter, setPendingAfter] = useState<number | null>(null)
    const [removeIndex, setRemoveIndex] = useState<number | null>(null)
    const [isRemoveOpen, setIsRemoveOpen] = useState(false)
    const blockRefs = useRef<(HTMLDivElement | null)[]>([])
    const addButtonRef = useRef<HTMLButtonElement>(null)
    // Set by a confirmed removal: the dialog then sends focus to a remaining block, since its trigger is gone.
    const removedIndexRef = useRef<number | null>(null)

    const hasPendingBlock = !readOnly && pendingAfter === savedBabies.length
    const blocks =
        savedBabies.length === 0
            ? [EMPTY_DELIVERY_BABY]
            : hasPendingBlock
                ? [...savedBabies, EMPTY_DELIVERY_BABY]
                : savedBabies
    const canAdd =
        !readOnly && blocks.length < MAX_DELIVERY_BABIES && blocks.every(deliveryBabyHasValue)
    const canRemove = !readOnly && blocks.length > 1

    const saveField = async (index: number, field: DeliveryBabyField, value: string) => {
        const next = blocks.map((baby, i) => (i === index ? { ...baby, [field]: value } : baby))
        await onUpdate({ delivery_babies: normalizeDeliveryBabies(next) })
    }

    /** The first field control of a block: the edit button of its name. */
    const firstFieldControl = (index: number) =>
        blockRefs.current[index]?.querySelector<HTMLElement>(`[aria-label="Edit Baby ${index + 1} name"]`) ?? null

    const handleAdd = () => {
        const index = savedBabies.length
        flushSync(() => setPendingAfter(index))
        firstFieldControl(index)?.focus()
    }

    const handleRemove = (index: number) => {
        if (index >= savedBabies.length) {
            flushSync(() => setPendingAfter(null))
            const target = addButtonRef.current ?? firstFieldControl(index - 1)
            target?.focus()
            return
        }
        setRemoveIndex(index)
        setIsRemoveOpen(true)
    }

    return (
        <>
            {blocks.map((baby, index) => (
                <DeliveryBabyBlock
                    key={index}
                    ref={(element) => {
                        blockRefs.current[index] = element
                    }}
                    number={index + 1}
                    baby={baby}
                    readOnly={readOnly}
                    canRemove={canRemove}
                    onSaveField={(field, value) => saveField(index, field, value)}
                    onRemove={() => handleRemove(index)}
                />
            ))}
            {canAdd && (
                <Button
                    ref={addButtonRef}
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="-mx-2 w-fit"
                    onClick={handleAdd}
                >
                    <PlusIcon className="size-3.5" aria-hidden="true" />
                    Add baby
                </Button>
            )}
            <ConfirmDialog
                open={isRemoveOpen}
                onOpenChange={setIsRemoveOpen}
                title={`Remove baby ${(removeIndex ?? 0) + 1}?`}
                confirmLabel="Remove baby"
                onConfirm={async () => {
                    await onUpdate({
                        delivery_babies: normalizeDeliveryBabies(
                            savedBabies.filter((_, index) => index !== removeIndex)
                        ),
                    })
                    removedIndexRef.current = removeIndex
                    // The shorter list could otherwise match the length the unsaved block was added at.
                    setPendingAfter(null)
                }}
                finalFocus={() => {
                    const index = removedIndexRef.current
                    if (index === null) return true
                    removedIndexRef.current = null
                    // The block that took the removed one's place, else the one before it.
                    return firstFieldControl(index) ?? firstFieldControl(index - 1) ?? addButtonRef.current ?? true
                }}
            />
        </>
    )
}

interface PregnancyTrackerCardProps {
    readOnly?: boolean
    surrogateData: SurrogateRead
    onUpdate: (data: Partial<SurrogateUpdatePayload>) => Promise<void>
}

export function PregnancyTrackerCard({
    readOnly = false,
    surrogateData,
    onUpdate,
}: PregnancyTrackerCardProps) {
    const pregnancy = usePregnancyTracker(
        surrogateData.pregnancy_start_date,
        surrogateData.pregnancy_due_date,
        surrogateData.embryo_stage
    )

    const hasManualDueDate = !!surrogateData.pregnancy_due_date
    // After delivery the tracker stops counting: it shows the age at delivery instead.
    const isDelivered = !!surrogateData.actual_delivery_date
    const ageAtDelivery = getGestationalAgeAtDelivery(
        surrogateData.pregnancy_start_date,
        surrogateData.actual_delivery_date,
        surrogateData.embryo_stage,
        surrogateData.pregnancy_due_date
    )
    const [isEditingDueDate, setIsEditingDueDate] = useState(false)
    const [isEditingEmbryoStage, setIsEditingEmbryoStage] = useState(false)
    const [isSavingEmbryoStage, setIsSavingEmbryoStage] = useState(false)
    const [embryoStageError, setEmbryoStageError] = useState<string | null>(null)

    const handleEditDueDate = () => {
        setIsEditingDueDate(true)
    }

    const handleEditEmbryoStage = () => {
        setEmbryoStageError(null)
        setIsEditingEmbryoStage(true)
    }

    const handleEmbryoStageChange = async (value: string | null) => {
        const nextValue = (value || "unknown") as EmbryoStage
        if (nextValue === (surrogateData.embryo_stage ?? "unknown")) {
            setIsEditingEmbryoStage(false)
            return
        }

        setIsSavingEmbryoStage(true)
        setEmbryoStageError(null)
        const result = await onUpdate({ embryo_stage: nextValue }).then(() => ({
            status: "success" as const,
        })).catch((err: unknown) => ({
            status: "error" as const,
            error: err instanceof Error ? err.message : "Failed to save embryo stage",
        }))

        if (result.status === "success") {
            setIsEditingEmbryoStage(false)
        } else {
            setEmbryoStageError(result.error)
        }
        setIsSavingEmbryoStage(false)
    }

    const embryoStageLabel = formatEmbryoStage(surrogateData.embryo_stage)
    const embryoStageIsPlaceholder = !surrogateData.embryo_stage || surrogateData.embryo_stage === "unknown"

    return (
        <Card className="gap-4 py-4">
            <CardHeader className="px-4 pb-2">
                <CardTitle className="text-base flex items-center gap-2">
                    <HeartPulseIcon className="size-4 text-pink-500" />
                    Pregnancy Tracker
                </CardTitle>
            </CardHeader>
            <CardContent className="px-4 space-y-3">
                {isDelivered
                    ? ageAtDelivery && <DeliverySummary age={ageAtDelivery} />
                    : pregnancy && <PregnancySummary pregnancy={pregnancy} />}

                {/* Future date warning */}
                {pregnancy && pregnancy.daysSinceTransfer < 0 && (
                    <div className="text-sm text-amber-600 bg-amber-50 dark:bg-amber-950/20 p-2 rounded">
                        Transferred date is in the future ({Math.abs(pregnancy.daysSinceTransfer)} days from now)
                    </div>
                )}

                {/* Date inputs */}
                <div className="space-y-3 pt-2 border-t">
                    <div className="flex items-center gap-2">
                        <span className="text-sm text-muted-foreground w-28 shrink-0">Embryo Stage:</span>
                        {isEditingEmbryoStage && !readOnly ? (
                            <div className="flex min-w-0 flex-col gap-1">
                                <div className="flex items-center gap-1">
                                    <Select
                                        value={surrogateData.embryo_stage ?? "unknown"}
                                        onValueChange={(value) => void handleEmbryoStageChange(value)}
                                        disabled={readOnly || isSavingEmbryoStage}
                                    >
                                        <SelectTrigger
                                            aria-label="Embryo Stage"
                                            size="sm"
                                            className="h-8 w-48 rounded-md px-2.5 text-sm"
                                        >
                                            <SelectValue>
                                                {(value: string | null) =>
                                                    formatEmbryoStage(value as EmbryoStage | null)
                                                }
                                            </SelectValue>
                                        </SelectTrigger>
                                        <SelectContent className="w-48 min-w-48 rounded-md border border-border shadow-lg">
                                            <SelectGroup>
                                                {EMBRYO_STAGE_OPTIONS.map((option) => (
                                                    <SelectItem key={option.value} value={option.value}>
                                                        {option.label}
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
                                        onClick={() => {
                                            setEmbryoStageError(null)
                                            setIsEditingEmbryoStage(false)
                                        }}
                                        disabled={readOnly || isSavingEmbryoStage}
                                        aria-label="Cancel Embryo Stage"
                                    >
                                        {isSavingEmbryoStage ? (
                                            <Loader2Icon className="size-3 animate-spin" aria-hidden="true" />
                                        ) : (
                                            <XIcon className="size-3 text-destructive" aria-hidden="true" />
                                        )}
                                    </Button>
                                </div>
                                {embryoStageError && (
                                    <p className="text-xs text-destructive">{embryoStageError}</p>
                                )}
                            </div>
                        ) : (
                            <Button unstyled
                                type="button"
                                className="group -mx-1 flex w-fit cursor-pointer appearance-none items-center gap-1 rounded border-0 bg-transparent px-1 text-left text-inherit transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                                disabled={readOnly}
                                onClick={handleEditEmbryoStage}
                                aria-label="Edit Embryo Stage"
                            >
                                <span className={embryoStageIsPlaceholder ? "text-sm text-muted-foreground" : "text-sm font-medium"}>
                                    {embryoStageLabel}
                                </span>
                                <PencilIcon
                                    className="size-3 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                                    aria-hidden="true"
                                />
                            </Button>
                        )}
                    </div>

                    {/* Transferred Date */}
                    <div className="flex items-start gap-2">
                        <span className="text-sm text-muted-foreground w-28 shrink-0">Transferred Date:</span>
                        <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                            <InlineDateField
                                disabled={readOnly}
                                value={surrogateData.pregnancy_start_date}
                                onSave={async (v) => {
                                    await onUpdate({ pregnancy_start_date: v })
                                }}
                                label="Transferred date"
                            />
                            {!isDelivered && pregnancy && pregnancy.daysSinceTransfer >= 0 && (
                                <span className="text-xs text-muted-foreground">
                                    {formatPostTransferDuration(pregnancy.daysSinceTransfer)}
                                </span>
                            )}
                        </div>
                    </div>

                    {/* Due Date with inline editor (only show if start date is set) */}
                    {surrogateData.pregnancy_start_date && (
                        <div className="flex items-start gap-2">
                            <span className="text-sm text-muted-foreground w-28 shrink-0">Due Date:</span>

                            {isEditingDueDate && !readOnly ? (
                                <InlineDateField
                                    disabled={readOnly}
                                    value={surrogateData.pregnancy_due_date || (pregnancy?.status === "known" ? format(pregnancy.calculatedDueDate, "yyyy-MM-dd") : "")}
                                    onSave={async (v) => {
                                        await onUpdate({ pregnancy_due_date: v })
                                        setIsEditingDueDate(false)
                                    }}
                                    label="Pregnancy due date"
                                />
                            ) : (
                                <DueDateDisplay
                                    readOnly={readOnly}
                                    pregnancy={pregnancy}
                                    hasManualDueDate={hasManualDueDate}
                                    isDelivered={isDelivered}
                                    onEdit={handleEditDueDate}
                                />
                            )}
                        </div>
                    )}

                    {/* Actual Delivery Date - shown once pregnancy tracking has started */}
                    {surrogateData.pregnancy_start_date && (
                        <div className="flex items-center gap-2">
                            <span className="text-sm text-muted-foreground w-28 shrink-0">Actual Delivery Date:</span>
                            <InlineDateField
                                disabled={readOnly}
                                value={surrogateData.actual_delivery_date}
                                onSave={async (v) => {
                                    await onUpdate({ actual_delivery_date: v })
                                }}
                                label="Actual delivery date"
                            />
                            {surrogateData.actual_delivery_date && (
                                <Badge variant="default" className="text-xs bg-green-500/10 text-green-600 border-green-500/20">
                                    Delivered
                                </Badge>
                            )}
                        </div>
                    )}

                    {surrogateData.actual_delivery_date && (
                        <DeliveryBabiesSection
                            readOnly={readOnly}
                            savedBabies={surrogateData.delivery_babies ?? []}
                            onUpdate={onUpdate}
                        />
                    )}
                </div>

                {/* Trimester Badge */}
                {!isDelivered && pregnancy && pregnancy.daysSinceTransfer >= 0 && pregnancy.status === "known" && (
                    <Badge variant="secondary" className="mt-2">
                        {pregnancy.trimester} Trimester
                    </Badge>
                )}

                {/* Empty state */}
                {!pregnancy && !surrogateData.pregnancy_start_date && (
                    <p className="text-sm text-muted-foreground text-center py-2">
                        Set a start date to track pregnancy progress
                    </p>
                )}
            </CardContent>
        </Card>
    )
}
