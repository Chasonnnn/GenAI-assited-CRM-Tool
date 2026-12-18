/**
 * React Query hooks for Appointments module.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { pollingInterval } from '@/lib/query-polling';
import { toast } from '@/components/ui/toast';
import * as appointmentsApi from '../api/appointments';

// =============================================================================
// Query Keys
// =============================================================================

export const appointmentKeys = {
    all: ['appointments'] as const,
    types: () => [...appointmentKeys.all, 'types'] as const,
    typesList: (activeOnly: boolean) => [...appointmentKeys.types(), { activeOnly }] as const,
    availability: () => [...appointmentKeys.all, 'availability'] as const,
    bookingLink: () => [...appointmentKeys.all, 'bookingLink'] as const,
    lists: () => [...appointmentKeys.all, 'list'] as const,
    list: (params: appointmentsApi.AppointmentListParams) => [...appointmentKeys.lists(), params] as const,
    // Under lists() so every mutation that refreshes the lists also refreshes the tab counts.
    statusCounts: (params: appointmentsApi.AppointmentFilterParams) =>
        [...appointmentKeys.lists(), 'status-counts', params] as const,
    details: () => [...appointmentKeys.all, 'detail'] as const,
    detail: (id: string) => [...appointmentKeys.details(), id] as const,
    rescheduleSlots: (
        appointmentId: string,
        dateStart: string,
        dateEnd?: string,
        clientTimezone?: string,
    ) =>
        [
            ...appointmentKeys.all,
            'reschedule-slots',
            { appointmentId, dateStart, dateEnd, clientTimezone },
        ] as const,
};

// =============================================================================
// Appointment Types
// =============================================================================

export function useAppointmentTypes(activeOnly = true) {
    return useQuery({
        queryKey: appointmentKeys.typesList(activeOnly),
        queryFn: () => appointmentsApi.getAppointmentTypes(activeOnly),
    });
}

export function useCreateAppointmentType() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: appointmentsApi.createAppointmentType,
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.types() });
        },
    });
}

export function useUpdateAppointmentType() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            typeId,
            data,
        }: {
            typeId: string;
            data: Partial<appointmentsApi.AppointmentTypeCreate & { is_active: boolean }>;
        }) => appointmentsApi.updateAppointmentType(typeId, data),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.types() });
        },
    });
}

export function useDeleteAppointmentType() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: appointmentsApi.deleteAppointmentType,
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.types() });
        },
    });
}

// =============================================================================
// Availability Rules
// =============================================================================

export function useAvailabilityRules() {
    return useQuery({
        queryKey: appointmentKeys.availability(),
        queryFn: appointmentsApi.getAvailabilityRules,
    });
}

export function useSetAvailabilityRules() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            rules,
            timezone,
        }: {
            rules: appointmentsApi.AvailabilityRuleInput[];
            timezone: string;
        }) => appointmentsApi.setAvailabilityRules(rules, timezone),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.availability() });
        },
    });
}

// =============================================================================
// Booking Link
// =============================================================================

export function useBookingLink() {
    return useQuery({
        queryKey: appointmentKeys.bookingLink(),
        queryFn: appointmentsApi.getBookingLink,
    });
}

export function useRegenerateBookingLink() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: appointmentsApi.regenerateBookingLink,
        onSuccess: (newLink) => {
            queryClient.setQueryData(appointmentKeys.bookingLink(), newLink);
        },
    });
}

// =============================================================================
// Appointments
// =============================================================================

export function useAppointmentStatusCounts(
    params: appointmentsApi.AppointmentFilterParams,
    options?: { enabled?: boolean },
) {
    return useQuery({
        queryKey: appointmentKeys.statusCounts(params),
        queryFn: () => appointmentsApi.getAppointmentStatusCounts(params),
        enabled: options?.enabled ?? true,
        retry: false,
    });
}

export function useAppointments(
    params: appointmentsApi.AppointmentListParams,
    options?: { enabled?: boolean },
) {
    return useQuery({
        queryKey: appointmentKeys.list(params),
        queryFn: () => appointmentsApi.getAppointments(params),
        enabled: options?.enabled ?? true,
        refetchInterval: pollingInterval((query) =>
            query.state.data?.items.some((item) => item.scheduling?.google_sync.state === 'pending')
                ? 2_000
                : false),
    });
}

export function useAppointment(appointmentId: string) {
    return useQuery({
        queryKey: appointmentKeys.detail(appointmentId),
        queryFn: () => appointmentsApi.getAppointment(appointmentId),
        enabled: !!appointmentId,
        refetchInterval: pollingInterval((query) =>
            query.state.data?.scheduling?.google_sync.state === 'pending' ? 2_000 : false),
    });
}

export function useRescheduleSlots(
    appointmentId: string,
    dateStart: string,
    dateEnd?: string,
    clientTimezone?: string,
    enabled = true,
) {
    return useQuery({
        queryKey: appointmentKeys.rescheduleSlots(
            appointmentId,
            dateStart,
            dateEnd,
            clientTimezone,
        ),
        queryFn: () =>
            appointmentsApi.getRescheduleSlots(
                appointmentId,
                dateStart,
                dateEnd,
                clientTimezone,
            ),
        enabled: enabled && !!appointmentId && !!dateStart,
    })
}

export function useApproveAppointment() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            appointmentId,
            expectedRevision,
            requestId,
        }: {
            appointmentId: string;
            expectedRevision?: number;
            requestId?: string;
        }) => appointmentsApi.approveAppointment(appointmentId, { expectedRevision, requestId }),
        onSuccess: (updatedAppt) => {
            queryClient.setQueryData(appointmentKeys.detail(updatedAppt.id), updatedAppt);
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() });
        },
    });
}

export function useCompleteAppointment() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            appointmentId,
            status,
            expectedRevision,
            requestId,
        }: {
            appointmentId: string;
            status: 'completed' | 'no_show';
            expectedRevision: number;
            requestId: string;
        }) => appointmentsApi.completeAppointment(appointmentId, status, { expectedRevision, requestId }),
        onSuccess: (updatedAppt) => updateScheduledAppointmentCache(queryClient, updatedAppt),
        onError: (error) => {
            toast.error(
                error instanceof Error && error.message
                    ? error.message
                    : 'Failed to record the appointment outcome.'
            );
        },
    });
}

export function useRescheduleAppointment() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            appointmentId,
            scheduledStart,
            expectedRevision,
            requestId,
            overrideAvailability,
            overrideReason,
        }: {
            appointmentId: string;
            scheduledStart: string;
            expectedRevision?: number;
            requestId?: string;
            overrideAvailability?: boolean;
            overrideReason?: string;
        }) => appointmentsApi.rescheduleAppointment(appointmentId, scheduledStart, {
            expectedRevision,
            requestId,
            overrideAvailability,
            overrideReason,
        }),
        onSuccess: (updatedAppt) => {
            queryClient.setQueryData(appointmentKeys.detail(updatedAppt.id), updatedAppt);
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() });
        },
        onError: (error) => {
            const message =
                error instanceof Error && error.message
                    ? error.message
                    : 'Failed to reschedule appointment.';
            toast.error(message);
        },
    });
}

export function useCancelAppointment() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            appointmentId,
            reason,
            expectedRevision,
            requestId,
        }: {
            appointmentId: string;
            reason?: string;
            expectedRevision?: number;
            requestId?: string;
        }) => appointmentsApi.cancelAppointment(appointmentId, reason, { expectedRevision, requestId }),
        onError: (error) => {
            toast.error(error instanceof Error && error.message
                ? error.message
                : 'Failed to cancel appointment.');
        },
        onSuccess: (updatedAppt) => {
            queryClient.setQueryData(appointmentKeys.detail(updatedAppt.id), updatedAppt);
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() });
        },
    });
}

function updateScheduledAppointmentCache(
    queryClient: ReturnType<typeof useQueryClient>,
    updatedAppointment: appointmentsApi.Appointment,
) {
    queryClient.setQueryData(appointmentKeys.detail(updatedAppointment.id), updatedAppointment)
    void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() })
    void queryClient.invalidateQueries({ queryKey: appointmentKeys.details() })
}

export function useRetryAppointmentGoogleSync() {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ appointmentId, expectedRevision, requestId }: {
            appointmentId: string; expectedRevision: number; requestId: string;
        }) => appointmentsApi.retryAppointmentGoogleSync(appointmentId, { expectedRevision, requestId }),
        onSuccess: (updatedAppointment) => updateScheduledAppointmentCache(queryClient, updatedAppointment),
    })
}

export function useResolveAppointmentGoogleConflict() {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ appointmentId, expectedRevision, expectedEtag, resolution, requestId }: {
            appointmentId: string;
            expectedRevision: number;
            expectedEtag: string;
            resolution: 'crm' | 'google';
            requestId: string;
        }) => appointmentsApi.resolveAppointmentGoogleConflict(appointmentId, {
            expectedRevision,
            expectedEtag,
            resolution,
            requestId,
        }),
        onSuccess: (updatedAppointment) => updateScheduledAppointmentCache(queryClient, updatedAppointment),
    })
}

export function useUpdateAppointmentLink() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            appointmentId,
            data,
        }: {
            appointmentId: string;
            data: appointmentsApi.AppointmentLinkUpdate;
        }) => appointmentsApi.updateAppointmentLink(appointmentId, data),
        onSuccess: (updatedAppt) => {
            queryClient.setQueryData(appointmentKeys.detail(updatedAppt.id), updatedAppt);
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() });
        },
    });
}

// =============================================================================
// Public Booking Hooks
// =============================================================================

export const bookingKeys = {
    all: ['booking'] as const,
    page: (slug: string) => [...bookingKeys.all, 'page', slug] as const,
    slots: (
        slug: string,
        typeId: string,
        dateStart: string,
        dateEnd?: string,
        clientTimezone?: string
    ) =>
        [
            ...bookingKeys.all,
            'slots',
            { slug, typeId, dateStart, dateEnd, clientTimezone },
        ] as const,
    manage: (orgId: string, token: string) =>
        [...bookingKeys.all, 'manage', { orgId, token }] as const,
};

export function usePublicBookingPage(publicSlug: string, enabled = true) {
    return useQuery({
        queryKey: bookingKeys.page(publicSlug),
        queryFn: () => appointmentsApi.getPublicBookingPage(publicSlug),
        enabled: enabled && !!publicSlug,
    });
}

export function useAvailableSlots(
    publicSlug: string,
    appointmentTypeId: string,
    dateStart: string,
    dateEnd?: string,
    clientTimezone?: string,
    enabled = true
) {
    return useQuery({
        queryKey: bookingKeys.slots(
            publicSlug,
            appointmentTypeId,
            dateStart,
            dateEnd,
            clientTimezone
        ),
        queryFn: () =>
            appointmentsApi.getAvailableSlots(
                publicSlug,
                appointmentTypeId,
                dateStart,
                dateEnd,
                clientTimezone
            ),
        enabled: enabled && !!publicSlug && !!appointmentTypeId && !!dateStart,
    });
}

export function useCreateBooking() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({
            publicSlug,
            data,
        }: {
            publicSlug: string;
            data: appointmentsApi.BookingCreate;
        }) => appointmentsApi.createBooking(publicSlug, data),
        onSuccess: (_createdBooking, { publicSlug }) => {
            void queryClient.invalidateQueries({ queryKey: bookingKeys.page(publicSlug) });
            void queryClient.invalidateQueries({
                queryKey: [...bookingKeys.all, 'slots'],
                exact: false,
            });
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() });
        },
    });
}

export function useAppointmentForManage(orgId: string, token: string, enabled = true) {
    return useQuery({
        queryKey: bookingKeys.manage(orgId, token),
        queryFn: () => appointmentsApi.getAppointmentForManage(orgId, token),
        enabled: enabled && !!orgId && !!token,
    })
}

export function useRescheduleByManageToken() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({
            orgId,
            token,
            scheduledStart,
        }: {
            orgId: string;
            token: string;
            scheduledStart: string;
        }) => appointmentsApi.rescheduleByManageToken(orgId, token, scheduledStart),
        onSuccess: (_updatedAppointment, { orgId, token }) => {
            void queryClient.invalidateQueries({ queryKey: bookingKeys.manage(orgId, token) })
            void queryClient.invalidateQueries({
                queryKey: [...bookingKeys.all, 'slots'],
                exact: false,
            })
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() })
        },
    })
}

export function useCancelByManageToken() {
    const queryClient = useQueryClient()

    return useMutation({
        mutationFn: ({
            orgId,
            token,
            reason,
        }: {
            orgId: string;
            token: string;
            reason?: string;
        }) => appointmentsApi.cancelByManageToken(orgId, token, reason),
        onSuccess: (_updatedAppointment, { orgId, token }) => {
            void queryClient.invalidateQueries({ queryKey: bookingKeys.manage(orgId, token) })
            void queryClient.invalidateQueries({
                queryKey: [...bookingKeys.all, 'slots'],
                exact: false,
            })
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.lists() })
        },
    })
}

const bookingPreviewKeys = {
    all: ['booking-preview'] as const,
    page: () => [...bookingPreviewKeys.all, 'page'] as const,
    slots: (
        typeId: string,
        dateStart: string,
        dateEnd?: string,
        clientTimezone?: string
    ) =>
        [
            ...bookingPreviewKeys.all,
            'slots',
            { typeId, dateStart, dateEnd, clientTimezone },
        ] as const,
};

export function useBookingPreviewPage(enabled = true) {
    return useQuery({
        queryKey: bookingPreviewKeys.page(),
        queryFn: appointmentsApi.getBookingPreviewPage,
        enabled,
    });
}

export function useBookingPreviewSlots(
    appointmentTypeId: string,
    dateStart: string,
    dateEnd?: string,
    clientTimezone?: string,
    enabled = true
) {
    return useQuery({
        queryKey: bookingPreviewKeys.slots(
            appointmentTypeId,
            dateStart,
            dateEnd,
            clientTimezone
        ),
        queryFn: () =>
            appointmentsApi.getBookingPreviewSlots(
                appointmentTypeId,
                dateStart,
                dateEnd,
                clientTimezone
            ),
        enabled: enabled && !!appointmentTypeId && !!dateStart,
    });
}

// =============================================================================
// Google Calendar Events
// =============================================================================

const calendarKeys = {
    googleEvents: (dateStart: string, dateEnd: string, timezone?: string) =>
        ['google-calendar', 'events', { dateStart, dateEnd, timezone }] as const,
};

export function useGoogleCalendarEvents(
    dateStart: string,
    dateEnd: string,
    timezone?: string,
    options?: { enabled?: boolean },
) {
    return useQuery({
        queryKey: calendarKeys.googleEvents(dateStart, dateEnd, timezone),
        queryFn: () => appointmentsApi.getGoogleCalendarEvents(dateStart, dateEnd, timezone),
        enabled: (options?.enabled ?? true) && !!dateStart && !!dateEnd,
        // Keep Google events near-real-time when users update calendars outside the app.
        staleTime: 15 * 1000,
        refetchInterval: pollingInterval(30 * 1000),
        refetchIntervalInBackground: true,
        refetchOnWindowFocus: "always",
    });
}
