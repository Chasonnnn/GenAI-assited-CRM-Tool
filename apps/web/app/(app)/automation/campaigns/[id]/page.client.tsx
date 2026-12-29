"use client"

import { useReducer, useRef, useState, type RefObject } from "react"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import Link from "@/components/app-link"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from "@/components/ui/table"
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { ConfirmDialog } from "@/components/ui/confirm-dialog"
import { DateTimePicker } from "@/components/ui/date-time-picker"
import { Spinner } from "@/components/ui/spinner"
import { EmptyState } from "@/components/empty-state"
import { LoadErrorState, QueryErrorState } from "@/components/error-state"
import {
    CampaignAudienceFields,
    campaignStageOptions,
} from "@/components/campaigns/campaign-audience-fields"
import {
    Dialog,
    DialogBody,
    DialogContent,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog"
import {
    ArrowLeftIcon,
    UsersIcon,
    SendIcon,
    CheckCircle2Icon,
    MousePointerClickIcon,
    CopyIcon,
    TrashIcon,
    Loader2Icon,
    ChevronDownIcon,
    ChevronUpIcon,
    MailIcon,
    RefreshCcwIcon,
    PencilIcon,
    MessageSquareTextIcon,
    MoreHorizontalIcon,
    ShieldAlertIcon,
} from "lucide-react"
import { format } from "date-fns"
import { toast } from "@/components/ui/toast"
import { parseDateInput } from "@/lib/utils/date"
import {
    useCampaign,
    useCampaignForEdit,
    useCampaignRuns,
    useCampaignPreview,
    useRunRecipients,
    useDeleteCampaign,
    useDuplicateCampaign,
    usePublishCampaign,
    useCancelCampaign,
    useSendCampaign,
    useUpdateCampaign,
    useRetryFailedCampaignRun,
} from "@/lib/hooks/use-campaigns"
import { useEmailTemplate, useEmailTemplates } from "@/lib/hooks/use-email-templates"
import type {
    Campaign,
    CampaignRecipient,
    CampaignRecipientType,
    CampaignRun,
    CampaignUpdate,
    FilterCriteria,
} from "@/lib/api/campaigns"
import type { EmailTemplate, EmailTemplateListItem } from "@/lib/api/email-templates"
import { listMessagingTemplates, type MessagingTemplateVersion } from "@/lib/api/twilio"
import { useIntendedParentStatuses } from "@/lib/hooks/use-metadata"
import { useQuery } from "@tanstack/react-query"
import { getDefaultPipeline } from "@/lib/api/pipelines"
import { RecipientPreviewCard } from "@/components/recipient-preview-card"
import { US_STATES } from "@/lib/constants/us-states"
import { getIntendedParentStageOptions } from "@/lib/intended-parent-stage-utils"
import {
    getCampaignPipelineEntityType,
    getCampaignRecipientHref,
    getCampaignRecipientLabel,
    getCampaignSendConfirmTitle,
    isCampaignRecipientType,
    isDonorCampaignRecipientType,
} from "@/lib/campaign-recipient"

// Status styles
const statusStyles: Record<string, { variant: "default" | "secondary" | "destructive" | "outline"; className?: string }> = {
    draft: { variant: "secondary" },
    scheduled: { variant: "outline", className: "border-blue-500 text-blue-600" },
    sending: { variant: "outline", className: "border-yellow-500 text-yellow-600 animate-pulse" },
    completed: { variant: "default", className: "bg-green-500" },
    sent: { variant: "default", className: "bg-green-500" },
    failed: { variant: "destructive" },
    cancelled: { variant: "secondary" },
    pending: { variant: "secondary" },
    delivered: { variant: "default", className: "bg-green-500" },
    skipped: { variant: "outline" },
}

const statusLabels: Record<string, string> = {
    draft: "Draft",
    scheduled: "Scheduled",
    sending: "Sending",
    completed: "Sent",
    sent: "Sent",
    failed: "Failed",
    cancelled: "Cancelled",
    pending: "Pending",
    delivered: "Delivered",
    skipped: "Skipped",
}

const toLocalDateTimeInput = (date: Date) => {
    const pad = (value: number) => String(value).padStart(2, "0")
    const year = date.getFullYear()
    const month = pad(date.getMonth() + 1)
    const day = pad(date.getDate())
    const hours = pad(date.getHours())
    const minutes = pad(date.getMinutes())
    return `${year}-${month}-${day}T${hours}:${minutes}`
}

function toSelectedStringSet(values: readonly unknown[]): Set<string> {
    const selected = new Set<string>()
    for (const value of values) {
        if (typeof value !== "string") continue
        const trimmed = value.trim()
        if (trimmed) {
            selected.add(trimmed)
        }
    }
    return selected
}

function getSelectedLabels<T extends { label: string }>(
    options: readonly T[],
    selectedValues: ReadonlySet<string>,
    getValue: (option: T) => string,
): string[] {
    return options.flatMap((option) => (
        selectedValues.has(getValue(option)) ? [option.label] : []
    ))
}

type CampaignEditRecipientType = CampaignRecipientType

type CampaignEditAudience = {
    recipientType: CampaignEditRecipientType
    stages: string[]
    states: string[]
}

type CampaignEditDraftState = {
    name: string
    description: string
    templateId: string
    recipientType: CampaignEditRecipientType
    stages: string[]
    /** The saved intended parent filter, until the user clears it. */
    savedStages: string[]
    /** Slugs of an older intended parent filter that select no current status. */
    unresolvedStageSlugs: string[]
    states: string[]
    /**
     * The audience as the dialog opened. A save sends the audience only when it differs.
     * Null after Clear on the stage filter, which always counts as a change.
     */
    openedAudience: CampaignEditAudience | null
    includeUnsubscribed: boolean
    /** As the dialog opened. A save sends the option only when it differs. */
    openedIncludeUnsubscribed: boolean
    scheduledAt: string
}

type CampaignEditDraftAction =
    | { type: "changeName"; value: string }
    | { type: "changeDescription"; value: string }
    | { type: "changeTemplate"; value: string }
    | { type: "changeRecipientType"; value: CampaignEditRecipientType }
    | { type: "setStages"; value: string[]; available: string[]; cleared: boolean }
    | { type: "setStates"; value: string[] }
    | { type: "toggleIncludeUnsubscribed"; value: boolean }
    | { type: "changeScheduledAt"; value: string }

const REMOVED_STATUS_MESSAGE =
    "The saved status filter matches no current status. Clear it or select a status."
const MIXED_STATUS_MESSAGE =
    "This filter includes a removed status. Clear it and select the statuses again."

/** Slugs of an older intended parent filter. Only the API can tell which statuses they select. */
function getSavedStageSlugs(campaign: Campaign): string[] {
    return campaign.recipient_type === "intended_parent" ? campaign.filter_criteria?.stage_slugs ?? [] : []
}

function getSelectedStageIds(campaign: Campaign): string[] {
    if (getSavedStageSlugs(campaign).length > 0) return campaign.selected_stage_ids ?? []
    const stageIds = campaign.filter_criteria?.stage_ids
    return Array.isArray(stageIds) ? stageIds : []
}

function getUnresolvedStageSlugs(campaign: Campaign): string[] {
    const unresolved = campaign.unresolved_stage_slugs
    if (unresolved && (unresolved.length > 0 || getSelectedStageIds(campaign).length > 0)) return unresolved
    // The API did not resolve the slugs, or no status matches both the saved slugs and ids.
    return getSavedStageSlugs(campaign)
}

function createCampaignEditDraft(campaign: Campaign): CampaignEditDraftState {
    const criteria = campaign.filter_criteria || {}
    const unresolvedStageSlugs = getUnresolvedStageSlugs(campaign)
    // Unresolved slugs count as selected, so the filter is visible and Clear removes it.
    const stages = [...getSelectedStageIds(campaign), ...unresolvedStageSlugs]
    const states = Array.isArray(criteria.states) ? criteria.states : []
    const recipientType = isCampaignRecipientType(campaign.recipient_type)
        ? campaign.recipient_type
        : "case"

    return {
        name: campaign.name,
        description: campaign.description ?? "",
        templateId:
            campaign.channel === "messaging"
                ? campaign.message_template_version_id ?? ""
                : campaign.email_template_id ?? "",
        recipientType,
        stages,
        savedStages: recipientType === "intended_parent" ? stages : [],
        unresolvedStageSlugs,
        states,
        openedAudience: { recipientType, stages, states },
        includeUnsubscribed: !!campaign.include_unsubscribed,
        openedIncludeUnsubscribed: !!campaign.include_unsubscribed,
        scheduledAt: campaign.scheduled_at
            ? toLocalDateTimeInput(new Date(campaign.scheduled_at))
            : "",
    }
}

function campaignEditDraftReducer(
    state: CampaignEditDraftState,
    action: CampaignEditDraftAction,
): CampaignEditDraftState {
    switch (action.type) {
        case "changeName":
            return { ...state, name: action.value }
        case "changeDescription":
            return { ...state, description: action.value }
        case "changeTemplate":
            return { ...state, templateId: action.value }
        case "changeRecipientType":
            return {
                ...state,
                recipientType: action.value,
                stages: action.value === "intended_parent" ? state.savedStages : [],
            }
        case "setStages": {
            if (state.recipientType !== "intended_parent") {
                return {
                    ...state,
                    stages: action.value,
                    openedAudience: action.cleared ? null : state.openedAudience,
                }
            }
            if (action.cleared) return { ...state, stages: [], savedStages: [], openedAudience: null }
            // Only a newly ticked status replaces the removed ones. When the last status is
            // unticked, the saved removed ones come back, so the filter does not become empty.
            const isAvailable = (stage: string) => action.available.includes(stage)
            const ticked = action.value.some((stage) => !state.stages.includes(stage))
            const stages = ticked
                ? action.value.filter(isAvailable)
                : state.stages.filter((stage) => !isAvailable(stage) || action.value.includes(stage))
            return {
                ...state,
                stages: stages.length > 0 ? stages : state.savedStages.filter((stage) => !isAvailable(stage)),
            }
        }
        case "setStates":
            return { ...state, states: action.value }
        case "toggleIncludeUnsubscribed":
            return { ...state, includeUnsubscribed: action.value }
        case "changeScheduledAt":
            return { ...state, scheduledAt: action.value }
        default:
            return state
    }
}

function hasSameItems(left: string[], right: string[]): boolean {
    return left.every((item) => right.includes(item)) && right.every((item) => left.includes(item))
}

function isAudienceChanged({ openedAudience, recipientType, stages, states }: CampaignEditDraftState): boolean {
    return (
        openedAudience === null ||
        recipientType !== openedAudience.recipientType ||
        !hasSameItems(stages, openedAudience.stages) ||
        !hasSameItems(states, openedAudience.states)
    )
}

function getDraftStageIds(editDraft: CampaignEditDraftState): string[] {
    return editDraft.stages.filter((stage) => !editDraft.unresolvedStageSlugs.includes(stage))
}

function buildCampaignEditFilterCriteria(editDraft: CampaignEditDraftState): FilterCriteria {
    const stageIds = getDraftStageIds(editDraft)
    return {
        ...(stageIds.length > 0 ? { stage_ids: stageIds } : {}),
        ...(editDraft.states.length > 0 ? { states: editDraft.states } : {}),
    }
}

function createCampaignDetailHandlers({
    campaignId,
    latestRun,
    deleteCampaign,
    duplicateCampaign,
    cancelCampaign,
    sendCampaign,
    retryFailed,
    push,
}: {
    campaignId: string
    latestRun: CampaignRun | undefined
    deleteCampaign: ReturnType<typeof useDeleteCampaign>
    duplicateCampaign: ReturnType<typeof useDuplicateCampaign>
    cancelCampaign: ReturnType<typeof useCancelCampaign>
    sendCampaign: ReturnType<typeof useSendCampaign>
    retryFailed: ReturnType<typeof useRetryFailedCampaignRun>
    push: ReturnType<typeof useRouter>["push"]
}) {
    // Delete, stop, send and retry run inside ConfirmDialog, which shows failures inline,
    // so those handlers let errors propagate.
    return {
        handleDelete: async () => {
            await deleteCampaign.mutateAsync(campaignId)
            toast.success("Campaign deleted")
            push("/automation/campaigns")
        },
        handleDuplicate: async () => {
            try {
                const newCampaign = await duplicateCampaign.mutateAsync(campaignId)
                toast.success("Campaign duplicated")
                push(`/automation/campaigns/${newCampaign.id}`)
            } catch {
                toast.error("Failed to duplicate campaign")
            }
        },
        handleRetryFailed: async () => {
            if (!latestRun) {
                return
            }
            const result = await retryFailed.mutateAsync({
                campaignId,
                runId: latestRun.id,
            })
            toast.success(result.message)
        },
        handleCancel: async () => {
            await cancelCampaign.mutateAsync(campaignId)
            toast.success("Campaign stopped")
        },
        handleSendNow: async () => {
            await sendCampaign.mutateAsync({ id: campaignId, sendNow: true })
            toast.success("Campaign queued for sending")
        },
    }
}

function CampaignDetailHeader({
    campaign,
    canEdit,
    cancelPending,
    onEdit,
    onSendNow,
    onCancel,
    onDuplicate,
    onDelete,
    onPublish,
    publishPending,
}: {
    campaign: Campaign
    /** The API's can_edit for this campaign, limited to draft and scheduled campaigns. */
    canEdit: boolean
    cancelPending: boolean
    onEdit: () => void
    onSendNow: () => void
    onCancel: () => void
    onDuplicate: () => void
    onDelete: () => void
    onPublish: () => void
    publishPending: boolean
}) {
    // Per-campaign flags from the API decide every action (policy v1 derives them from
    // manage_email_templates; v2 from the campaign permissions and scope).
    const canEditCampaign = campaign.can_edit === true
    const canSendCampaign = campaign.can_send === true
    const canPublishCampaign = campaign.can_publish === true
    const hasActions = canEditCampaign || canSendCampaign || canPublishCampaign
    return (
        <div className="border-b bg-card">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 p-6">
                <div className="flex min-w-0 items-center gap-4">
                    <Button
                        variant="ghost"
                        size="icon-sm"
                        aria-label="Back to campaigns"
                        render={<Link href="/automation/campaigns" />}
                    >
                        <ArrowLeftIcon className="size-4" />
                    </Button>
                    <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                            <h1 className="min-w-0 break-words text-2xl font-semibold">{campaign.name}</h1>
                            <Badge variant="outline">{campaign.scope === "personal" ? "Personal" : "Organization"}</Badge>
                            <Badge
                                variant={statusStyles[campaign.status]?.variant || "secondary"}
                                className={statusStyles[campaign.status]?.className}
                            >
                                {statusLabels[campaign.status] || campaign.status}
                            </Badge>
                        </div>
                        {campaign.description && (
                            <p className="text-sm text-muted-foreground mt-1">
                                {campaign.description}
                            </p>
                        )}
                    </div>
                </div>
                {hasActions ? (
                    <div className="ml-auto flex flex-wrap items-center justify-end gap-2">
                        {canEditCampaign ? (
                            <Button
                                variant="outline"
                                onClick={onEdit}
                                disabled={!canEdit}
                            >
                                <PencilIcon className="size-4" />
                                Edit
                            </Button>
                        ) : null}
                        {canSendCampaign && campaign.status === "draft" && (
                            <Button onClick={onSendNow}>
                                <SendIcon className="size-4" />
                                Send Now
                            </Button>
                        )}
                        {canSendCampaign && (campaign.status === "scheduled" || campaign.status === "sending") && (
                            <Button
                                variant="destructive"
                                onClick={onCancel}
                                disabled={cancelPending}
                            >
                                Stop
                            </Button>
                        )}
                        {canPublishCampaign ? (
                            <Button variant="outline" disabled={publishPending} onClick={onPublish}>
                                Publish to organization
                            </Button>
                        ) : null}
                        {canEditCampaign ? (
                            <DropdownMenu>
                                <DropdownMenuTrigger
                                    render={
                                        <Button
                                            variant="outline"
                                            size="icon"
                                            aria-label="More campaign actions"
                                        >
                                            <MoreHorizontalIcon className="size-4" aria-hidden="true" />
                                        </Button>
                                    }
                                />
                                <DropdownMenuContent align="end">
                                    <DropdownMenuItem onClick={onDuplicate}>
                                        <CopyIcon className="size-4" aria-hidden="true" />
                                        Duplicate
                                    </DropdownMenuItem>
                                    {campaign.status === "draft" ? (
                                        <>
                                            <DropdownMenuSeparator />
                                            <DropdownMenuItem variant="destructive" onClick={onDelete}>
                                                <TrashIcon className="size-4" aria-hidden="true" />
                                                Delete
                                            </DropdownMenuItem>
                                        </>
                                    ) : null}
                                </DropdownMenuContent>
                            </DropdownMenu>
                        ) : null}
                    </div>
                ) : null}
            </div>
        </div>
    )
}

function CampaignStatsGrid({
    campaign,
    totalRecipients,
    sentPercent,
    openedCount,
    openPercent,
    clickedCount,
    clickPercent,
}: {
    campaign: Campaign
    totalRecipients: number
    sentPercent: number
    openedCount: number
    openPercent: number
    clickedCount: number
    clickPercent: number
}) {
    return (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card>
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                        <UsersIcon className="size-4" />
                        Total Recipients
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="text-2xl font-bold">{totalRecipients}</div>
                </CardContent>
            </Card>

            <Card>
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                        <SendIcon className="size-4" />
                        Sent
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="text-2xl font-bold">{campaign.sent_count}</div>
                    <p className="text-sm text-muted-foreground">{sentPercent}% of total</p>
                    {campaign.failed_count > 0 && (
                        <p className="text-xs text-muted-foreground">
                            Failed: {campaign.failed_count}
                        </p>
                    )}
                </CardContent>
            </Card>

            {campaign.channel === "messaging" ? (
                <>
                    <Card>
                        <CardHeader className="pb-2">
                            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                                <CheckCircle2Icon className="size-4 text-green-500" />
                                Delivered
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold text-green-600">
                                {campaign.delivered_count}
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="pb-2">
                            <CardTitle className="text-sm font-medium text-muted-foreground">
                                Failed
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold text-destructive">
                                {campaign.failed_count}
                            </div>
                        </CardContent>
                    </Card>
                </>
            ) : (
                <>
                    <Card>
                        <CardHeader className="pb-2">
                            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                                <CheckCircle2Icon className="size-4 text-green-500" />
                                Opened
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold text-green-600">{openedCount}</div>
                            <p className="text-sm text-muted-foreground">{openPercent}% of sent</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="pb-2">
                            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                                <MousePointerClickIcon className="size-4 text-blue-500" />
                                Clicked
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold text-blue-600">{clickedCount}</div>
                            <p className="text-sm text-muted-foreground">{clickPercent}% of sent</p>
                        </CardContent>
                    </Card>
                </>
            )}
        </div>
    )
}

function CampaignFilterSummaryCard({
    campaign,
    filterCriteria,
    stageLabelsForFilter,
    stateLabelsForFilter,
    createdAfter,
    createdBefore,
}: {
    campaign: Campaign
    filterCriteria: FilterCriteria
    stageLabelsForFilter: string[]
    stateLabelsForFilter: string[]
    createdAfter: Date | null
    createdBefore: Date | null
}) {
    return (
        <Card>
            <CardHeader>
                <CardTitle>Recipient Filters</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
                {/* One label style and one value style (text-sm) for every filter. */}
                <dl className="grid gap-4 md:grid-cols-2">
                    <div className="space-y-1">
                        <dt className="text-xs text-muted-foreground">Recipient Type</dt>
                        <dd className="text-sm">
                            {getCampaignRecipientLabel(campaign.recipient_type)}
                        </dd>
                    </div>
                    <div className="space-y-1">
                        <dt className="text-xs text-muted-foreground">
                            {campaign.recipient_type === "intended_parent" ? "Statuses" : "Stages"}
                        </dt>
                        <dd className="text-sm">
                            {stageLabelsForFilter.length > 0 ? (
                                <span className="flex flex-wrap gap-2">
                                    {stageLabelsForFilter.map((label) => (
                                        <Badge key={label} variant="secondary" className="text-xs">
                                            {label}
                                        </Badge>
                                    ))}
                                </span>
                            ) : (
                                "All"
                            )}
                        </dd>
                    </div>
                    <div className="space-y-1">
                        <dt className="text-xs text-muted-foreground">States</dt>
                        <dd className="text-sm">
                            {stateLabelsForFilter.length > 0 ? (
                                <span className="flex flex-wrap gap-2">
                                    {stateLabelsForFilter.map((label) => (
                                        <Badge key={label} variant="secondary" className="text-xs">
                                            {label}
                                        </Badge>
                                    ))}
                                </span>
                            ) : (
                                "All"
                            )}
                        </dd>
                    </div>
                    <div className="space-y-1">
                        <dt className="text-xs text-muted-foreground">Created Range</dt>
                        <dd className="text-sm">
                            {(createdAfter || createdBefore) ? (
                                <>
                                    {createdAfter ? format(createdAfter, "MMM d, yyyy") : "Anytime"}{" "}
                                    →{" "}
                                    {createdBefore ? format(createdBefore, "MMM d, yyyy") : "Now"}
                                </>
                            ) : (
                                "Anytime"
                            )}
                        </dd>
                    </div>
                    {campaign.channel === "email" && (
                        <div className="space-y-1">
                            <dt className="text-xs text-muted-foreground">Unsubscribed Recipients</dt>
                            <dd className="text-sm">
                                {campaign.include_unsubscribed ? "Included" : "Excluded"}
                            </dd>
                        </div>
                    )}
                </dl>
                {(filterCriteria.source ||
                    (filterCriteria.is_priority &&
                        !isDonorCampaignRecipientType(campaign.recipient_type))) && (
                    <div className="flex flex-wrap gap-2">
                        {filterCriteria.source && (
                            <Badge variant="outline" className="text-xs">
                                Source: {filterCriteria.source}
                            </Badge>
                        )}
                        {filterCriteria.is_priority &&
                            !isDonorCampaignRecipientType(campaign.recipient_type) && (
                            <Badge variant="outline" className="text-xs">
                                Priority only
                            </Badge>
                        )}
                    </div>
                )}
            </CardContent>
        </Card>
    )
}

function CampaignTemplatePreviewCard({
    template,
    channel,
    open,
    onOpenChange,
}: {
    template: Pick<EmailTemplate, "subject" | "body"> | MessagingTemplateVersion | null | undefined
    channel: Campaign["channel"]
    open: boolean
    onOpenChange: (open: boolean) => void
}) {
    return (
        <Collapsible open={open} onOpenChange={onOpenChange}>
            <Card>
                <CollapsibleTrigger
                    className="w-full"
                    onClick={() => onOpenChange(!open)}
                >
                    <CardHeader className="cursor-pointer hover:bg-muted/50 transition-colors">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                {channel === "messaging" ? (
                                    <MessageSquareTextIcon className="size-4 text-muted-foreground" />
                                ) : (
                                    <MailIcon className="size-4 text-muted-foreground" />
                                )}
                                <CardTitle className="text-base">
                                    {channel === "messaging" ? "Messaging Template" : "Email Template"}
                                </CardTitle>
                            </div>
                            {open ? (
                                <ChevronUpIcon className="size-4 text-muted-foreground" />
                            ) : (
                                <ChevronDownIcon className="size-4 text-muted-foreground" />
                            )}
                        </div>
                    </CardHeader>
                </CollapsibleTrigger>
                <CollapsibleContent>
                    <CardContent className="pt-0 space-y-4">
                        {template ? (
                            <>
                                {"subject" in template && (
                                    <div className="bg-muted/50 rounded-lg p-4">
                                        <p className="text-sm text-muted-foreground mb-1">Subject</p>
                                        <p className="font-medium">{template.subject}</p>
                                    </div>
                                )}
                                <div className="bg-muted/50 rounded-lg p-4">
                                    <p className="text-sm text-muted-foreground mb-1">Body</p>
                                    <p className="whitespace-pre-wrap text-sm">{template.body}</p>
                                </div>
                            </>
                        ) : (
                            <p className="text-muted-foreground text-sm">Template not found</p>
                        )}
                    </CardContent>
                </CollapsibleContent>
            </Card>
        </Collapsible>
    )
}

function CampaignRecipientsCard({
    channel,
    latestRun,
    recipients,
    recipientFilter,
    retryPending,
    canSend,
    onRecipientFilterChange,
    onRetryFailed,
}: {
    channel: Campaign["channel"]
    latestRun: CampaignRun | undefined
    recipients: CampaignRecipient[] | undefined
    recipientFilter: string
    retryPending: boolean
    canSend: boolean
    onRecipientFilterChange: (value: string) => void
    onRetryFailed: () => void
}) {
    return (
        <Card>
            <CardHeader>
                <div className="flex items-center justify-between gap-3">
                    <div>
                        <CardTitle>Recipients</CardTitle>
                        {latestRun ? (
                            <CardDescription>
                                {`Last run: ${format(parseDateInput(latestRun.started_at), "MMM d, yyyy 'at' h:mm a")}`}
                            </CardDescription>
                        ) : null}
                    </div>
                    {latestRun && latestRun.failed_count > 0 && (
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={onRetryFailed}
                            disabled={retryPending || !canSend}
                        >
                            {retryPending ? (
                                <Loader2Icon className="size-4 animate-spin" />
                            ) : (
                                <RefreshCcwIcon className="size-4" />
                            )}
                            Retry failed
                        </Button>
                    )}
                </div>
            </CardHeader>
            <CardContent>
                {latestRun && (
                    <Tabs
                        value={recipientFilter}
                        onValueChange={onRecipientFilterChange}
                        className="mb-4"
                    >
                        <TabsList>
                            <TabsTrigger value="all">All</TabsTrigger>
                            <TabsTrigger value="failed">
                                Failed{latestRun.failed_count ? ` (${latestRun.failed_count})` : ""}
                            </TabsTrigger>
                        </TabsList>
                    </Tabs>
                )}
                {recipients && recipients.length > 0 ? (
                    <Table>
                        <TableHeader>
                            <TableRow>
                                <TableHead>Name</TableHead>
                                <TableHead>{channel === "messaging" ? "Phone" : "Email"}</TableHead>
                                <TableHead>Status</TableHead>
                                <TableHead>Sent At</TableHead>
                            </TableRow>
                        </TableHeader>
                        <TableBody>
                            {recipients.map((recipient) => {
                                const recipientHref = getCampaignRecipientHref(
                                    recipient.entity_type,
                                    recipient.entity_id,
                                )
                                return (
                                    <TableRow key={recipient.id}>
                                        <TableCell className="font-medium">
                                            {recipientHref ? (
                                                <Link
                                                    href={recipientHref}
                                                    className="text-primary hover:underline"
                                                >
                                                    {recipient.recipient_name || "-"}
                                                </Link>
                                            ) : (
                                                recipient.recipient_name || "-"
                                            )}
                                        </TableCell>
                                        <TableCell className="text-muted-foreground">
                                            {channel === "messaging"
                                                ? recipient.recipient_phone_last4
                                                    ? `••• ••• ${recipient.recipient_phone_last4}`
                                                    : "-"
                                                : recipient.recipient_email ?? "-"}
                                        </TableCell>
                                        <TableCell>
                                            <Badge
                                                variant={statusStyles[recipient.status]?.variant || "secondary"}
                                                className={statusStyles[recipient.status]?.className}
                                            >
                                                {statusLabels[recipient.status] || recipient.status}
                                            </Badge>
                                        </TableCell>
                                        <TableCell className="text-muted-foreground text-sm">
                                            {recipient.sent_at
                                                ? format(parseDateInput(recipient.sent_at), "MMM d, yyyy h:mm a")
                                                : "-"}
                                        </TableCell>
                                    </TableRow>
                                )
                            })}
                        </TableBody>
                    </Table>
                ) : (
                    <EmptyState
                        icon={UsersIcon}
                        title={latestRun ? "No recipients in this run" : "Not sent yet"}
                        className="py-8"
                    />
                )}
            </CardContent>
        </Card>
    )
}

function usePromotionalMessagingTemplates(enabled: boolean) {
    return useQuery({
        queryKey: ["messaging-templates", "promotional", "published"],
        queryFn: () => listMessagingTemplates({ purpose: "promotional", status: "published" }),
        enabled,
    })
}

/** Mounts for one opening. The campaign that it loads is the only source of the form. */
function CampaignEditDialog({
    campaignId,
    open,
    onClose,
}: {
    campaignId: string
    open: boolean
    onClose: () => void
}) {
    const campaignQuery = useCampaignForEdit(campaignId, open)
    const updateCampaign = useUpdateCampaign()
    const popupRef = useRef<HTMLDivElement>(null)
    const saveButtonRef = useRef<HTMLButtonElement>(null)

    return (
        <Dialog
            open={open}
            onOpenChange={() => {
                if (updateCampaign.isPending) {
                    // The dialog stays open until the save ends. A click outside takes the focus away.
                    saveButtonRef.current?.focus()
                    return
                }
                onClose()
            }}
        >
            {/* The content changes after the load, so the dialog itself takes the focus. */}
            <DialogContent ref={popupRef} initialFocus={popupRef} layout="sectioned" size="2xl">
                <DialogHeader>
                    <DialogTitle>Edit Campaign</DialogTitle>
                </DialogHeader>

                {campaignQuery.data ? (
                    <CampaignEditForm
                        loadedCampaign={campaignQuery.data}
                        updateCampaign={updateCampaign}
                        saveButtonRef={saveButtonRef}
                        onClose={onClose}
                    />
                ) : (
                    <DialogBody>
                        {campaignQuery.isError ? (
                            <LoadErrorState
                                title="Couldn't load campaign"
                                onRetry={() => {
                                    popupRef.current?.focus()
                                    void campaignQuery.refetch()
                                }}
                            />
                        ) : (
                            <Spinner className="mx-auto my-32 size-8 text-muted-foreground" />
                        )}
                    </DialogBody>
                )}
            </DialogContent>
        </Dialog>
    )
}

function CampaignEditForm({
    loadedCampaign,
    updateCampaign,
    saveButtonRef,
    onClose,
}: {
    loadedCampaign: Campaign
    updateCampaign: ReturnType<typeof useUpdateCampaign>
    saveButtonRef: RefObject<HTMLButtonElement | null>
    onClose: () => void
}) {
    // The first answer stays for the whole opening, so the channel and the draft always match.
    const [campaign] = useState(loadedCampaign)
    const [editDraft, changeEditDraft] = useReducer(campaignEditDraftReducer, campaign, createCampaignEditDraft)
    const dispatchEditDraft = (action: CampaignEditDraftAction) => {
        // Covers menus that open outside the locked dialog body.
        if (!updateCampaign.isPending) changeEditDraft(action)
    }
    const pipelineEntityType = getCampaignPipelineEntityType(editDraft.recipientType)
    const { data: pipeline } = useQuery({
        queryKey: ["defaultPipeline", pipelineEntityType],
        queryFn: () => getDefaultPipeline(pipelineEntityType ?? "surrogate"),
        enabled: pipelineEntityType !== null,
    })
    const { data: intendedParentStatuses } = useIntendedParentStatuses()
    const editStageOptions = campaignStageOptions(
        editDraft.recipientType,
        pipeline?.stages,
        intendedParentStatuses?.statuses,
    )
    const isMessaging = campaign.channel === "messaging"
    const templateLabel = isMessaging ? "SMS template" : "Email template"
    const { data: messagingTemplates } = usePromotionalMessagingTemplates(isMessaging)
    const { data: emailTemplates } = useEmailTemplates({}, !isMessaging)
    const templates: Array<Pick<EmailTemplateListItem, "id" | "name">> | undefined = isMessaging
        ? messagingTemplates
        : emailTemplates?.filter(
              (template) =>
                  template.scope !== "personal" ||
                  (campaign.scope === "personal" && template.owner_user_id === campaign.owner_user_id),
          )
    const savedTemplate = isMessaging
        ? { id: campaign.message_template_version_id, name: campaign.message_template_name }
        : { id: campaign.email_template_id, name: campaign.email_template_name }
    const scheduledAtValue = editDraft.scheduledAt ? new Date(editDraft.scheduledAt) : undefined

    const handleSave = async () => {
        if (!editDraft.name || !editDraft.templateId) {
            toast.error("Please fill in required fields")
            return
        }
        // The API keeps the saved audience when the update does not contain it.
        const audienceChanged = isAudienceChanged(editDraft)
        if (audienceChanged && editDraft.stages.length > 0 && getDraftStageIds(editDraft).length === 0) {
            // Sending this filter would widen it, so the user must choose first.
            toast.error(REMOVED_STATUS_MESSAGE)
            return
        }

        let scheduledAt: string | undefined
        if (editDraft.scheduledAt) {
            const parsedDate = new Date(editDraft.scheduledAt)
            if (Number.isNaN(parsedDate.getTime())) {
                toast.error("Scheduled date is invalid")
                return
            }
            if (parsedDate <= new Date()) {
                toast.error("Scheduled date must be in the future")
                return
            }
            scheduledAt = parsedDate.toISOString()
        }

        const data: CampaignUpdate = {
            name: editDraft.name,
            description: editDraft.description,
            ...(isMessaging
                ? { message_template_version_id: editDraft.templateId }
                : { email_template_id: editDraft.templateId }),
            ...(audienceChanged
                ? {
                      recipient_type: editDraft.recipientType,
                      filter_criteria: buildCampaignEditFilterCriteria(editDraft),
                  }
                : {}),
            ...(editDraft.includeUnsubscribed !== editDraft.openedIncludeUnsubscribed
                ? { include_unsubscribed: editDraft.includeUnsubscribed }
                : {}),
            ...(scheduledAt ? { scheduled_at: scheduledAt } : {}),
        }
        try {
            await updateCampaign.mutateAsync({ id: campaign.id, data })
            toast.success("Campaign updated")
            onClose()
        } catch (error) {
            const removedStatus =
                editDraft.recipientType === "intended_parent" &&
                error instanceof Error &&
                error.message.startsWith("Stage filter not found")
            // An empty option list means that the statuses did not load.
            const noneCurrent =
                editStageOptions.length > 0 &&
                !editStageOptions.some((option) => editDraft.stages.includes(option.value))
            const statusMessage = noneCurrent ? REMOVED_STATUS_MESSAGE : MIXED_STATUS_MESSAGE
            toast.error(removedStatus ? statusMessage : "Failed to update campaign")
        }
    }

    return (
        <>
            {/* A disabled fieldset does not reach the custom checkboxes; inert stops every control. */}
            <DialogBody inert={updateCampaign.isPending} className="inert:opacity-50">
                <section aria-labelledby="edit-campaign-setup" className="flex flex-col gap-4">
                    <h3 id="edit-campaign-setup" className="text-sm font-semibold">Setup</h3>
                    <div className="flex flex-col gap-2">
                        <Label htmlFor="edit-channel">Channel</Label>
                        <Input
                            id="edit-channel"
                            value={campaign.channel === "messaging" ? "SMS / MMS" : "Email"}
                            disabled
                            readOnly
                        />
                    </div>
                    <div className="flex flex-col gap-2">
                        <Label htmlFor="edit-name">Campaign name</Label>
                        <Input
                            id="edit-name"
                            value={editDraft.name}
                            onChange={(event) => dispatchEditDraft({ type: "changeName", value: event.target.value })}
                        />
                    </div>
                    <div className="flex flex-col gap-2">
                        <Label htmlFor="edit-description">Description (optional)</Label>
                        <Textarea
                            id="edit-description"
                            value={editDraft.description}
                            onChange={(event) => dispatchEditDraft({ type: "changeDescription", value: event.target.value })}
                        />
                    </div>
                </section>

                <section aria-labelledby="edit-campaign-audience" className="flex flex-col gap-4 border-t pt-5">
                    <h3 id="edit-campaign-audience" className="text-sm font-semibold">Audience</h3>
                    <CampaignAudienceFields
                        idPrefix="campaign-edit"
                        channel={campaign.channel}
                        recipientType={editDraft.recipientType}
                        onRecipientTypeChange={(value) =>
                            dispatchEditDraft({ type: "changeRecipientType", value })
                        }
                        stageOptions={editStageOptions}
                        selectedStages={editDraft.stages}
                        onSelectedStagesChange={(value, cleared = false) =>
                            dispatchEditDraft({
                                type: "setStages",
                                value,
                                cleared,
                                available: editStageOptions.map((option) => option.value),
                            })
                        }
                        selectedStates={editDraft.states}
                        onSelectedStatesChange={(value) => dispatchEditDraft({ type: "setStates", value })}
                        includeUnsubscribed={editDraft.includeUnsubscribed}
                        onIncludeUnsubscribedChange={(value) =>
                            dispatchEditDraft({ type: "toggleIncludeUnsubscribed", value })
                        }
                    />
                </section>

                <section aria-labelledby="edit-campaign-content" className="flex flex-col gap-4 border-t pt-5">
                    <h3 id="edit-campaign-content" className="text-sm font-semibold">Content</h3>
                    <div className="flex flex-col gap-2">
                        <Label htmlFor="edit-template">{templateLabel}</Label>
                        <Select
                            aria-label={templateLabel}
                            value={editDraft.templateId}
                            onValueChange={(value) => {
                                if (value) dispatchEditDraft({ type: "changeTemplate", value })
                            }}
                        >
                            <SelectTrigger id="edit-template" aria-label={templateLabel} className="w-full">
                                <SelectValue placeholder="Choose a template">
                                    {(value: string | null) => {
                                        if (!value) return "Choose a template"
                                        const selected =
                                            templates?.find(t => t.id === value) ??
                                            (savedTemplate.id === value ? savedTemplate : undefined)
                                        return selected?.name ?? "Choose a template"
                                    }}
                                </SelectValue>
                            </SelectTrigger>
                            <SelectContent className="min-w-[300px]">
                                {templates?.map((templateOption) => (
                                    <SelectItem key={templateOption.id} value={templateOption.id}>
                                        {templateOption.name}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                    </div>
                </section>

                {(campaign.status === "draft" || campaign.status === "scheduled") && (
                    <section aria-labelledby="edit-campaign-schedule" className="flex flex-col gap-2 border-t pt-5">
                        <h3 id="edit-campaign-schedule" className="text-sm font-semibold">Schedule</h3>
                        <Label htmlFor="edit-scheduled-at">Send time (optional)</Label>
                        <DateTimePicker
                            triggerId="edit-scheduled-at"
                            value={scheduledAtValue}
                            onChange={(value) =>
                                dispatchEditDraft({
                                    type: "changeScheduledAt",
                                    value: value ? toLocalDateTimeInput(value) : "",
                                })
                            }
                            className="w-full sm:w-72"
                        />
                        <p className="text-xs text-muted-foreground">
                            {campaign.status === "scheduled"
                                ? "Changing it reschedules the pending send."
                                : "Leave empty to send manually."}
                        </p>
                    </section>
                )}
            </DialogBody>

            <DialogFooter>
                <span role="status" className="sr-only">
                    {updateCampaign.isPending ? "Saving…" : null}
                </span>
                <Button variant="outline" onClick={onClose} disabled={updateCampaign.isPending}>
                    Cancel
                </Button>
                {/* Stays focusable while disabled so keyboard focus is not dropped during the save. */}
                <Button
                    ref={saveButtonRef}
                    onClick={handleSave}
                    disabled={updateCampaign.isPending}
                    focusableWhenDisabled
                    aria-label="Save changes"
                >
                    {updateCampaign.isPending ? (
                        <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
                    ) : (
                        "Save changes"
                    )}
                </Button>
            </DialogFooter>
        </>
    )
}

type CampaignConfirmationDialogState = {
    deleteOpen: boolean
    cancelOpen: boolean
    sendOpen: boolean
    retryOpen: boolean
}

function CampaignConfirmationDialogs({
    campaignName,
    channel,
    recipientCount,
    dialogs,
    onDeleteOpenChange,
    onCancelOpenChange,
    onSendOpenChange,
    onRetryOpenChange,
    onDelete,
    onCancel,
    onSendNow,
    onRetryFailed,
}: {
    campaignName: string
    channel: Campaign["channel"]
    /** Matching recipients from the preview; null while it loads or when it is unavailable. */
    recipientCount: number | null
    dialogs: CampaignConfirmationDialogState
    onDeleteOpenChange: (open: boolean) => void
    onCancelOpenChange: (open: boolean) => void
    onSendOpenChange: (open: boolean) => void
    onRetryOpenChange: (open: boolean) => void
    onDelete: () => Promise<void>
    onCancel: () => Promise<void>
    onSendNow: () => Promise<void>
    onRetryFailed: () => Promise<void>
}) {
    const messageNoun = channel === "messaging" ? "Messages" : "Emails"

    return (
        <>
            <ConfirmDialog
                open={dialogs.deleteOpen}
                onOpenChange={onDeleteOpenChange}
                title={`Delete ${campaignName}?`}
                description="This can't be undone."
                confirmLabel="Delete"
                errorFallback="Couldn't delete campaign. Only drafts can be deleted."
                onConfirm={onDelete}
            />

            <ConfirmDialog
                open={dialogs.cancelOpen}
                onOpenChange={onCancelOpenChange}
                title={`Stop ${campaignName}?`}
                description={`Scheduled and in-progress sends stop. ${messageNoun} already queued may still deliver.`}
                confirmLabel="Stop"
                errorFallback="Couldn't stop campaign. Try again."
                onConfirm={onCancel}
            />

            <ConfirmDialog
                open={dialogs.sendOpen}
                onOpenChange={onSendOpenChange}
                title={getCampaignSendConfirmTitle(recipientCount)}
                description={`${messageNoun} start sending right away.`}
                confirmVariant="default"
                confirmIcon={<SendIcon aria-hidden="true" />}
                confirmLabel="Send now"
                errorFallback="Couldn't send campaign. Try again."
                onConfirm={onSendNow}
            />

            <ConfirmDialog
                open={dialogs.retryOpen}
                onOpenChange={onRetryOpenChange}
                title="Retry failed recipients?"
                description="Sends again to the recipients that failed in the latest run."
                confirmVariant="default"
                confirmLabel="Retry failed"
                errorFallback="Couldn't retry failed recipients. Try again."
                onConfirm={onRetryFailed}
            />
        </>
    )
}

export default function CampaignDetailPage() {
    const params = useParams()
    const { push } = useRouter()
    const rawCampaignId = params.id
    const campaignId =
        typeof rawCampaignId === "string"
            ? rawCampaignId
            : Array.isArray(rawCampaignId)
              ? rawCampaignId[0] ?? ""
              : ""
    const searchParams = useSearchParams()

    const [showDeleteDialog, setShowDeleteDialog] = useState(false)
    const [showRetryDialog, setShowRetryDialog] = useState(false)
    const [showCancelDialog, setShowCancelDialog] = useState(false)
    const [showSendDialog, setShowSendDialog] = useState(false)
    const [recipientFilter, setRecipientFilter] = useState("all")
    const [showTemplatePreview, setShowTemplatePreview] = useState(true)
    // Each opening gets a new session, so it mounts a new editor.
    const [editor, setEditor] = useState({ session: 0, open: false })
    const [handledAutoEditRequest, setHandledAutoEditRequest] = useState<string | null>(null)
    // API hooks
    const campaignQuery = useCampaign(campaignId)
    const { data: campaign, isLoading } = campaignQuery
    // The recipient preview route requires edit access to this campaign.
    const canPreviewRecipients = campaign?.can_edit === true
    const { data: runs } = useCampaignRuns(campaignId)
    const latestRun = runs?.[0]
    const { data: preview, isLoading: previewLoading, refetch: refetchPreview } = useCampaignPreview(
        campaignId,
        { enabled: canPreviewRecipients },
    )
    const recipientQuery = {
        limit: 50,
        ...(recipientFilter === "all" ? {} : { status: recipientFilter }),
    }
    const { data: recipients } = useRunRecipients(
        campaignId,
        latestRun?.id,
        recipientQuery
    )
    const { data: emailTemplate } = useEmailTemplate(
        campaign?.channel === "email" ? campaign.email_template_id : null,
    )
    const { data: messagingTemplates } = usePromotionalMessagingTemplates(campaign?.channel === "messaging")

    const deleteCampaign = useDeleteCampaign()
    const duplicateCampaign = useDuplicateCampaign()
    const publishCampaign = usePublishCampaign()
    const cancelCampaign = useCancelCampaign()
    const sendCampaign = useSendCampaign()
    const retryFailed = useRetryFailedCampaignRun()
    const { data: intendedParentStatuses } = useIntendedParentStatuses()

    const campaignPipelineEntityType = getCampaignPipelineEntityType(
        campaign?.recipient_type ?? "case",
    )
    const { data: campaignPipeline } = useQuery({
        queryKey: ["defaultPipeline", campaignPipelineEntityType],
        queryFn: () => getDefaultPipeline(campaignPipelineEntityType ?? "surrogate"),
        enabled: campaignPipelineEntityType !== null,
    })
    const campaignPipelineStages = campaignPipeline?.stages || []
    const intendedParentStageOptions = getIntendedParentStageOptions(
        intendedParentStatuses?.statuses,
    ).map((stage) => ({
        id: stage.id,
        label: stage.label,
        color: stage.color,
        stage_key: stage.stage_key,
        stage_type: stage.stage_type,
    }))
    const canEdit =
        campaign?.can_edit === true && (campaign.status === "draft" || campaign.status === "scheduled")
    const shouldAutoOpenEdit = searchParams.get("edit") === "1"
    const autoEditRequestKey =
        shouldAutoOpenEdit && canEdit && campaign
            ? `${campaign.id}:${searchParams.toString()}`
            : null

    // An editor that is already open keeps its draft, also while it saves.
    const openEditor = () =>
        setEditor((current) => (current.open ? current : { session: current.session + 1, open: true }))

    if (!autoEditRequestKey && handledAutoEditRequest !== null) {
        setHandledAutoEditRequest(null)
    } else if (autoEditRequestKey && handledAutoEditRequest !== autoEditRequestKey) {
        openEditor()
        setHandledAutoEditRequest(autoEditRequestKey)
    }

    if (isLoading) {
        return (
            <div className="flex min-h-screen items-center justify-center">
                <Loader2Icon className="size-8 animate-spin text-muted-foreground" />
            </div>
        )
    }

    if (!campaign) {
        return (
            <QueryErrorState
                error={campaignQuery.error}
                onRetry={() => {
                    void campaignQuery.refetch()
                }}
                isRetrying={campaignQuery.isFetching}
                title="Couldn't load campaign"
                notFound={{
                    title: "Campaign not found",
                    backHref: "/automation/campaigns",
                    backLabel: "Back to Campaigns",
                }}
                headingLevel={1}
            />
        )
    }

    const messageTemplate = messagingTemplates?.find(
        (candidate) => candidate.id === campaign.message_template_version_id,
    )
    const template = campaign.channel === "messaging" ? messageTemplate : emailTemplate

    // Calculate percentages
    const totalRecipients = campaign.total_recipients || 0
    const sentPercent = totalRecipients > 0 ? Math.round((campaign.sent_count / totalRecipients) * 100) : 0
    const openedCount = campaign.opened_count || 0
    const clickedCount = campaign.clicked_count || 0
    const openPercent = campaign.sent_count > 0 ? Math.round((openedCount / campaign.sent_count) * 100) : 0
    const clickPercent = campaign.sent_count > 0 ? Math.round((clickedCount / campaign.sent_count) * 100) : 0
    const filterCriteria = campaign.filter_criteria || {}
    const selectedStageFilters = toSelectedStringSet(getSelectedStageIds(campaign))
    const stageLabelsForFilter = getSelectedStageIds(campaign).length === 0 && getUnresolvedStageSlugs(campaign).length > 0
        ? ["No matching status"]
        : campaign.recipient_type === "intended_parent"
        ? getSelectedLabels(intendedParentStageOptions, selectedStageFilters, (stage) => stage.id)
        : getSelectedLabels(campaignPipelineStages, selectedStageFilters, (stage) => stage.id)
    const stateFilters = Array.isArray(filterCriteria.states) ? filterCriteria.states : []
    const selectedStateFilters = toSelectedStringSet(stateFilters)
    const stateLabelsForFilter = getSelectedLabels(US_STATES, selectedStateFilters, (state) => state.value)
    const createdAfter = filterCriteria.created_after ? new Date(filterCriteria.created_after) : null
    const createdBefore = filterCriteria.created_before ? new Date(filterCriteria.created_before) : null
    const {
        handleDelete,
        handleDuplicate,
        handleRetryFailed,
        handleCancel,
        handleSendNow,
    } = createCampaignDetailHandlers({
        campaignId,
        latestRun,
        deleteCampaign,
        duplicateCampaign,
        cancelCampaign,
        sendCampaign,
        retryFailed,
        push,
    })

    return (
        <div className="flex min-h-screen flex-col bg-background">
            <CampaignDetailHeader
                campaign={campaign}
                canEdit={canEdit}
                cancelPending={cancelCampaign.isPending}
                onEdit={openEditor}
                onSendNow={() => setShowSendDialog(true)}
                onCancel={() => setShowCancelDialog(true)}
                onDuplicate={handleDuplicate}
                onDelete={() => setShowDeleteDialog(true)}
                publishPending={publishCampaign.isPending}
                onPublish={() => publishCampaign.mutate(campaign.id, {
                    onSuccess: (published) => { toast.success("Organization campaign created"); push(`/automation/campaigns/${published.id}`) },
                    onError: (error) => toast.error(error instanceof Error ? error.message : "Could not publish campaign"),
                })}
            />

            <Tabs defaultValue="overview" className="flex-1 p-6">
                <TabsList><TabsTrigger value="overview">Overview</TabsTrigger><TabsTrigger value="details">Details</TabsTrigger></TabsList>
                <TabsContent value="details">
                    <Card><CardHeader><CardTitle>Details</CardTitle></CardHeader><CardContent>
                        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 text-sm max-w-xl">
                            <dt className="text-muted-foreground">Scope</dt><dd>{campaign.scope === "personal" ? "Personal" : "Organization"}</dd>
                            <dt className="text-muted-foreground">Proposed by</dt><dd>{campaign.proposed_by_name ?? campaign.created_by_name ?? "—"}</dd>
                            <dt className="text-muted-foreground">Created</dt><dd>{format(parseDateInput(campaign.created_at), "MMM d, yyyy")}</dd>
                        </dl>
                    </CardContent></Card>
                </TabsContent>
                <TabsContent value="overview" className="space-y-6">
                <CampaignStatsGrid
                    campaign={campaign}
                    totalRecipients={totalRecipients}
                    sentPercent={sentPercent}
                    openedCount={openedCount}
                    openPercent={openPercent}
                    clickedCount={clickedCount}
                    clickPercent={clickPercent}
                />

                <CampaignFilterSummaryCard
                    campaign={campaign}
                    filterCriteria={filterCriteria}
                    stageLabelsForFilter={stageLabelsForFilter}
                    stateLabelsForFilter={stateLabelsForFilter}
                    createdAfter={createdAfter}
                    createdBefore={createdBefore}
                />

                {canPreviewRecipients ? (
                    <RecipientPreviewCard
                        totalCount={preview?.total_count || 0}
                        sampleRecipients={
                            preview?.sample_recipients?.map((recipient) => {
                                const href = getCampaignRecipientHref(
                                    recipient.entity_type,
                                    recipient.entity_id,
                                )
                                return {
                                    email:
                                        campaign.channel === "messaging"
                                            ? recipient.phone_last4
                                                ? `••• ••• ${recipient.phone_last4}`
                                                : "Phone unavailable"
                                            : recipient.email ?? "Email unavailable",
                                    name: recipient.name,
                                    ...(href ? { href } : {}),
                                }
                            }) || []
                        }
                        isLoading={previewLoading}
                        onRefresh={() => refetchPreview()}
                        maxVisible={3}
                    />
                ) : (
                    <Card>
                        <CardContent>
                            <EmptyState
                                icon={ShieldAlertIcon}
                                title="Recipient preview requires campaign access"
                                className="py-6"
                            />
                        </CardContent>
                    </Card>
                )}

                <CampaignTemplatePreviewCard
                    template={template}
                    channel={campaign.channel}
                    open={showTemplatePreview}
                    onOpenChange={setShowTemplatePreview}
                />

                <CampaignRecipientsCard
                    channel={campaign.channel}
                    latestRun={latestRun}
                    recipients={recipients}
                    recipientFilter={recipientFilter}
                    retryPending={retryFailed.isPending}
                    canSend={campaign.can_send === true}
                    onRecipientFilterChange={setRecipientFilter}
                    onRetryFailed={() => setShowRetryDialog(true)}
                />
                </TabsContent>
            </Tabs>

            {editor.session > 0 ? (
                <CampaignEditDialog
                    key={editor.session}
                    campaignId={campaign.id}
                    open={editor.open}
                    onClose={() => setEditor((current) => ({ ...current, open: false }))}
                />
            ) : null}

            <CampaignConfirmationDialogs
                campaignName={campaign.name}
                channel={campaign.channel}
                recipientCount={canPreviewRecipients && preview ? preview.total_count : null}
                dialogs={{
                    deleteOpen: showDeleteDialog,
                    cancelOpen: showCancelDialog,
                    sendOpen: showSendDialog,
                    retryOpen: showRetryDialog,
                }}
                onDeleteOpenChange={setShowDeleteDialog}
                onCancelOpenChange={setShowCancelDialog}
                onSendOpenChange={setShowSendDialog}
                onRetryOpenChange={setShowRetryDialog}
                onDelete={handleDelete}
                onCancel={handleCancel}
                onSendNow={handleSendNow}
                onRetryFailed={handleRetryFailed}
            />
        </div>
    )
}
