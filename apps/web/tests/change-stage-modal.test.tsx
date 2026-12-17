import { describe, expect, it, vi } from "vitest"
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { ChangeStageModal } from "@/components/surrogates/ChangeStageModal"

const slotStart = new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString()
const toastError = vi.hoisted(() => vi.fn())
vi.mock("@/components/ui/toast", () => ({ toast: { error: toastError } }))
vi.mock("@/lib/hooks/use-interview-appointment", () => ({
    useInterviewSlots: () => ({ data: { slots: [{ start: slotStart, end: new Date(Date.parse(slotStart) + 30 * 60 * 1000).toISOString() }] }, isLoading: false, isFetching: false, isError: false, refetch: vi.fn() }),
}))

const stages = [
    {
        id: "stage_new_unread",
        stage_key: "new_unread",
        slug: "new_unread",
        label: "New Unread",
        color: "#3b82f6",
        order: 1,
        stage_type: "intake" as const,
        is_active: true,
    },
    {
        id: "stage_on_hold",
        stage_key: "on_hold",
        slug: "on_hold",
        label: "On-Hold",
        color: "#b4536a",
        order: 18,
        stage_type: "paused" as const,
        is_active: true,
    },
    {
        id: "stage_interview_scheduled",
        stage_key: "interview_scheduled",
        slug: "interview_scheduled",
        label: "Interview Scheduled",
        color: "#0f766e",
        order: 4,
        stage_type: "intake" as const,
        is_active: true,
    },
    {
        id: "stage_delivered",
        stage_key: "delivered",
        slug: "delivered",
        label: "Delivered",
        color: "#16a34a",
        order: 20,
        stage_type: "post_approval" as const,
        is_active: true,
    },
]

describe("ChangeStageModal", () => {
    it("renders as a centered dialog with viewport-aware scrolling", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
            />
        )

        expect(screen.queryByTestId("change-stage-sheet")).not.toBeInTheDocument()
        expect(screen.getByTestId("change-stage-dialog")).toHaveClass(
            "max-h-[calc(100dvh-2rem)]",
            "overflow-hidden"
        )
        expect(screen.getByTestId("change-stage-scroll-body")).toHaveClass("min-h-0", "overflow-y-auto")
        expect(screen.getByTestId("change-stage-actions")).toHaveClass("shrink-0", "border-t")
    })

    it("groups stages under intake, post-approval and paused headings with colour dots", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
            />
        )

        const intake = screen.getByRole("group", { name: "Intake" })
        expect(within(intake).getByRole("button", { name: /interview scheduled/i })).toBeInTheDocument()
        expect(within(screen.getByRole("group", { name: "Post-approval" })).getByRole("button", { name: /delivered/i })).toBeInTheDocument()
        expect(within(screen.getByRole("group", { name: "Paused & closed" })).getByRole("button", { name: /on-hold/i })).toBeInTheDocument()
        const dot = within(intake).getByRole("button", { name: /interview scheduled/i }).querySelector('[data-slot="stage-dot"]')
        expect(dot).toHaveStyle({ backgroundColor: "#0f766e" })
    })

    it("places the appointment card below the Effective now switch", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
                appointmentManager={<div data-testid="appointment-card">Appointment</div>}
            />
        )

        const effectiveNow = screen.getByText("Effective now")
        const card = screen.getByTestId("appointment-card")
        expect(effectiveNow.compareDocumentPosition(card) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    })

    it("requires a reason and submits follow-up months when moving to On-Hold", async () => {
        const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })

        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={onSubmit}
                onHoldFollowUpAssigneeLabel="Jane Owner"
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /on-hold/i }))

        expect(screen.getByText("Follow-up reminder")).toBeInTheDocument()
        expect(screen.getByText(/assigned to jane owner/i)).toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Save Change" })).toBeDisabled()

        fireEvent.click(screen.getByRole("button", { name: /3 months/i }))
        fireEvent.change(screen.getByLabelText(/reason/i), {
            target: { value: "Waiting for their next availability window." },
        })

        fireEvent.click(screen.getByRole("button", { name: "Save Change" }))

        await waitFor(() => {
            expect(onSubmit).toHaveBeenCalledWith({
                stage_id: "stage_on_hold",
                reason: "Waiting for their next availability window.",
                on_hold_follow_up_months: 3,
            })
        })
    })

    it("keeps the dialog open and shows the error when the stage change fails", async () => {
        const onSubmit = vi.fn().mockRejectedValue(new Error("Cannot set to Matched without an accepted Match."))
        const onOpenChange = vi.fn()
        render(
            <ChangeStageModal
                open
                onOpenChange={onOpenChange}
                stages={stages}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={onSubmit}
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /delivered/i }))
        fireEvent.click(screen.getByRole("button", { name: "Save Change" }))

        await waitFor(() => {
            expect(toastError).toHaveBeenCalledWith("Cannot set to Matched without an accepted Match.")
        })
        expect(onOpenChange).not.toHaveBeenCalled()
        expect(screen.getByTestId("change-stage-dialog")).toBeInTheDocument()
    })

    it.each(["cold_leads", "lost", "disqualified"])("requires a reason for %s", async (stageKey) => {
        const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })
        render(
            <ChangeStageModal open onOpenChange={vi.fn()}
                stages={[...stages, { id: stageKey, stage_key: stageKey, slug: "renamed",
                    label: "Selected outcome", color: "#ef4444", order: 30,
                    stage_type: "terminal", is_active: true }]}
                currentStageId="stage_new_unread" currentStageLabel="New Unread"
                onSubmit={onSubmit} />
        )
        fireEvent.click(screen.getByRole("button", { name: "Selected outcome" }))
        const save = screen.getByRole("button", { name: "Save Change" })
        expect(save).toBeDisabled()
        expect(screen.queryByText("Follow-up reminder")).not.toBeInTheDocument()
        fireEvent.change(screen.getByLabelText(/reason/i), { target: { value: "   " } })
        expect(save).toBeDisabled()
        fireEvent.change(screen.getByLabelText(/reason/i), { target: { value: "  No longer eligible  " } })
        fireEvent.click(save)
        await waitFor(() => expect(onSubmit).toHaveBeenCalledWith({
            stage_id: stageKey, reason: "No longer eligible",
        }))
    })

    it("treats the paused-from stage as a resume instead of a regression", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_on_hold"
                comparisonStageId="stage_new_unread"
                currentStageLabel="On-Hold"
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /new unread/i }))

        expect(screen.getByRole("button", { name: "Resume" })).toBeInTheDocument()
        expect(screen.queryByText(/admin approval required/i)).not.toBeInTheDocument()
    })

    it("uses stage_key semantics when the On-Hold slug is renamed", async () => {
        const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })

        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages.map((stage) =>
                    stage.id === "stage_on_hold" ? { ...stage, slug: "paused_review" } : stage
                )}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={onSubmit}
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /on-hold/i }))

        expect(screen.getByRole("button", { name: "Save Change" })).toBeDisabled()

        fireEvent.change(screen.getByLabelText(/reason/i), {
            target: { value: "Waiting for updated availability." },
        })

        fireEvent.click(screen.getByRole("button", { name: "Save Change" }))

        await waitFor(() => {
            expect(onSubmit).toHaveBeenCalledWith({
                stage_id: "stage_on_hold",
                reason: "Waiting for updated availability.",
            })
        })
    })

    it("shows delivery fields when the delivered slug is renamed", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages.map((stage) =>
                    stage.id === "stage_delivered" ? { ...stage, slug: "birth_complete" } : stage
                )}
                currentStageId="stage_new_unread"
                currentStageLabel="New Unread"
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
                deliveryFieldsEnabled
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /delivered/i }))

        const baby = screen.getByRole("group", { name: "Baby 1" })
        for (const label of ["Name", "Gender", "Weight", "Length"]) {
            expect(within(baby).getByLabelText(label)).toHaveAttribute("placeholder", "Optional")
        }
        expect(within(baby).queryByRole("button", { name: /remove/i })).not.toBeInTheDocument()
        expect(screen.getByText("These fields sync to the pregnancy tracker after delivery.")).toBeInTheDocument()
    })

    describe("delivery details", () => {
        const emma = { name: "Emma Chen", gender: "Female", weight: "7 lb 11 oz", length: "20 in" }

        function renderDelivery(initialDeliveryBabies: Array<typeof emma> | null = null) {
            const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })
            render(
                <ChangeStageModal
                    open
                    onOpenChange={vi.fn()}
                    stages={stages}
                    currentStageId="stage_new_unread"
                    currentStageLabel="New Unread"
                    onSubmit={onSubmit}
                    deliveryFieldsEnabled
                    initialDeliveryBabies={initialDeliveryBabies}
                />
            )
            fireEvent.click(screen.getByRole("button", { name: /delivered/i }))
            return onSubmit
        }

        function fill(babyNumber: number, label: string, value: string) {
            const baby = screen.getByRole("group", { name: `Baby ${babyNumber}` })
            fireEvent.change(within(baby).getByLabelText(label), { target: { value } })
        }

        async function submit(onSubmit: ReturnType<typeof vi.fn>) {
            fireEvent.click(screen.getByRole("button", { name: "Save Change" }))
            await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1))
            return onSubmit.mock.calls[0]?.[0]
        }

        it("prefills the stored babies and omits an unchanged list", async () => {
            const onSubmit = renderDelivery([emma])

            const baby = screen.getByRole("group", { name: "Baby 1" })
            expect(within(baby).getByLabelText("Name")).toHaveValue("Emma Chen")
            expect(within(baby).getByLabelText("Length")).toHaveValue("20 in")

            const payload = await submit(onSubmit)
            expect(payload).toEqual({ stage_id: "stage_delivered" })
        })

        it("omits the list when nothing is stored and nothing is entered", async () => {
            const onSubmit = renderDelivery(null)

            fill(1, "Name", "   ")
            const payload = await submit(onSubmit)
            expect(payload).not.toHaveProperty("delivery_babies")
        })

        it("sends an edited list", async () => {
            const onSubmit = renderDelivery([emma])

            fill(1, "Weight", " 7 lb 12 oz ")
            const payload = await submit(onSubmit)
            expect(payload.delivery_babies).toEqual([{ ...emma, weight: "7 lb 12 oz" }])
        })

        it("sends two babies, trimmed, and drops an empty one", async () => {
            const onSubmit = renderDelivery(null)

            fill(1, "Name", "  Emma Chen ")
            fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
            fill(2, "Gender", "Male")
            fill(2, "Length", "19.5 in")
            fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
            expect(screen.getByRole("group", { name: "Baby 3" })).toBeInTheDocument()

            const payload = await submit(onSubmit)
            expect(payload.delivery_babies).toEqual([
                { name: "Emma Chen", gender: null, weight: null, length: null },
                { name: null, gender: "Male", weight: null, length: "19.5 in" },
            ])
        })

        it("removes a later baby before submit", async () => {
            const onSubmit = renderDelivery([emma, { ...emma, name: "Noah Chen", gender: "Male" }])

            const second = screen.getByRole("group", { name: "Baby 2" })
            expect(within(second).getByLabelText("Name")).toHaveValue("Noah Chen")
            fireEvent.click(within(second).getByRole("button", { name: /remove/i }))
            expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument()

            const payload = await submit(onSubmit)
            expect(payload.delivery_babies).toEqual([emma])
        })

        it("adds groups up to six", () => {
            renderDelivery(null)

            for (let i = 0; i < 5; i += 1) {
                fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
            }
            expect(screen.getByRole("group", { name: "Baby 6" })).toBeInTheDocument()
            expect(within(screen.getByRole("group", { name: "Baby 6" })).getByRole("button", { name: /remove/i })).toHaveTextContent("Remove")
            expect(screen.queryByRole("button", { name: "Add baby" })).not.toBeInTheDocument()
        })
    })

    it("shows approval copy for regressions without self-approval capability", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_delivered"
                currentStageLabel="Delivered"
                onSubmit={vi.fn().mockResolvedValue({ status: "pending_approval" })}
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /new unread/i }))

        expect(screen.getByText("Admin Approval Required")).toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Request Approval" })).toBeInTheDocument()
    })

    it("shows immediate-apply copy for regressions with self-approval capability", () => {
        render(
            <ChangeStageModal
                open
                onOpenChange={vi.fn()}
                stages={stages}
                currentStageId="stage_delivered"
                currentStageLabel="Delivered"
                canSelfApproveRegression
                onSubmit={vi.fn().mockResolvedValue({ status: "applied" })}
            />
        )

        fireEvent.click(screen.getByRole("button", { name: /new unread/i }))

        expect(screen.getByText("Earlier Stage Change")).toBeInTheDocument()
        expect(
            screen.getByText(/you can apply this earlier stage change immediately/i)
        ).toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Save Change" })).toBeInTheDocument()
        expect(screen.queryByText("Admin Approval Required")).not.toBeInTheDocument()
    })

    it("schedules an interview from a selected available slot", async () => {
        const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })
        render(<ChangeStageModal open onOpenChange={vi.fn()} stages={stages}
            surrogateId="surrogate-1" currentStageId="stage_new_unread"
            currentStageLabel="New Unread" onSubmit={onSubmit} />)
        fireEvent.click(screen.getByRole("button", { name: /interview scheduled/i }))
        expect(screen.getByRole("region", { name: "Interview appointment" })).toBeInTheDocument()
        expect(screen.getByTestId("change-stage-dialog")).toHaveAttribute("data-size", "2xl")
        expect(screen.getByRole("button", { name: "Save Change" })).toBeDisabled()
        const slot = screen.getByRole("group", { name: "Available times" }).querySelector("button")
        expect(slot).not.toBeNull()
        fireEvent.click(slot!)
        fireEvent.click(screen.getByRole("button", { name: "Save Change" }))
        await waitFor(() => expect(onSubmit).toHaveBeenCalledWith({
            stage_id: "stage_interview_scheduled",
            interview_scheduled_at: slotStart,
        }))
    })

    it("requires a reason for a custom interview time", async () => {
        const onSubmit = vi.fn().mockResolvedValue({ status: "applied" })
        render(<ChangeStageModal open onOpenChange={vi.fn()} stages={stages}
            surrogateId="surrogate-1" currentStageId="stage_new_unread"
            currentStageLabel="New Unread" onSubmit={onSubmit} />)
        fireEvent.click(screen.getByRole("button", { name: /interview scheduled/i }))
        fireEvent.click(screen.getByRole("button", { name: "Choose a time outside availability" }))
        const value = new Date(Date.now() + 4 * 24 * 60 * 60 * 1000)
        const local = new Date(value.getTime() - value.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
        fireEvent.change(screen.getByLabelText(/Date and time/), { target: { value: local } })
        expect(screen.getByRole("button", { name: "Save Change" })).toBeDisabled()
        fireEvent.change(screen.getByLabelText(/Reason/), { target: { value: "Staff requested a custom time" } })
        fireEvent.click(screen.getByRole("button", { name: "Save Change" }))
        await waitFor(() => expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({
            override_availability: true,
            override_reason: "Staff requested a custom time",
        })))
    })
})
