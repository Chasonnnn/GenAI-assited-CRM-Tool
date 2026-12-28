/**
 * React Query hooks for compliance features
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
    listRetentionPolicies,
    upsertRetentionPolicy,
    listLegalHolds,
    createLegalHold,
    releaseLegalHold,
    getPurgeStatus,
    previewPurge,
    executePurge,
    RetentionPolicyUpsert,
    LegalHoldCreate,
    LegalHoldListParams,
} from '@/lib/api/compliance'

export const complianceKeys = {
    all: ['compliance'] as const,
    policies: () => [...complianceKeys.all, 'policies'] as const,
    holds: () => [...complianceKeys.all, 'holds'] as const,
    holdsList: (params: LegalHoldListParams) => [...complianceKeys.holds(), params] as const,
    purgeStatus: () => [...complianceKeys.all, 'purge-status'] as const,
    purgePreview: () => [...complianceKeys.all, 'purge-preview'] as const,
}

export function usePurgeStatus() {
    return useQuery({
        queryKey: complianceKeys.purgeStatus(),
        queryFn: getPurgeStatus,
    })
}

export function useRetentionPolicies(options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: complianceKeys.policies(),
        queryFn: listRetentionPolicies,
        enabled: options.enabled ?? true,
    })
}

export function useUpsertRetentionPolicy() {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: RetentionPolicyUpsert) => upsertRetentionPolicy(data),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: complianceKeys.policies() })
        },
    })
}

export function useLegalHolds(params: LegalHoldListParams = {}) {
    return useQuery({
        queryKey: complianceKeys.holdsList(params),
        queryFn: () => listLegalHolds(params),
    })
}

export function useCreateLegalHold() {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: LegalHoldCreate) => createLegalHold(data),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: complianceKeys.holds() })
        },
    })
}

export function useReleaseLegalHold() {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: string) => releaseLegalHold(id),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: complianceKeys.holds() })
        },
    })
}

export function usePurgePreview() {
    return useQuery({
        queryKey: complianceKeys.purgePreview(),
        queryFn: previewPurge,
        enabled: false,
    })
}

export function useExecutePurge() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: () => executePurge(),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: complianceKeys.purgePreview() })
            void queryClient.invalidateQueries({ queryKey: complianceKeys.policies() })
            void queryClient.invalidateQueries({ queryKey: complianceKeys.holds() })
        },
    })
}
