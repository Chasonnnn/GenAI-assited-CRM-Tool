/**
 * React Query hooks for Surrogates module.
 */

import { useInfiniteQuery, useQuery, useMutation, useQueryClient, type QueryClient } from '@tanstack/react-query';
import { pollingInterval } from '@/lib/query-polling';
import * as surrogatesApi from '../api/surrogates';
import type { SurrogateCreatedDatesParams, SurrogateListParams } from '../api/surrogates';
import { matchKeys } from '../queries/matches';

// Query keys
export const surrogateKeys = {
    all: ['surrogates'] as const,
    lists: () => [...surrogateKeys.all, 'list'] as const,
    list: (params: SurrogateListParams) => [...surrogateKeys.lists(), params] as const,
    stats: () => [...surrogateKeys.all, 'stats'] as const,
    intelligentSummary: () => [...surrogateKeys.all, 'intelligent-summary'] as const,
    createdDates: (params: SurrogateCreatedDatesParams) =>
        [...surrogateKeys.all, 'created-dates', params] as const,
    unassignedQueue: () => [...surrogateKeys.all, 'unassigned-queue'] as const,
    unassignedQueueList: (params: surrogatesApi.UnassignedQueueParams) =>
        [...surrogateKeys.unassignedQueue(), params] as const,
    details: () => [...surrogateKeys.all, 'detail'] as const,
    detail: (id: string) => [...surrogateKeys.details(), id] as const,
    activity: (id: string) => [...surrogateKeys.detail(id), 'activity'] as const,
    interviewAppointment: (id: string) => [...surrogateKeys.all, 'interview-appointment', id] as const,
    templateVariables: (id: string) => [...surrogateKeys.detail(id), 'template-variables'] as const,
    history: (id: string) => [...surrogateKeys.detail(id), 'history'] as const,
    massEditOptions: () => [...surrogateKeys.all, 'mass-edit-options'] as const,
    accessibleOwners: () => [...surrogateKeys.all, 'accessible-owners'] as const,
};

export function invalidateSurrogateCrmCaches(queryClient: QueryClient, surrogateId: string) {
    void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
    void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
    void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
    void queryClient.invalidateQueries({
        queryKey: ['analytics', 'activity-feed'],
        exact: false,
    });
}

function invalidateSurrogateScopeCaches(queryClient: QueryClient, surrogateIds?: string[]) {
    for (const surrogateId of surrogateIds ?? [undefined]) {
        void queryClient.invalidateQueries({
            queryKey: surrogateId
                ? ['record-collaborators', 'surrogate', surrogateId]
                : ['record-collaborators', 'surrogate'],
        });
    }
    for (const queryKey of [
        ['record-scopes', 'migration-review'],
        ['analytics'],
        ['dashboard'],
        ['appointments', 'list'],
        surrogateKeys.intelligentSummary(),
        surrogateKeys.unassignedQueue(),
        [...surrogateKeys.all, 'created-dates'],
    ]) {
        void queryClient.invalidateQueries({ queryKey });
    }
}

function invalidateSurrogateMutationCaches(queryClient: QueryClient, surrogateId: string, options: { history?: boolean } = {}) {
    invalidateSurrogateCrmCaches(queryClient, surrogateId);
    if (options.history) {
        void queryClient.invalidateQueries({ queryKey: surrogateKeys.history(surrogateId) });
    }
    void queryClient.invalidateQueries({ queryKey: surrogateKeys.stats() });
    void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });
}

/**
 * Fetch surrogate statistics for dashboard.
 * Auto-refreshes every 60 seconds for real-time updates.
 */
export function useSurrogateStats(params: surrogatesApi.SurrogateStatsParams = {}) {
    return useQuery({
        queryKey: [...surrogateKeys.stats(), params] as const,
        queryFn: () => surrogatesApi.getSurrogateStats(params),
        staleTime: 30 * 1000, // 30 seconds
        refetchInterval: pollingInterval(60 * 1000),
    });
}

export function useIntelligentSuggestionSummary(options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: surrogateKeys.intelligentSummary(),
        queryFn: surrogatesApi.getIntelligentSuggestionSummary,
        staleTime: 30 * 1000,
        enabled: options.enabled ?? true,
    });
}

export function useSurrogateCreatedDates(
    params: SurrogateCreatedDatesParams = {},
    options: { enabled?: boolean } = {},
) {
    return useQuery({
        queryKey: surrogateKeys.createdDates(params),
        queryFn: () => surrogatesApi.getSurrogateCreatedDates(params),
        enabled: options.enabled ?? true,
        staleTime: 30 * 1000,
    });
}

/**
 * Fetch paginated surrogates list.
 */
export function useSurrogates(params: SurrogateListParams = {}, options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: surrogateKeys.list(params),
        queryFn: () => surrogatesApi.getSurrogates(params),
        enabled: options.enabled ?? true,
    });
}

/**
 * Fetch paginated surrogates in the Unassigned queue.
 */
export function useUnassignedQueue(
    params: surrogatesApi.UnassignedQueueParams = {},
    options: { enabled?: boolean } = {}
) {
    return useQuery({
        queryKey: surrogateKeys.unassignedQueueList(params),
        queryFn: () => surrogatesApi.getUnassignedQueue(params),
        enabled: options.enabled ?? true,
    });
}

/**
 * Fetch single surrogate by ID.
 */
export function useSurrogate(surrogateId: string) {
    return useQuery({
        queryKey: surrogateKeys.detail(surrogateId),
        queryFn: () => surrogatesApi.getSurrogate(surrogateId),
        enabled: !!surrogateId,
    });
}

/**
 * Fetch resolved template variables for a surrogate email preview.
 */
export function useSurrogateTemplateVariables(
    surrogateId: string,
    options: { enabled?: boolean } = {}
) {
    return useQuery({
        queryKey: surrogateKeys.templateVariables(surrogateId),
        queryFn: () => surrogatesApi.getSurrogateTemplateVariables(surrogateId),
        enabled: Boolean(surrogateId) && (options.enabled ?? true),
    });
}

/**
 * Fetch surrogate status history.
 */
export function useSurrogateHistory(surrogateId: string) {
    return useQuery({
        queryKey: surrogateKeys.history(surrogateId),
        queryFn: () => surrogatesApi.getSurrogateHistory(surrogateId),
        enabled: !!surrogateId,
    });
}

/**
 * Create a new surrogate.
 */
export function useCreateSurrogate() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.createSurrogate,
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.stats() });
        },
    });
}

/**
 * Update surrogate fields.
 */
export function useUpdateSurrogate() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ surrogateId, data }: { surrogateId: string; data: surrogatesApi.SurrogateUpdatePayload }) =>
            surrogatesApi.updateSurrogate(surrogateId, data),
        onSuccess: (updatedSurrogate) => {
            queryClient.setQueryData(surrogateKeys.detail(updatedSurrogate.id), updatedSurrogate);
            invalidateSurrogateMutationCaches(queryClient, updatedSurrogate.id);
        },
    });
}

export function useRevealSurrogateSensitiveInfo() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (surrogateId: string) => surrogatesApi.revealSurrogateSensitiveInfo(surrogateId),
        onSuccess: (_payload, surrogateId) => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
        },
    });
}

/**
 * Change surrogate status/stage.
 * Returns { status: 'applied' | 'pending_approval', surrogate?, request_id? }
 */
export function useChangeSurrogateStatus() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ surrogateId, data }: { surrogateId: string; data: surrogatesApi.SurrogateStatusChangePayload }) =>
            surrogatesApi.changeSurrogateStatus(surrogateId, data),
        onSuccess: (response, { surrogateId }) => {
            // If change was applied immediately, update the cache
            if (response.status === 'applied') {
                if (response.surrogate) {
                    queryClient.setQueryData(surrogateKeys.detail(response.surrogate.id), response.surrogate);
                }
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.interviewAppointment(surrogateId) });
                void queryClient.invalidateQueries({ queryKey: ['notes', 'list', surrogateId] });
            }
            invalidateSurrogateScopeCaches(queryClient, [surrogateId]);
            // Invalidate related queries
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.history(surrogateId) });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.stats() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
            void queryClient.invalidateQueries({ queryKey: ['tasks', 'list'] });
            // Stage moves change match accept eligibility and allowed actions.
            void queryClient.invalidateQueries({ queryKey: matchKeys.all });
        },
    });
}

/**
 * Assign surrogate to user.
 */
export function useAssignSurrogate() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            surrogateId,
            owner_type,
            owner_id,
        }: {
            surrogateId: string;
            owner_type: 'user' | 'queue';
            owner_id: string;
        }) => surrogatesApi.assignSurrogate(surrogateId, { owner_type, owner_id }),
        onSuccess: (updatedSurrogate) => {
            queryClient.setQueryData(surrogateKeys.detail(updatedSurrogate.id), updatedSurrogate);
            invalidateSurrogateMutationCaches(queryClient, updatedSurrogate.id);
        },
    });
}

/**
 * Send an email to a surrogate contact using a template.
 */
export function useSendSurrogateEmail() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: async ({ surrogateId, data }: { surrogateId: string; data: surrogatesApi.SurrogateSendEmailPayload }) => {
            const result = await surrogatesApi.sendSurrogateEmail(surrogateId, data);
            if (!result.success) {
                throw new Error(result.error || "Failed to send email");
            }
            return result;
        },
        onSuccess: (_, { surrogateId }) => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
        },
    });
}

/**
 * Archive a surrogate.
 */
export function useArchiveSurrogate() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.archiveSurrogate,
        onSuccess: (updatedSurrogate) => {
            queryClient.setQueryData(surrogateKeys.detail(updatedSurrogate.id), updatedSurrogate);
            invalidateSurrogateMutationCaches(queryClient, updatedSurrogate.id);
        },
    });
}

/**
 * Restore an archived surrogate.
 */
export function useRestoreSurrogate() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.restoreSurrogate,
        onSuccess: (updatedSurrogate) => {
            queryClient.setQueryData(surrogateKeys.detail(updatedSurrogate.id), updatedSurrogate);
            invalidateSurrogateMutationCaches(queryClient, updatedSurrogate.id);
        },
    });
}

/**
 * Fetch list of org members who can be assigned surrogates.
 */
export function useAssignees(options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: [...surrogateKeys.all, 'assignees'],
        queryFn: surrogatesApi.getAssignees,
        staleTime: 60 * 1000, // 1 minute
        enabled: options.enabled ?? true,
    });
}

export function useAccessibleSurrogateOwners() {
    return useQuery({
        queryKey: surrogateKeys.accessibleOwners(),
        queryFn: surrogatesApi.getAccessibleSurrogateOwners,
        staleTime: 60 * 1000,
    });
}

/**
 * Bulk assign multiple surrogates to a user.
 */
export function useBulkAssign() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.bulkAssignSurrogates,
        onSuccess: (_result, variables) => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.stats() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });
            void queryClient.invalidateQueries({
                queryKey: ['analytics', 'activity-feed'],
                exact: false,
            });

            for (const surrogateId of variables.surrogate_ids) {
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
            }
        },
    });
}

/**
 * Bulk change stage for explicitly selected surrogates.
 */
export function useBulkChangeStage() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.bulkChangeStage,
        onSuccess: (_result, variables) => {
            invalidateSurrogateScopeCaches(queryClient, variables.surrogate_ids);
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.all });
            void queryClient.invalidateQueries({ queryKey: matchKeys.all });
            void queryClient.invalidateQueries({ queryKey: ['tasks', 'list'] });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });

            for (const surrogateId of variables.surrogate_ids) {
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.history(surrogateId) });
            }
        },
    });
}

/**
 * Bulk archive multiple surrogates.
 */
export function useBulkArchive() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.bulkArchiveSurrogates,
        onSuccess: (_result, variables) => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.stats() });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });
            void queryClient.invalidateQueries({
                queryKey: ['analytics', 'activity-feed'],
                exact: false,
            });

            for (const surrogateId of variables) {
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
                void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
            }
        },
    });
}

/**
 * Dev-only: get distinct filter options for mass edit.
 */
export function useSurrogateMassEditOptions(options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: surrogateKeys.massEditOptions(),
        queryFn: surrogatesApi.getSurrogateMassEditOptions,
        enabled: options.enabled ?? true,
        staleTime: 2 * 60 * 1000,
    });
}

/**
 * Dev-only: preview a mass stage change selection.
 */
export function usePreviewSurrogateMassEditStage() {
    return useMutation({
        mutationFn: ({
            data,
            limit,
        }: {
            data: surrogatesApi.SurrogateMassEditStagePreviewRequest;
            limit?: number;
        }) => surrogatesApi.previewSurrogateMassEditStage(data, limit ?? 25),
    });
}

/**
 * Dev-only: apply a mass stage change.
 */
export function useApplySurrogateMassEditStage() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.applySurrogateMassEditStage,
        onSuccess: () => {
            invalidateSurrogateScopeCaches(queryClient);
            void queryClient.invalidateQueries({ queryKey: ['notes', 'list'] });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.all });
            void queryClient.invalidateQueries({ queryKey: matchKeys.all });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });
            void queryClient.invalidateQueries({ queryKey: ['tasks', 'list'] });
        },
    });
}

/**
 * Dev-only: archive all surrogates matching current mass-edit filters.
 */
export function useApplySurrogateMassEditArchive() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: surrogatesApi.applySurrogateMassEditArchive,
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.all });
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.unassignedQueue() });
        },
    });
}

/**
 * Fetch surrogate activity log (paginated).
 */
export function useSurrogateActivity(surrogateId: string, page: number = 1, perPage: number = 20) {
    return useQuery({
        queryKey: [...surrogateKeys.activity(surrogateId), { page, perPage }],
        queryFn: () => surrogatesApi.getSurrogateActivity(surrogateId, page, perPage),
        enabled: !!surrogateId,
    });
}

export function useInfiniteSurrogateActivity(surrogateId: string) {
    return useInfiniteQuery({
        queryKey: [...surrogateKeys.activity(surrogateId), 'infinite'],
        queryFn: ({ pageParam }) => surrogatesApi.getSurrogateActivity(surrogateId, pageParam, 50),
        initialPageParam: 1,
        getNextPageParam: (lastPage) =>
            lastPage.page < lastPage.pages ? lastPage.page + 1 : undefined,
        enabled: Boolean(surrogateId),
    });
}

// =============================================================================
// Contact Attempts Tracking Hooks
// =============================================================================

export const contactAttemptKeys = {
    all: (surrogateId: string) => [...surrogateKeys.detail(surrogateId), 'contact-attempts'] as const,
};

/**
 * Fetch contact attempts summary for a surrogate.
 */
export function useContactAttempts(surrogateId: string) {
    return useQuery({
        queryKey: contactAttemptKeys.all(surrogateId),
        queryFn: () => surrogatesApi.getContactAttempts(surrogateId),
        enabled: !!surrogateId,
    });
}

/**
 * Log a new contact attempt for a surrogate.
 */
export function useCreateContactAttempt() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ surrogateId, data }: { surrogateId: string; data: surrogatesApi.ContactAttemptCreatePayload }) =>
            surrogatesApi.createContactAttempt(surrogateId, data),
        onSuccess: (_, { surrogateId }) => {
            // Invalidate contact attempts summary
            void queryClient.invalidateQueries({ queryKey: contactAttemptKeys.all(surrogateId) });
            // Invalidate surrogate detail (contact_status may have changed)
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) });
            // Invalidate activity log (new activity entry)
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.activity(surrogateId) });
            // Invalidate surrogate lists (status may have changed)
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.lists() });
        },
    });
}
