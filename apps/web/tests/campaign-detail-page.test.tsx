import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react"
import { useQuery } from "@tanstack/react-query"
import { toast } from "@/components/ui/toast"
import type { Campaign } from "@/lib/api/campaigns"
import { ApiError } from "@/lib/api"

vi.mock("@tanstack/react-query", async (importOriginal) => {
    const actual = await importOriginal<typeof import("@tanstack/react-query")>()
    return { ...actual, useQuery: vi.fn() }
})

import CampaignDetailPage from "../app/(app)/automation/campaigns/[id]/page.client"

const mockPush = vi.fn()
const mockUseRunRecipients = vi.fn()
const mockUpdateCampaign = vi.fn()
const mockDeleteCampaign = vi.fn()
const mockSendCampaign = vi.fn()
const mockPublishCampaign = vi.fn()
let mockCampaignError: Error | null = null
let mockStatusesLoading = false
let mockStatusGroups = false
let mockSearchParams = new URLSearchParams()
let mockPreviewData: {
    total_count: number
    sample_recipients: Array<{
        entity_type: string
        entity_id: string
        email: string | null
        phone_last4: string | null
        name: string | null
        stage: string | null
    }>
} = { total_count: 0, sample_recipients: [] }
let mockCampaignData: Campaign = {
    scope: "org" as "personal" | "org",
    can_edit: true, can_send: true, can_publish: false,
    proposed_by_name: null as string | null,
    id: "camp1",
    name: "Test Campaign",
    description: null as string | null,
    channel: "email" as "email" | "messaging",
    email_template_id: "tmpl1",
    email_template_name: "Original Template",
    message_template_version_id: null as string | null,
    message_template_name: null as string | null,
    recipient_type: "case",
    include_unsubscribed: false,
    filter_criteria: {} as Record<string, unknown>,
    scheduled_at: null as string | null,
    status: "completed",
    created_by_user_id: null,
    created_by_name: null,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    total_recipients: 10,
    sent_count: 8,
    delivered_count: 8,
    failed_count: 2,
    skipped_count: 0,
    opened_count: 0,
    clicked_count: 0,
}

vi.mock("next/link", () => ({
    default: ({ children, href }: { children: React.ReactNode; href: string }) => (
        <a href={href}>{children}</a>
    ),
}))

vi.mock("next/navigation", () => ({
    useParams: () => ({ id: "camp1" }),
    useRouter: () => ({ push: mockPush }),
    useSearchParams: () => mockSearchParams,
}))

vi.mock("@/lib/hooks/use-campaigns", () => ({
    useCampaign: () => ({
        data: mockCampaignError ? undefined : mockCampaignData,
        isLoading: false,
        error: mockCampaignError,
        isFetching: false,
        refetch: vi.fn(),
    }),
    useCampaignForEdit: () => ({ data: mockCampaignData, isError: false, refetch: vi.fn() }),
    useCampaignRuns: () => ({
        data: [
            {
                id: "run1",
                campaign_id: "camp1",
                started_at: new Date().toISOString(),
                completed_at: null,
                status: "failed",
                error_message: null,
                total_count: 10,
                sent_count: 8,
                failed_count: 2,
                skipped_count: 0,
                opened_count: 0,
                clicked_count: 0,
            },
        ],
    }),
    useCampaignPreview: () => ({
        data: mockPreviewData,
        isLoading: false,
        refetch: vi.fn(),
    }),
    useRunRecipients: (campaignId: string, runId: string, params?: { status?: string; limit?: number }) =>
        mockUseRunRecipients(campaignId, runId, params),
    useDeleteCampaign: () => ({ mutateAsync: mockDeleteCampaign, isPending: false }),
    usePublishCampaign: () => ({ mutate: mockPublishCampaign, isPending: false }),
    useDuplicateCampaign: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useCancelCampaign: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useSendCampaign: () => ({ mutateAsync: mockSendCampaign, isPending: false }),
    useUpdateCampaign: () => ({ mutateAsync: mockUpdateCampaign, isPending: false }),
    useRetryFailedCampaignRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
}))

vi.mock("@/lib/hooks/use-email-templates", () => ({
    useEmailTemplate: () => ({ data: { subject: "Hello", body: "Body" } }),
    useEmailTemplates: () => ({
        data: [
            { id: "tmpl1", name: "Original Template" },
            { id: "tmpl2", name: "Updated Template" },
        ],
    }),
}))

vi.mock("@/lib/api/twilio", () => ({
    listMessagingTemplates: () => Promise.resolve([
        {
            id: "msg-tmpl-1",
            template_key: "promo-update",
            version: 1,
            name: "Promotional Update",
            purpose: "promotional",
            body: "A messaging campaign body",
            status: "published",
            is_enrollment_confirmation: false,
            content_classification: "no_phi",
        },
    ]),
}))

vi.mock("@/lib/hooks/use-metadata", () => ({
    useIntendedParentStatuses: () => ({
        data: mockStatusesLoading ? undefined : {
            statuses: [
                {
                    id: "stage-new",
                    value: "new",
                    label: "New",
                    stage_key: "new",
                    stage_slug: "new",
                    stage_type: "intake",
                    color: "#3B82F6",
                    order: 1,
                },
                {
                    id: "stage-ready",
                    value: "ready_to_match",
                    label: "Ready",
                    stage_key: "ready_to_match",
                    stage_slug: "ready-to-match",
                    stage_type: mockStatusGroups ? "post_approval" : "intake",
                    color: "#22C55E",
                    order: 2,
                },
            ],
        },
    }),
}))

/** The last update must keep the saved audience, so its keys are absent. */
const expectNoAudience = () => {
    const { data } = mockUpdateCampaign.mock.lastCall![0]
    expect(data).not.toHaveProperty("filter_criteria")
    expect(data).not.toHaveProperty("recipient_type")
    expect(data).not.toHaveProperty("include_unsubscribed")
}

describe("CampaignDetailPage", () => {
    beforeEach(() => {
        vi.mocked(useQuery).mockImplementation((options) => ({
            data:
                Array.isArray(options.queryKey) && options.queryKey[0] === "messaging-templates"
                    ? [
                          {
                              id: "msg-tmpl-1",
                              template_key: "promo-update",
                              version: 1,
                              name: "Promotional Update",
                              purpose: "promotional",
                              body: "A messaging campaign body",
                              status: "published",
                              is_enrollment_confirmation: false,
                              content_classification: "no_phi",
                          },
                      ]
                    : null,
            isLoading: false,
            error: null,
            refetch: vi.fn(),
        // The shared test setup intentionally uses a lightweight React Query mock.
        }) as never)
        mockSearchParams = new URLSearchParams()
        mockCampaignData = {
            scope: "org", can_edit: true, can_send: true, can_publish: false, proposed_by_name: null,
            id: "camp1",
            name: "Test Campaign",
            description: null,
            channel: "email",
            email_template_id: "tmpl1",
            email_template_name: "Original Template",
            message_template_version_id: null,
            message_template_name: null,
            recipient_type: "case",
            include_unsubscribed: false,
            filter_criteria: {},
            scheduled_at: null,
            status: "completed",
            created_by_user_id: null,
            created_by_name: null,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            total_recipients: 10,
            sent_count: 8,
            delivered_count: 8,
            failed_count: 2,
            skipped_count: 0,
            opened_count: 0,
            clicked_count: 0,
        }
        mockPublishCampaign.mockReset()
        mockUpdateCampaign.mockReset()
        mockUpdateCampaign.mockResolvedValue({})
        mockDeleteCampaign.mockReset()
        mockDeleteCampaign.mockResolvedValue({})
        mockSendCampaign.mockReset()
        mockSendCampaign.mockResolvedValue({ run_id: "run2" })
        mockCampaignError = null
        mockStatusesLoading = false
        mockStatusGroups = false
        mockUseRunRecipients.mockReturnValue({ data: [] })
        mockPreviewData = { total_count: 0, sample_recipients: [] }
    })

    it("shows Failed tab and requests failed recipients on selection", async () => {
        render(<CampaignDetailPage />)

        expect(screen.getByRole("tab", { name: /Failed/i })).toBeInTheDocument()

        fireEvent.click(screen.getByRole("tab", { name: /Failed/i }))

        await waitFor(() => {
            expect(mockUseRunRecipients).toHaveBeenLastCalledWith(
                "camp1",
                "run1",
                expect.objectContaining({ status: "failed" })
            )
        })
    })

    it("saves edits using the current campaign draft", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            name: "Draft Campaign",
            description: "Existing description",
            status: "draft",
            filter_criteria: {
                stage_ids: ["stage-new"],
                states: ["CA"],
            },
            include_unsubscribed: false,
        }

        render(<CampaignDetailPage />)

        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))

        expect(screen.getByLabelText(/campaign name/i)).toHaveValue("Draft Campaign")
        expect(screen.getByLabelText(/description/i)).toHaveValue("Existing description")

        fireEvent.change(screen.getByLabelText(/campaign name/i), {
            target: { value: "Updated Campaign" },
        })
        fireEvent.change(screen.getByLabelText(/description/i), {
            target: { value: "Updated description" },
        })
        fireEvent.click(screen.getByRole("checkbox", { name: /include unsubscribed recipients/i }))

        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))

        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: {
                    name: "Updated Campaign",
                    description: "Updated description",
                    email_template_id: "tmpl1",
                    include_unsubscribed: true,
                },
            })
        })
    })

    it("keeps the status filter when an intended parent campaign is edited", async () => {
        // The API stores stage ids and keys, never the slugs.
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: { stage_ids: ["stage-new"], stage_keys: ["new"] },
        }

        render(<CampaignDetailPage />)
        expect(screen.getAllByText("New").length).toBeGreaterThan(0)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.getByRole("checkbox", { name: "New" })).toBeChecked()
        fireEvent.click(screen.getByRole("checkbox", { name: "Ready" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))

        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: expect.objectContaining({
                    recipient_type: "intended_parent",
                    filter_criteria: { stage_ids: ["stage-new", "stage-ready"] },
                }),
            })
        })
    })

    it("needs a new choice for an older status filter that selects no status", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            // The saved ids and slugs have no status in common, so the campaign selects nobody.
            filter_criteria: { stage_slugs: ["ready"], stage_ids: ["stage-new"] },
            selected_stage_ids: [],
            unresolved_stage_slugs: [],
        }

        const { unmount } = render(<CampaignDetailPage />)
        expect(screen.getByText("No matching status")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.getByText("1 selected")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        expect(mockUpdateCampaign).not.toHaveBeenCalled()

        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("checkbox", { name: "New" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: { stage_ids: ["stage-new"] } }),
            })
        })

        unmount()
        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getAllByRole("button", { name: "Clear" })[0]!)
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: {} }),
            })
        })
    })

    it("shows the current statuses of an older slug filter", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: { stage_slugs: ["ready-to-match"] },
            selected_stage_ids: ["stage-ready"],
            unresolved_stage_slugs: [],
        }

        render(<CampaignDetailPage />)
        expect(screen.getAllByText("Ready").length).toBeGreaterThan(0)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.getByRole("checkbox", { name: "Ready" })).toBeChecked()
        expect(screen.getByRole("checkbox", { name: "New" })).not.toBeChecked()
    })

    it("replaces a removed status when a current status is selected", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: { stage_ids: ["stage-removed"], stage_keys: ["removed"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: "New" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: { stage_ids: ["stage-new"] } }),
            })
        })
    })

    it("does not empty the filter when only a removed status is left", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: { stage_ids: ["stage-removed", "stage-new"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: "New" }))
        expect(screen.getByText("1 selected")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: { stage_ids: ["stage-removed"] } }),
            })
        })
    })

    describe("intended parent filter with a removed status", () => {
        const openEditor = (stageIds: string[]) => {
            mockCampaignData = {
                ...mockCampaignData,
                status: "draft",
                recipient_type: "intended_parent",
                filter_criteria: { stage_ids: stageIds },
            }
            const view = render(<CampaignDetailPage />)
            fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
            return view
        }
        const toggle = (name: string) => fireEvent.click(screen.getByRole("checkbox", { name }))
        const clearStatuses = () => fireEvent.click(screen.getAllByRole("button", { name: "Clear" })[0]!)
        const chooseRecipientType = async (name: string) => {
            fireEvent.click(screen.getByRole("combobox", { name: "Recipient type" }))
            fireEvent.mouseMove(await screen.findByRole("option", { name }))
            fireEvent.click(screen.getByRole("option", { name }))
            await waitFor(() =>
                expect(screen.getByRole("combobox", { name: "Recipient type" })).toHaveTextContent(name),
            )
        }
        const expectSaved = async (filterCriteria: Record<string, unknown>) => {
            fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
            await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: expect.objectContaining({
                    recipient_type: "intended_parent",
                    filter_criteria: filterCriteria,
                }),
            })
        }

        const expectFilterNotSent = async () => {
            fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
            await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
            expectNoAudience()
        }

        it("keeps the removed status when one current status is unticked", async () => {
            openEditor(["stage-removed", "stage-new", "stage-ready"])
            toggle("New")
            await expectSaved({ stage_ids: ["stage-removed", "stage-ready"] })
        })

        it("keeps the removed status when every current status is unticked", async () => {
            openEditor(["stage-removed", "stage-new", "stage-ready"])
            toggle("New")
            toggle("Ready")
            expect(screen.getByText("1 selected")).toBeInTheDocument()
            await expectSaved({ stage_ids: ["stage-removed"] })
        })

        it("replaces the removed status when a current status is ticked", async () => {
            openEditor(["stage-removed", "stage-new"])
            toggle("Ready")
            await expectSaved({ stage_ids: ["stage-new", "stage-ready"] })
        })

        it("restores the removed status when the replacement is unticked", async () => {
            openEditor(["stage-removed"])
            toggle("New")
            toggle("New")
            expect(screen.getByText("1 selected")).toBeInTheDocument()
            await expectFilterNotSent()
        })

        it("restores the removed status when Select all is unticked", async () => {
            openEditor(["stage-removed"])
            fireEvent.click(screen.getAllByRole("button", { name: "Select all" })[0]!)
            toggle("New")
            toggle("Ready")
            expect(screen.getByText("1 selected")).toBeInTheDocument()
            await expectFilterNotSent()
        })

        it.each(["Select all", "Intake"])("keeps the removed status when %s ticks nothing new", async (button) => {
            mockStatusGroups = true
            openEditor(["stage-removed", "stage-new", ...(button === "Select all" ? ["stage-ready"] : [])])
            fireEvent.click(screen.getAllByRole("button", { name: button })[0]!)
            toggle("California")
            await expectSaved({
                stage_ids: ["stage-removed", "stage-new", ...(button === "Select all" ? ["stage-ready"] : [])],
                states: ["CA"],
            })
        })

        it("replaces the removed status when a group button ticks a current status", async () => {
            mockStatusGroups = true
            openEditor(["stage-removed", "stage-ready"])
            fireEvent.click(screen.getByRole("button", { name: "Intake" }))
            await expectSaved({ stage_ids: ["stage-new"] })
        })

        it("empties the filter on Clear", async () => {
            openEditor(["stage-removed", "stage-new"])
            clearStatuses()
            await expectSaved({})
        })

        it("empties the filter on Clear after the replacement is ticked", async () => {
            openEditor(["stage-removed"])
            toggle("New")
            clearStatuses()
            await expectSaved({})
        })

        it("does not restore the removed status after Clear", async () => {
            openEditor(["stage-removed"])
            clearStatuses()
            toggle("New")
            toggle("New")
            await expectSaved({})
        })

        it("keeps the filter when it is saved while the statuses load", async () => {
            mockStatusesLoading = true
            openEditor(["stage-removed", "stage-new"])
            expect(screen.queryByRole("checkbox", { name: "New" })).not.toBeInTheDocument()
            toggle("California")
            await expectSaved({ stage_ids: ["stage-removed", "stage-new"], states: ["CA"] })
        })

        it("keeps the removed status when the statuses load after the dialog opens", async () => {
            mockStatusesLoading = true
            const { rerender } = openEditor(["stage-removed", "stage-new", "stage-ready"])
            mockStatusesLoading = false
            rerender(<CampaignDetailPage />)
            toggle("New")
            toggle("Ready")
            await expectSaved({ stage_ids: ["stage-removed"] })
        })

        it("restores the saved filter when the recipient type changes and changes back", async () => {
            openEditor(["stage-removed", "stage-new"])
            await chooseRecipientType("Surrogates")
            expect(screen.getByText("All stages included")).toBeInTheDocument()
            await chooseRecipientType("Intended Parents")
            expect(screen.getByText("2 selected")).toBeInTheDocument()
            await expectFilterNotSent()
        })

        it("sends the new recipient type with its filter", async () => {
            openEditor(["stage-new"])
            await chooseRecipientType("Surrogates")
            fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
            await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: expect.objectContaining({ recipient_type: "case", filter_criteria: {} }),
            })
        })

        it("keeps an older filter when its replacement is unticked", async () => {
            mockCampaignData = {
                ...mockCampaignData,
                status: "draft",
                recipient_type: "intended_parent",
                filter_criteria: { stage_slugs: ["removed"] },
                selected_stage_ids: [],
                unresolved_stage_slugs: ["removed"],
            }
            render(<CampaignDetailPage />)
            fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
            toggle("New")
            toggle("New")
            expect(screen.getByText("1 selected")).toBeInTheDocument()
            await expectFilterNotSent()
        })
    })

    describe("older slug filter with current and removed statuses", () => {
        const openEditor = (current: Array<"new" | "ready">) => {
            const slugs = { new: "new", ready: "ready-to-match" }
            mockCampaignData = {
                ...mockCampaignData,
                status: "draft",
                recipient_type: "intended_parent",
                filter_criteria: { stage_slugs: ["removed", ...current.map((name) => slugs[name])] },
                selected_stage_ids: current.map((name) => `stage-${name}`),
                unresolved_stage_slugs: ["removed"],
            }
            render(<CampaignDetailPage />)
            fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        }
        const toggle = (name: string) => fireEvent.click(screen.getByRole("checkbox", { name }))
        const save = () => fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        const expectSaved = async (filterCriteria: Record<string, unknown>) => {
            save()
            await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: filterCriteria }),
            })
        }

        it("blocks the save when the last current status is unticked", async () => {
            const showError = vi.spyOn(toast, "error")
            openEditor(["ready"])
            toggle("Ready")
            expect(screen.getByText("1 selected")).toBeInTheDocument()
            save()
            expect(showError).toHaveBeenCalledWith(
                "The saved status filter matches no current status. Clear it or select a status.",
            )
            expect(mockUpdateCampaign).not.toHaveBeenCalled()
            showError.mockRestore()

            toggle("New")
            await expectSaved({ stage_ids: ["stage-new"] })
        })

        it("saves only the current status that stays ticked", async () => {
            openEditor(["new", "ready"])
            toggle("New")
            await expectSaved({ stage_ids: ["stage-ready"] })
        })

        it("saves only the current statuses when the state filter changes", async () => {
            openEditor(["ready"])
            expect(screen.queryByText("No matching status")).not.toBeInTheDocument()
            toggle("California")
            await expectSaved({ stage_ids: ["stage-ready"], states: ["CA"] })
        })

        it("empties the filter on Clear", async () => {
            openEditor(["ready"])
            fireEvent.click(screen.getAllByRole("button", { name: "Clear" })[0]!)
            await expectSaved({})
        })
    })

    it.each([
        { stage_slugs: ["new"] },
        { stage_slugs: ["ready-to-match"], stage_ids: ["stage-new"] },
    ])("needs a new choice for slugs that the API does not resolve: %o", async (filterCriteria) => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: filterCriteria,
        }

        const { unmount } = render(<CampaignDetailPage />)
        expect(screen.getByText("No matching status")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.getByText("1 selected")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        expect(mockUpdateCampaign).not.toHaveBeenCalled()

        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("checkbox", { name: "New" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: { stage_ids: ["stage-new"] } }),
            })
        })

        unmount()
        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getAllByRole("button", { name: "Clear" })[0]!)
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: {} }),
            })
        })
    })

    it.each([
        ["intended_parent", "The saved status filter matches no current status. Clear it or select a status."],
        ["case", "Failed to update campaign"],
        ["egg_donor", "Failed to update campaign"],
        ["sperm_donor", "Failed to update campaign"],
    ] as const)("shows the refused stage filter message for %s", async (recipientType, message) => {
        const showError = vi.spyOn(toast, "error")
        mockUpdateCampaign.mockRejectedValue(
            new ApiError(400, "Bad Request", "Stage filter not found in pipeline"),
        )
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: recipientType,
            filter_criteria: { stage_ids: ["stage-removed"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => expect(showError).toHaveBeenCalledWith(message))
        showError.mockRestore()
    })

    it("does not claim that no status is current when the statuses did not load", async () => {
        const showError = vi.spyOn(toast, "error")
        mockUpdateCampaign.mockRejectedValue(
            new ApiError(400, "Bad Request", "Stage filter not found in pipeline"),
        )
        mockStatusesLoading = true
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: { stage_ids: ["stage-removed", "stage-new"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() =>
            expect(showError).toHaveBeenCalledWith(
                "This filter includes a removed status. Clear it and select the statuses again.",
            ),
        )
        showError.mockRestore()
    })

    it.each(["case", "egg_donor"] as const)(
        "keeps a removed stage of a %s campaign when a checkbox changes",
        async (recipientType) => {
            const stage = (id: string, label: string) => ({
                id,
                label,
                color: "#7C3AED",
                stage_key: id,
                stage_type: "intake",
                is_active: true,
            })
            vi.mocked(useQuery).mockImplementation(({ queryKey }) => ({
                data: queryKey[0] === "defaultPipeline"
                    ? { stages: [stage("stage-1", "First"), stage("stage-2", "Second")] }
                    : null,
                isLoading: false,
                error: null,
                refetch: vi.fn(),
            }) as never)
            mockCampaignData = {
                ...mockCampaignData,
                status: "draft",
                recipient_type: recipientType,
                filter_criteria: { stage_ids: ["stage-removed", "stage-1"] },
            }

            render(<CampaignDetailPage />)
            fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
            fireEvent.click(screen.getByRole("checkbox", { name: "Second" }))
            fireEvent.click(screen.getByRole("checkbox", { name: "First" }))
            fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
            await waitFor(() => {
                expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                    id: "camp1",
                    data: expect.objectContaining({
                        filter_criteria: { stage_ids: ["stage-removed", "stage-2"] },
                    }),
                })
            })
        },
    )

    it.each([
        ["case", { stage_ids: ["stage-removed"], states: ["CA"] }],
        ["egg_donor", { stage_ids: ["stage-removed"], states: ["CA"] }],
        ["sperm_donor", { stage_ids: ["stage-removed"], states: ["CA"] }],
        ["intended_parent", { stage_ids: ["stage-removed", "stage-new"], states: ["CA"] }],
        ["intended_parent", { stage_slugs: ["removed"] }],
        ["case", { stage_slugs: ["older-stage"] }],
    ] as const)("does not send the audience of a %s campaign that is only renamed: %o", async (recipientType, criteria) => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: recipientType,
            filter_criteria: criteria as unknown as Campaign["filter_criteria"],
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.change(screen.getByLabelText(/campaign name/i), { target: { value: "Renamed" } })
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
        expect(mockUpdateCampaign.mock.lastCall![0].data.name).toBe("Renamed")
        expectNoAudience()
    })

    it.each(["case", "egg_donor", "sperm_donor", "intended_parent"] as const)(
        "sends the empty filter of a %s campaign after Clear",
        async (recipientType) => {
            mockCampaignData = {
                ...mockCampaignData,
                status: "draft",
                recipient_type: recipientType,
                filter_criteria: { stage_ids: ["stage-1"], states: ["CA"] },
            }

            render(<CampaignDetailPage />)
            fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
            for (const clear of screen.getAllByRole("button", { name: "Clear" })) fireEvent.click(clear)
            fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
            await waitFor(() => {
                expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                    id: "camp1",
                    data: expect.objectContaining({ recipient_type: recipientType, filter_criteria: {} }),
                })
            })
        },
    )

    it.each([
        ["case", { stage_slugs: ["older-stage"] }],
        ["case", {}],
        ["intended_parent", {}],
    ] as const)("sends the empty filter of a %s campaign when Clear is pressed with nothing ticked: %o", async (recipientType, criteria) => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: recipientType,
            filter_criteria: criteria as unknown as Campaign["filter_criteria"],
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        const clear = screen.getAllByRole("button", { name: "Clear" })[0]!
        expect(clear).toBeEnabled()
        fireEvent.click(clear)
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ recipient_type: recipientType, filter_criteria: {} }),
            })
        })
    })

    it.each([
        { opened: {}, clicks: ["New", "Clear"], sent: {} },
        { opened: { stage_ids: ["stage-new"] }, clicks: ["Clear", "New"], sent: { stage_ids: ["stage-new"] } },
    ])("sends the selection that is left after Clear: $clicks", async ({ opened, clicks, sent }) => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "intended_parent",
            filter_criteria: opened,
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        for (const name of clicks) {
            fireEvent.click(
                name === "Clear"
                    ? screen.getAllByRole("button", { name })[0]!
                    : screen.getByRole("checkbox", { name }),
            )
        }
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: sent }),
            })
        })
    })

    it("sends the unsubscribed option without the filter when the user turns it off", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            include_unsubscribed: true,
            filter_criteria: { states: ["CA"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: /include unsubscribed recipients/i }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
        const { data } = mockUpdateCampaign.mock.lastCall![0]
        expect(data.include_unsubscribed).toBe(false)
        expect(data).not.toHaveProperty("filter_criteria")
        expect(data).not.toHaveProperty("recipient_type")
    })

    it("keeps the stage ids of a surrogate campaign that also has an older slug", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
            recipient_type: "case",
            filter_criteria: { stage_ids: ["stage1"], stage_slugs: ["removed-stage"] },
        }

        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.click(screen.getByRole("checkbox", { name: "California" }))
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenLastCalledWith({
                id: "camp1",
                data: expect.objectContaining({ filter_criteria: { stage_ids: ["stage1"], states: ["CA"] } }),
            })
        })
    })

    it("preserves an in-progress campaign edit when equivalent campaign data rerenders", () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
        }

        const { rerender } = render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        fireEvent.change(screen.getByLabelText(/campaign name/i), {
            target: { value: "Unsaved campaign name" },
        })

        mockCampaignData = { ...mockCampaignData }
        rerender(<CampaignDetailPage />)

        expect(screen.getByLabelText(/campaign name/i)).toHaveValue("Unsaved campaign name")
    })

    it("auto-opens the requested edit dialog once and lets the user cancel it", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            status: "draft",
        }
        mockSearchParams = new URLSearchParams("edit=1")

        render(<CampaignDetailPage />)

        expect(await screen.findByRole("heading", { name: "Edit Campaign" })).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))

        await waitFor(() => {
            expect(screen.queryByRole("heading", { name: "Edit Campaign" })).not.toBeInTheDocument()
        })
    })

    it("edits messaging campaigns with promotional templates and no unsubscribe bypass", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            channel: "messaging",
            email_template_id: null,
            email_template_name: null,
            message_template_version_id: "msg-tmpl-1",
            message_template_name: "Promotional Update",
            status: "draft",
        }

        render(<CampaignDetailPage />)

        expect(await screen.findByText("Messaging Template")).toBeInTheDocument()
        expect(await screen.findByText("A messaging campaign body")).toBeInTheDocument()
        expect(screen.queryByText("Opened")).not.toBeInTheDocument()

        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.queryByRole("checkbox", { name: /include unsubscribed recipients/i })).not.toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))

        await waitFor(() => {
            expect(mockUpdateCampaign).toHaveBeenCalledWith({
                id: "camp1",
                data: {
                    name: "Test Campaign",
                    description: "",
                    message_template_version_id: "msg-tmpl-1",
                },
            })
        })
    })

    it("shows, edits, and links egg donor campaign recipients with the exact pipeline", async () => {
        mockCampaignData = {
            ...mockCampaignData,
            name: "Egg donor screening",
            status: "draft",
            recipient_type: "egg_donor",
            filter_criteria: { stage_ids: ["egg-stage-1"] },
        }
        mockPreviewData = {
            total_count: 1,
            sample_recipients: [{
                entity_type: "egg_donor",
                entity_id: "donor-egg-preview",
                email: "preview@example.com",
                phone_last4: null,
                name: "Preview Donor",
                stage: "Egg Screening",
            }],
        }
        mockUseRunRecipients.mockReturnValue({
            data: [{
                id: "recipient-1",
                entity_type: "egg_donor",
                entity_id: "donor-egg-1",
                recipient_email: "maya@example.com",
                recipient_phone_last4: null,
                message_delivery_id: null,
                recipient_name: "Maya Donor",
                status: "sent",
                error: null,
                skip_reason: null,
                sent_at: "2026-08-29T12:00:00Z",
            }],
        })
        vi.mocked(useQuery).mockImplementation(({ queryKey }) => ({
            data: queryKey[0] === "defaultPipeline" && queryKey[1] === "egg_donor"
                ? {
                    stages: [{
                        id: "egg-stage-1",
                        label: "Egg Screening",
                        color: "#7C3AED",
                        stage_key: "pre_screening",
                        stage_type: "intake",
                        is_active: true,
                    }],
                }
                : null,
            isLoading: false,
            error: null,
            refetch: vi.fn(),
        }) as never)

        render(<CampaignDetailPage />)

        expect(screen.getByText("Egg Donors")).toBeInTheDocument()
        expect(screen.getAllByText("Egg Screening").length).toBeGreaterThan(0)
        expect(screen.getByRole("link", { name: "Preview Donor" })).toHaveAttribute(
            "href",
            "/donors/donor-egg-preview",
        )
        expect(screen.getByRole("link", { name: "Maya Donor" })).toHaveAttribute(
            "href",
            "/donors/donor-egg-1",
        )

        fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
        expect(screen.getByRole("combobox", { name: "Recipient type" })).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: /save changes/i }))

        await waitFor(() => expect(mockUpdateCampaign).toHaveBeenCalledTimes(1))
        expectNoAudience()
    })

    it("keeps Duplicate and Delete in the kebab and confirms delete by name", async () => {
        mockCampaignData = { ...mockCampaignData, status: "draft" }
        render(<CampaignDetailPage />)

        expect(screen.queryByRole("button", { name: "Delete" })).not.toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: "More campaign actions" }))
        expect(await screen.findByRole("menuitem", { name: "Duplicate" })).toBeInTheDocument()
        fireEvent.click(screen.getByRole("menuitem", { name: "Delete" }))

        const confirm = await screen.findByRole("alertdialog")
        expect(within(confirm).getByText("Delete Test Campaign?")).toBeInTheDocument()
        fireEvent.click(within(confirm).getByRole("button", { name: "Delete" }))

        await waitFor(() => expect(mockDeleteCampaign).toHaveBeenCalledWith("camp1"))
        await waitFor(() => expect(mockPush).toHaveBeenCalledWith("/automation/campaigns"))
    })

    it("wraps the header actions below a long name at narrow widths", () => {
        mockCampaignData = { ...mockCampaignData, status: "draft" }
        render(<CampaignDetailPage />)

        const title = screen.getByRole("heading", { level: 1, name: "Test Campaign" })
        expect(title).toHaveClass("min-w-0", "break-words")
        const actions = screen.getByRole("button", { name: "Send Now" }).parentElement
        expect(actions).toHaveClass("flex-wrap")
        const row = actions?.parentElement
        expect(row).toHaveClass("flex-wrap")
        expect(row).toContainElement(title)
        expect(actions).toContainElement(screen.getByRole("button", { name: "More campaign actions" }))
    })

    it("names the recipient count in the Send Now confirmation", async () => {
        mockCampaignData = { ...mockCampaignData, status: "draft" }
        mockPreviewData = { total_count: 12, sample_recipients: [] }
        render(<CampaignDetailPage />)

        fireEvent.click(screen.getByRole("button", { name: "Send Now" }))

        const confirm = await screen.findByRole("alertdialog")
        expect(within(confirm).getByText("Send to 12 recipients now?")).toBeInTheDocument()
        fireEvent.click(within(confirm).getByRole("button", { name: "Send now" }))
        await waitFor(() =>
            expect(mockSendCampaign).toHaveBeenCalledWith({ id: "camp1", sendNow: true }),
        )
    })

    it("hides manage actions and the recipient preview without campaign access", () => {
        mockCampaignData = { ...mockCampaignData, status: "draft", can_edit: false, can_send: false }
        render(<CampaignDetailPage />)

        expect(screen.queryByRole("button", { name: /^edit$/i })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Send Now" })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "More campaign actions" })).not.toBeInTheDocument()
        expect(screen.getByText("Recipient preview requires campaign access")).toBeInTheDocument()
    })

    it("shows a not-found state for a missing campaign", () => {
        mockCampaignError = new ApiError(404, "Not Found", "Campaign not found")
        render(<CampaignDetailPage />)

        expect(screen.getByRole("heading", { level: 1, name: "Campaign not found" })).toBeInTheDocument()
        expect(screen.getByRole("link", { name: "Back to Campaigns" })).toHaveAttribute(
            "href",
            "/automation/campaigns",
        )
    })

    it("shows one empty message for a campaign that has no recipients in its run", () => {
        render(<CampaignDetailPage />)

        expect(screen.getAllByText("No recipients in this run")).toHaveLength(1)
    })

    it("uses separate edit and send capabilities", () => {
        mockCampaignData = { ...mockCampaignData, status: "draft", can_edit: false, can_send: true }
        const view = render(<CampaignDetailPage />)
        expect(screen.getByRole("button", { name: "Send Now" })).toBeInTheDocument()
        expect(screen.queryByRole("button", { name: /^edit$/i })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "More campaign actions" })).not.toBeInTheDocument()
        view.unmount()

        mockCampaignData = { ...mockCampaignData, status: "draft", can_edit: true, can_send: false }
        render(<CampaignDetailPage />)
        expect(screen.getByRole("button", { name: /^edit$/i })).toBeEnabled()
        expect(screen.getByRole("button", { name: "More campaign actions" })).toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Send Now" })).not.toBeInTheDocument()
    })

    it("shows proposer credit in Details and publishes a separate organization campaign", () => {
        mockCampaignData = { ...mockCampaignData, scope: "personal", can_publish: true, proposed_by_name: "Former teammate" }
        render(<CampaignDetailPage />)
        fireEvent.click(screen.getByRole("tab", { name: "Details" }))
        expect(screen.getByText("Former teammate")).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: "Publish to organization" }))
        expect(mockPublishCampaign).toHaveBeenCalledWith("camp1", expect.any(Object))
    })

})
