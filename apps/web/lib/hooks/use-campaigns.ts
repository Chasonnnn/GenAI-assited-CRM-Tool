/**
 * Campaign hooks using TanStack Query
 */
import { useState } from "react";
import { useIsMutating, useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
    listCampaigns,
    getCampaign,
    createCampaign,
    updateCampaign,
    deleteCampaign,
    duplicateCampaign,
    publishCampaign,
    previewRecipients,
    previewFilters,
    sendCampaign,
    cancelCampaign,
    retryFailedCampaignRun,
    listCampaignRuns,
    getCampaignRun,
    listRunRecipients,
    listSuppressions,
    addSuppression,
    removeSuppression,
    type CampaignCreate,
    type CampaignRecipientType,
    type CampaignUpdate,
    type FilterCriteria,
} from "@/lib/api/campaigns";

// =============================================================================
// Query Keys
// =============================================================================

const campaignKeys = {
    all: ["campaigns"] as const,
    lists: () => [...campaignKeys.all, "list"] as const,
    list: (filters?: { status?: string }) => [...campaignKeys.lists(), filters] as const,
    details: () => [...campaignKeys.all, "detail"] as const,
    detail: (id: string) => [...campaignKeys.details(), id] as const,
    preview: (id: string) => [...campaignKeys.detail(id), "preview"] as const,
    runs: (id: string) => [...campaignKeys.detail(id), "runs"] as const,
    run: (campaignId: string, runId: string) => [...campaignKeys.runs(campaignId), runId] as const,
    runRecipients: (campaignId: string, runId: string, params?: { status?: string; limit?: number }) => {
        const base = [...campaignKeys.run(campaignId, runId), "recipients"] as const
        return params ? [...base, params] : base
    },
    update: () => [...campaignKeys.all, "update"] as const,
    suppressions: ["suppressions"] as const,
};

function invalidateCampaignRunCaches(
    queryClient: ReturnType<typeof useQueryClient>,
    campaignId: string,
    runId?: string | null
) {
    void queryClient.invalidateQueries({ queryKey: campaignKeys.runs(campaignId) });
    if (runId) {
        void queryClient.invalidateQueries({ queryKey: campaignKeys.run(campaignId, runId) });
        void queryClient.invalidateQueries({ queryKey: campaignKeys.runRecipients(campaignId, runId) });
    }
}

// =============================================================================
// List Campaigns
// =============================================================================

export function useCampaigns(status?: string) {
    return useQuery({
        queryKey: campaignKeys.list(status ? { status } : undefined),
        queryFn: () => (status ? listCampaigns({ status }) : listCampaigns()),
    });
}

// =============================================================================
// Campaign Detail
// =============================================================================

export function useCampaign(id: string | undefined) {
    return useQuery({
        queryKey: campaignKeys.detail(id!),
        queryFn: () => getCampaign(id!),
        enabled: !!id,
    });
}

/**
 * Loads the campaign for one opening of the editor. Each mount has its own key, so it never
 * reads the cache or shares a request, and an invalidation does not reach it.
 */
export function useCampaignForEdit(id: string, open: boolean) {
    const [loadId] = useState(() => crypto.randomUUID());
    // A save of an editor that was left can still change the campaign, so the load waits for it.
    const pendingSaves = useIsMutating({
        mutationKey: campaignKeys.update(),
        predicate: ({ state }) => (state.variables as { id: string } | undefined)?.id === id,
    });
    return useQuery({
        queryKey: ["campaign-editor", id, loadId],
        queryFn: () => getCampaign(id),
        enabled: open && pendingSaves === 0,
        // Offline, the load must fail and not wait.
        networkMode: "always",
        staleTime: Infinity,
        gcTime: 0,
    });
}

// =============================================================================
// Campaign Preview
// =============================================================================

export function useCampaignPreview(
    id: string | undefined,
    options: { enabled?: boolean } = {},
) {
    return useQuery({
        queryKey: campaignKeys.preview(id!),
        queryFn: () => previewRecipients(id!),
        enabled: !!id && (options.enabled ?? true),
        staleTime: 30000, // 30 seconds
    });
}

/**
 * Preview recipients matching filter criteria BEFORE creating a campaign.
 * Use as a mutation since filters are provided dynamically.
 */
export function usePreviewFilters() {
    return useMutation({
        mutationFn: ({
            channel,
            recipientType,
            filterCriteria,
            includeUnsubscribed,
            limit,
            scope,
            ownerUserId,
        }: {
            channel: "email" | "messaging";
            recipientType: CampaignRecipientType;
            filterCriteria: FilterCriteria;
            includeUnsubscribed: boolean;
            limit?: number;
            scope?: "personal" | "org";
            ownerUserId?: string;
        }) => previewFilters(channel, recipientType, filterCriteria, includeUnsubscribed, limit, scope, ownerUserId),
    });
}

// =============================================================================
// Campaign Runs
// =============================================================================

export function useCampaignRuns(campaignId: string | undefined) {
    return useQuery({
        queryKey: campaignKeys.runs(campaignId!),
        queryFn: () => listCampaignRuns(campaignId!),
        enabled: !!campaignId,
    });
}

export function useCampaignRun(campaignId: string | undefined, runId: string | undefined) {
    return useQuery({
        queryKey: campaignKeys.run(campaignId!, runId!),
        queryFn: () => getCampaignRun(campaignId!, runId!),
        enabled: !!campaignId && !!runId,
    });
}

export function useRunRecipients(
    campaignId: string | undefined,
    runId: string | undefined,
    params?: { status?: string; limit?: number }
) {
    return useQuery({
        queryKey: campaignKeys.runRecipients(campaignId!, runId!, params),
        queryFn: () => listRunRecipients(campaignId!, runId!, params),
        enabled: !!campaignId && !!runId,
    });
}

// =============================================================================
// Mutations
// =============================================================================

export function useCreateCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (data: CampaignCreate) => createCampaign(data),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
        },
    });
}

export function useUpdateCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationKey: campaignKeys.update(),
        // The editor is locked during the save, so an offline save must fail and not wait.
        networkMode: "always",
        mutationFn: ({ id, data }: { id: string; data: CampaignUpdate }) =>
            updateCampaign(id, data),
        onSuccess: async (_, { id }) => {
            // A detail request that started before the save must not land after it.
            await queryClient.cancelQueries({ queryKey: campaignKeys.detail(id), exact: true });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.detail(id) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
        },
    });
}

export function useDeleteCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (id: string) => deleteCampaign(id),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
        },
    });
}

export function useDuplicateCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (id: string) => duplicateCampaign(id),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
        },
    });
}

export function useSendCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ id, sendNow = true }: { id: string; sendNow?: boolean }) =>
            sendCampaign(id, sendNow),
        onSuccess: (result, { id }) => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.detail(id) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
            invalidateCampaignRunCaches(queryClient, id, result.run_id);
        },
    });
}

export function useCancelCampaign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (id: string) => cancelCampaign(id),
        onSuccess: (_, id) => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.detail(id) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.lists() });
            invalidateCampaignRunCaches(queryClient, id);
        },
    });
}

export function useRetryFailedCampaignRun() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ campaignId, runId }: { campaignId: string; runId: string }) =>
            retryFailedCampaignRun(campaignId, runId),
        onSuccess: (_, { campaignId, runId }) => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.runs(campaignId) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.run(campaignId, runId) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.runRecipients(campaignId, runId) });
            void queryClient.invalidateQueries({ queryKey: campaignKeys.detail(campaignId) });
        },
    });
}

// =============================================================================
// Suppressions
// =============================================================================

export function useSuppressions() {
    return useQuery({
        queryKey: campaignKeys.suppressions,
        queryFn: () => listSuppressions(),
    });
}

export function useAddSuppression() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ email, reason }: { email: string; reason?: string }) =>
            addSuppression(email, reason || "opt_out"),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.suppressions });
        },
    });
}

export function useRemoveSuppression() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (email: string) => removeSuppression(email),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: campaignKeys.suppressions });
        },
    });
}

export function usePublishCampaign() {
    const queryClient = useQueryClient();
    return useMutation({ mutationFn: publishCampaign, onSuccess: () => {
        void queryClient.invalidateQueries({ queryKey: campaignKeys.all });
        void queryClient.invalidateQueries({ queryKey: ["email-templates"] });
    } });
}
