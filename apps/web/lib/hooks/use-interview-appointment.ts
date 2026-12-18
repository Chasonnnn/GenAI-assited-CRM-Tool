import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import * as appointmentApi from "@/lib/api/interview-appointment"
import { surrogateKeys } from "@/lib/hooks/use-surrogates"
import { appointmentKeys } from "@/lib/hooks/use-appointments"
import { pollingInterval } from "@/lib/query-polling"

export const interviewAppointmentKeys = {
    detail: surrogateKeys.interviewAppointment,
    slots: (surrogateId: string, date: string, timezone: string) => ["interview-slots", surrogateId, date, timezone] as const,
    // Nested under the slot prefix so booking invalidates open days with the slots.
    openDays: (surrogateId: string, dateStart: string, dateEnd: string, timezone: string) =>
        ["interview-slots", surrogateId, "open-days", dateStart, dateEnd, timezone] as const,
}

export function useInterviewOpenDays(surrogateId: string, dateStart: string, dateEnd: string, timezone: string, enabled = true) {
    return useQuery({
        queryKey: interviewAppointmentKeys.openDays(surrogateId, dateStart, dateEnd, timezone),
        queryFn: () => appointmentApi.getInterviewOpenDays(surrogateId, dateStart, dateEnd, timezone),
        enabled: enabled && Boolean(surrogateId && dateStart && dateEnd && timezone),
        retry: false,
        staleTime: 15_000,
    })
}

export function useInterviewSlots(surrogateId: string, date: string, timezone: string, enabled = true) {
    return useQuery({
        queryKey: interviewAppointmentKeys.slots(surrogateId, date, timezone),
        queryFn: () => appointmentApi.getInterviewSlots(surrogateId, date, timezone),
        enabled: enabled && Boolean(surrogateId && date && timezone),
        retry: false,
        staleTime: 15_000,
    })
}

export function useInterviewAppointment(surrogateId: string) {
    return useQuery({
        queryKey: interviewAppointmentKeys.detail(surrogateId),
        queryFn: () => appointmentApi.getInterviewAppointment(surrogateId),
        enabled: Boolean(surrogateId),
        retry: false,
        refetchInterval: pollingInterval((query) =>
            (query.state.data?.appointment?.scheduling?.google_sync.state
                ?? query.state.data?.external_sync_status) === "pending"
                ? 2_000
                : 30_000),
    })
}

export function useManageInterviewAppointment(surrogateId: string) {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (payload: appointmentApi.ManageInterviewAppointmentPayload) =>
            appointmentApi.manageInterviewAppointment(surrogateId, payload),
        onSuccess: (state) => {
            queryClient.setQueryData(interviewAppointmentKeys.detail(surrogateId), state)
            for (const key of [
                surrogateKeys.detail(surrogateId), surrogateKeys.activity(surrogateId),
                surrogateKeys.history(surrogateId), surrogateKeys.lists(), ["interviews", surrogateId],
                appointmentKeys.all,
                ["interview-slots", surrogateId],
            ]) void queryClient.invalidateQueries({ queryKey: key })
        },
        onError: () => {
            void queryClient.invalidateQueries({ queryKey: interviewAppointmentKeys.detail(surrogateId) })
            void queryClient.invalidateQueries({ queryKey: surrogateKeys.detail(surrogateId) })
        },
    })
}

export function useRetryInterviewAppointmentGoogleSync(surrogateId: string) {
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (expectedAppointmentId: string) =>
            appointmentApi.retryInterviewAppointmentGoogleSync(surrogateId, expectedAppointmentId),
        onSuccess: (state) => {
            queryClient.setQueryData(interviewAppointmentKeys.detail(surrogateId), state)
            void queryClient.invalidateQueries({ queryKey: appointmentKeys.all })
        },
        onError: () => {
            void queryClient.invalidateQueries({ queryKey: interviewAppointmentKeys.detail(surrogateId) })
        },
    })
}
