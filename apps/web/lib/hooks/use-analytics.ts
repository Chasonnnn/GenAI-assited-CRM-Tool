/**
 * React Query hooks for Analytics module.
 */

import { useQuery } from '@tanstack/react-query';
import { pollingInterval } from '@/lib/query-polling';
import * as analyticsApi from '../api/analytics';
import type { DateRangeParams, TrendParams, StatusParams, PerformanceByUserParams, DonorAnalyticsParams } from '../api/analytics';

// Query keys
const analyticsKeys = {
    all: ['analytics'] as const,
    summary: (params?: DateRangeParams) => [...analyticsKeys.all, 'summary', params] as const,
    byStatus: (params?: StatusParams) => [...analyticsKeys.all, 'by-status', params] as const,
    byAssignee: () => [...analyticsKeys.all, 'by-assignee'] as const,
    trend: (params?: TrendParams) => [...analyticsKeys.all, 'trend', params] as const,
    metaPerformance: (params?: DateRangeParams) => [...analyticsKeys.all, 'meta', params] as const,
    donorSummary: (params: DonorAnalyticsParams) => [...analyticsKeys.all, 'donors', 'summary', params] as const,
    donorsByStatus: (surface: 'reports' | 'dashboard', params: DonorAnalyticsParams) =>
        [...analyticsKeys.all, 'donors', surface, 'by-status', params] as const,
    donorsTrend: (params: DonorAnalyticsParams) => [...analyticsKeys.all, 'donors', 'trend', params] as const,
};

/**
 * Fetch analytics summary.
 */
export function useAnalyticsSummary(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: analyticsKeys.summary(params),
        queryFn: () => analyticsApi.getAnalyticsSummary(params),
        staleTime: 60 * 1000, // 1 minute
    });
}

/**
 * Fetch surrogates by status.
 * Auto-refreshes every 60 seconds for real-time updates.
 */
export function useSurrogatesByStatus(params: StatusParams = {}) {
    return useQuery({
        queryKey: analyticsKeys.byStatus(params),
        queryFn: () => analyticsApi.getSurrogatesByStatus(params),
        staleTime: 60 * 1000,
        refetchInterval: pollingInterval(60 * 1000), // Auto-refresh every 60 seconds
    });
}

/**
 * Fetch surrogates by assignee.
 */
export function useSurrogatesByAssignee() {
    return useQuery({
        queryKey: analyticsKeys.byAssignee(),
        queryFn: analyticsApi.getSurrogatesByAssignee,
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch surrogates trend over time.
 * Auto-refreshes every 60 seconds for real-time updates.
 */
export function useSurrogatesTrend(params: TrendParams = {}) {
    return useQuery({
        queryKey: analyticsKeys.trend(params),
        queryFn: () => analyticsApi.getSurrogatesTrend(params),
        staleTime: 60 * 1000,
        refetchInterval: pollingInterval(60 * 1000), // Auto-refresh every 60 seconds
    });
}

export function useDonorAnalyticsSummary(
    params: DonorAnalyticsParams,
    options: { enabled?: boolean } = {},
) {
    return useQuery({
        queryKey: analyticsKeys.donorSummary(params),
        queryFn: () => analyticsApi.getDonorAnalyticsSummary(params),
        enabled: options.enabled ?? true,
        staleTime: 60 * 1000,
    });
}

export function useDonorsByStatus(
    params: DonorAnalyticsParams,
    options: { enabled?: boolean; surface?: 'reports' | 'dashboard' } = {},
) {
    const surface = options.surface ?? 'reports';
    return useQuery({
        queryKey: analyticsKeys.donorsByStatus(surface, params),
        queryFn: () => surface === 'dashboard'
            ? analyticsApi.getDashboardDonorsByStatus(params)
            : analyticsApi.getDonorsByStatus(params),
        enabled: options.enabled ?? true,
        staleTime: 60 * 1000,
        refetchInterval: pollingInterval(60 * 1000),
    });
}

export function useDonorsTrend(
    params: DonorAnalyticsParams,
    options: { enabled?: boolean } = {},
) {
    return useQuery({
        queryKey: analyticsKeys.donorsTrend(params),
        queryFn: () => analyticsApi.getDonorsTrend(params),
        enabled: options.enabled ?? true,
        staleTime: 60 * 1000,
        refetchInterval: pollingInterval(60 * 1000),
    });
}

/**
 * Fetch Meta Lead Ads performance.
 */
export function useMetaPerformance(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: analyticsKeys.metaPerformance(params),
        queryFn: () => analyticsApi.getMetaPerformance(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch surrogates by source.
 */
export function useSurrogatesBySource(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'by-source', params] as const,
        queryFn: () => analyticsApi.getSurrogatesBySource(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch surrogates by state.
 */
export function useSurrogatesByState(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'by-state', params] as const,
        queryFn: () => analyticsApi.getSurrogatesByState(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch conversion funnel.
 */
export function useFunnel(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'funnel', params] as const,
        queryFn: () => analyticsApi.getFunnel(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch KPIs.
 */
export function useKPIs(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'kpis', params] as const,
        queryFn: () => analyticsApi.getKPIs(params),
        staleTime: 60 * 1000,
    });
}

interface CompareParams extends DateRangeParams {
    ad_id?: string;
}

/**
 * Fetch campaigns for filter dropdown.
 */
export function useCampaigns() {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'campaigns'] as const,
        queryFn: analyticsApi.getCampaigns,
        staleTime: 5 * 60 * 1000,
    });
}

/**
 * Fetch funnel with campaign filter.
 */
export function useFunnelCompare(params: CompareParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'funnel-compare', params] as const,
        queryFn: () => analyticsApi.getFunnelCompare(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch surrogates by state with campaign filter.
 */
export function useSurrogatesByStateCompare(params: CompareParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'by-state-compare', params] as const,
        queryFn: () => analyticsApi.getSurrogatesByStateCompare(params),
        staleTime: 60 * 1000,
    });
}

interface ActivityFeedParams {
    limit?: number;
    offset?: number;
    activity_type?: string;
    user_id?: string;
}

/**
 * Fetch org-wide activity feed.
 */
export function useActivityFeed(params: ActivityFeedParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'activity-feed', params] as const,
        queryFn: () => analyticsApi.getActivityFeed(params),
        staleTime: 30 * 1000, // 30 seconds - activity feeds need fresher data
    });
}

/**
 * Fetch individual performance by user.
 * Supports cohort mode (surrogates created in range) and activity mode (status changes in range).
 */
export function usePerformanceByUser(params: PerformanceByUserParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'performance-by-user', params] as const,
        queryFn: () => analyticsApi.getPerformanceByUser(params),
        staleTime: 60 * 1000,
    });
}

// =============================================================================
// Meta Stored Data Hooks (New)
// =============================================================================

/**
 * Fetch configured ad accounts for filter dropdown.
 */
export function useMetaAdAccounts() {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'meta-ad-accounts'] as const,
        queryFn: analyticsApi.getMetaAdAccounts,
        staleTime: 5 * 60 * 1000, // 5 minutes - accounts don't change often
    });
}

/**
 * Fetch spend totals with sync status.
 */
export function useSpendTotals(params: analyticsApi.SpendParams = {}, enabled = true) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'spend-totals', params] as const,
        enabled,
        queryFn: () => analyticsApi.getSpendTotals(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch spend by campaign from stored data.
 */
export function useSpendByCampaign(params: analyticsApi.SpendParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'spend-by-campaign', params] as const,
        queryFn: () => analyticsApi.getSpendByCampaign(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch spend by breakdown dimension from stored data.
 */
export function useSpendByBreakdown(params: analyticsApi.BreakdownParams) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'spend-by-breakdown', params] as const,
        queryFn: () => analyticsApi.getSpendByBreakdown(params),
        staleTime: 60 * 1000,
        enabled: !!params.breakdown_type,
    });
}

/**
 * Fetch spend trend from stored data.
 */
export function useSpendTrend(params: analyticsApi.SpendTrendParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'spend-trend', params] as const,
        queryFn: () => analyticsApi.getSpendTrend(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch form performance metrics.
 */
export function useFormPerformance(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'form-performance', params] as const,
        queryFn: () => analyticsApi.getFormPerformance(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch Meta platform distribution.
 */
export function useMetaPlatformBreakdown(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'meta-platforms', params] as const,
        queryFn: () => analyticsApi.getMetaPlatformBreakdown(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch Meta ad performance.
 */
export function useMetaAdPerformance(params: DateRangeParams = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'meta-ads', params] as const,
        queryFn: () => analyticsApi.getMetaAdPerformance(params),
        staleTime: 60 * 1000,
    });
}

/**
 * Fetch synced campaigns for filter dropdown.
 */
export function useMetaCampaignList(params: { ad_account_id?: string } = {}) {
    return useQuery({
        queryKey: [...analyticsKeys.all, 'meta-campaign-list', params] as const,
        queryFn: () => analyticsApi.getMetaCampaignList(params),
        staleTime: 5 * 60 * 1000,
    });
}
