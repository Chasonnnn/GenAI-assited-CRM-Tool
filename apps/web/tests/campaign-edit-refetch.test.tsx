import { useEffect } from "react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { onlineManager, useQueryClient, type QueryClient } from "@tanstack/react-query"
import { toast } from "@/components/ui/toast"
import type { Campaign } from "@/lib/api/campaigns"
import { ApiError } from "@/lib/api"

const api = vi.hoisted(() => ({ getCampaign: vi.fn(), updateCampaign: vi.fn() }))
const page = vi.hoisted(() => ({ search: "" }))
const templates = vi.hoisted(() => ({
    email: undefined as Array<{ id: string; name: string }> | undefined,
    listMessagingTemplates: vi.fn(),
}))

vi.mock("@/lib/api/campaigns", async (importOriginal) => ({
    ...await importOriginal<typeof import("@/lib/api/campaigns")>(),
    ...api,
    listCampaignRuns: () => Promise.resolve([]),
    previewRecipients: () => Promise.resolve({ total_count: 0, sample_recipients: [] }),
}))
vi.mock("next/navigation", () => ({
    useParams: () => ({ id: "camp1" }),
    useRouter: () => ({ push: vi.fn() }),
    useSearchParams: () => new URLSearchParams(page.search),
}))
vi.mock("@/lib/hooks/use-email-templates", () => ({
    useEmailTemplate: () => ({ data: { subject: "Hello", body: "Body" } }),
    useEmailTemplates: () => ({ data: templates.email }),
}))
vi.mock("@/lib/api/twilio", async (importOriginal) => ({
    ...await importOriginal<typeof import("@/lib/api/twilio")>(),
    listMessagingTemplates: templates.listMessagingTemplates,
}))
vi.mock("@/lib/hooks/use-metadata", () => ({
    useIntendedParentStatuses: () => ({
        data: {
            statuses: [{
                id: "stage-new",
                value: "new",
                label: "New",
                stage_key: "new",
                stage_slug: "new",
                stage_type: "intake",
                color: "#3B82F6",
                order: 1,
            }],
        },
    }),
}))

import CampaignDetailPage from "../app/(app)/automation/campaigns/[id]/page.client"

const campaign: Campaign = {
    scope: "org",
    can_edit: true,
    can_send: true,
    can_publish: false,
    proposed_by_name: null,
    id: "camp1",
    name: "Test Campaign",
    description: null,
    channel: "email",
    email_template_id: "tmpl1",
    email_template_name: "Template",
    message_template_version_id: null,
    message_template_name: null,
    recipient_type: "intended_parent",
    include_unsubscribed: false,
    filter_criteria: {},
    scheduled_at: null,
    status: "draft",
    created_by_user_id: null,
    created_by_name: null,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
    total_recipients: 0,
    sent_count: 0,
    delivered_count: 0,
    failed_count: 0,
    skipped_count: 0,
    opened_count: 0,
    clicked_count: 0,
}

const server = (changes: Partial<Campaign>): Campaign => ({ ...campaign, ...changes })
const emailTemplates = [{ id: "tmpl1", name: "Template" }, { id: "tmpl2", name: "Second email" }]
const smsTemplates = [{ id: "sms1", name: "First SMS" }, { id: "sms2", name: "Second SMS" }]
const smsCampaign = server({
    channel: "messaging",
    email_template_id: null,
    email_template_name: null,
    message_template_version_id: "sms1",
    message_template_name: "First SMS",
})
const newStage = { stage_ids: ["stage-new"], stage_keys: ["new"] }

type Request = { resolve: (value: Campaign) => void; reject: (error: Error) => void }
let gets: Request[]
let saves: Request[]
let client: QueryClient

const hold = (requests: Request[]) => () =>
    new Promise<Campaign>((resolve, reject) => { requests.push({ resolve, reject }) })
/** Ends a request. TanStack Query takes the answer in one task and tells the page in the next. */
const end = (finish: () => void) => act(async () => {
    finish()
    await new Promise((resolve) => setTimeout(resolve))
    await new Promise((resolve) => setTimeout(resolve))
})
const answer = (request: Request | undefined, value: Campaign) => end(() => request!.resolve(value))
const refuse = (request: Request | undefined, error: Error = new Error("Unavailable")) =>
    end(() => request!.reject(error))

function Page() {
    const queryClient = useQueryClient()
    useEffect(() => {
        client = queryClient
    }, [queryClient])
    return <CampaignDetailPage />
}

const heading = () => screen.queryByRole("heading", { name: "Edit Campaign" })
const nameField = () => screen.getByLabelText<HTMLInputElement>(/campaign name/i)
const clickEdit = () => fireEvent.click(screen.getByRole("button", { name: /^edit$/i }))
const toggle = (name: string) => fireEvent.click(screen.getByRole("checkbox", { name }))
const rename = (value: string) => fireEvent.change(nameField(), { target: { value } })
const save = () => fireEvent.click(screen.getByRole("button", { name: /save changes/i }))
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }))

const pressOutside = () => {
    const overlay = document.querySelector('[data-slot="dialog-overlay"]')!
    fireEvent.pointerDown(overlay, { pointerType: "mouse", button: 0 })
    fireEvent.mouseDown(overlay)
    fireEvent.pointerUp(overlay, { pointerType: "mouse", button: 0 })
    fireEvent.mouseUp(overlay)
    fireEvent.click(overlay)
}
const pressEscape = () => fireEvent.keyDown(heading()!, { key: "Escape" })

/** A closing dialog stays in the document for a moment, so read its state. */
const expectOpen = () => {
    expect(heading()?.closest('[data-slot="dialog-content"]')).toHaveAttribute("data-open")
}
const expectClosed = () => waitFor(() => expect(heading()).not.toBeInTheDocument())
const expectNoForm = () => {
    expect(screen.queryByLabelText(/campaign name/i)).not.toBeInTheDocument()
    expect(screen.queryByRole("button", { name: /save changes/i })).not.toBeInTheDocument()
}
const expectLoading = () => {
    expectOpen()
    expect(screen.getByRole("status", { name: "Loading" })).toBeInTheDocument()
    expectNoForm()
}
const expectUnlocked = () => waitFor(() => expect(nameField().closest("[inert]")).toBeNull())

/** Shows the page with the first answer, which is then the cached campaign. */
const openPage = async (cached: Campaign = campaign) => {
    const view = render(<Page />)
    await answer(gets[0], cached)
    return {
        leave: () => view.rerender(<></>),
        show: () => view.rerender(<Page />),
    }
}

/** Opens the page and the editor. The page and the editor each send one GET. */
const openEditor = async (loaded: Campaign = campaign) => {
    const view = await openPage(loaded)
    clickEdit()
    await answer(gets[1], loaded)
    return view
}

const startSave = async (count = 1) => {
    save()
    await waitFor(() => expect(saves).toHaveLength(count))
}

/** The last update must keep the saved audience, so its keys are absent. */
const expectOnlyName = (name: string) => {
    const data = api.updateCampaign.mock.lastCall![1]
    expect(data.name).toBe(name)
    expect(data).not.toHaveProperty("filter_criteria")
    expect(data).not.toHaveProperty("recipient_type")
    expect(data).not.toHaveProperty("include_unsubscribed")
}

beforeEach(() => {
    page.search = ""
    gets = []
    saves = []
    api.getCampaign.mockReset().mockImplementation(hold(gets))
    api.updateCampaign.mockReset().mockImplementation(hold(saves))
    templates.email = emailTemplates
    templates.listMessagingTemplates.mockReset().mockResolvedValue(smsTemplates)
})

afterEach(() => {
    onlineManager.setOnline(true)
})

describe("campaign editor load", () => {
    it.each(["the Edit button", "an edit link on the same page", "an edit link on a new page"])(
        "fills the form from a new GET when it opens with %s",
        async (way) => {
            const { leave, show } = await openPage(server({ name: "Cached name" }))
            if (way === "the Edit button") {
                clickEdit()
            } else {
                if (way === "an edit link on a new page") {
                    // The page comes back with cached data and its own refetch.
                    leave()
                    show()
                    await waitFor(() => expect(gets).toHaveLength(2))
                    await answer(gets[1], server({ name: "Cached name" }))
                }
                page.search = "edit=1"
                show()
            }
            const editorGet = way === "an edit link on a new page" ? 2 : 1
            expect(gets).toHaveLength(editorGet + 1)
            expectLoading()

            await answer(gets[editorGet], server({ name: "Server name", filter_criteria: newStage }))
            expect(nameField()).toHaveValue("Server name")
            expect(screen.getByRole("checkbox", { name: "New" })).toBeChecked()
            rename("Renamed")
            await startSave()
            expectOnlyName("Renamed")
        },
    )

    it("loads the campaign when an edit link opens a page without cached data", async () => {
        page.search = "edit=1"
        await openPage(server({ name: "Page name" }))
        expect(gets).toHaveLength(2)
        expectLoading()
        await answer(gets[1], server({ name: "Server name" }))
        expect(nameField()).toHaveValue("Server name")
    })

    it.each(["before", "after"])("ignores a page GET from before the open that answers %s the editor GET", async (order) => {
        const { leave, show } = await openPage()
        leave()
        show()
        await waitFor(() => expect(gets).toHaveLength(2))
        clickEdit()
        expect(gets).toHaveLength(3)

        if (order === "before") {
            await answer(gets[1], server({ name: "Older answer" }))
            expectLoading()
        }
        await answer(gets[2], server({ name: "Newer answer" }))
        if (order === "after") await answer(gets[1], server({ name: "Older answer" }))
        expect(nameField()).toHaveValue("Newer answer")
    })

    it.each(["before", "after"])("ignores the GET of a closed editor that answers %s the new one", async (order) => {
        await openPage()
        clickEdit()
        press("Close")
        clickEdit()
        expect(gets).toHaveLength(3)

        if (order === "before") {
            await answer(gets[1], server({ name: "Older answer" }))
            expectLoading()
        }
        await answer(gets[2], server({ name: "Newer answer" }))
        if (order === "after") await answer(gets[1], server({ name: "Older answer" }))
        expect(nameField()).toHaveValue("Newer answer")
    })

    it.each([
        ["the close button", () => press("Close")],
        ["Escape", pressEscape],
        ["a click outside", pressOutside],
    ])("can be closed with %s while the campaign loads", async (_, dismiss) => {
        await openPage()
        clickEdit()
        expectLoading()
        await act(async () => dismiss())
        await expectClosed()
        await answer(gets[1], campaign)
        expect(heading()).not.toBeInTheDocument()
    })

    it("shows an error without a form when the load fails, and Retry loads again", async () => {
        await openPage()
        clickEdit()
        await refuse(gets[1])
        expect(await screen.findByText("Couldn't load campaign")).toBeInTheDocument()
        expectOpen()
        expectNoForm()

        press("Try again")
        await waitFor(() => expect(gets).toHaveLength(3))
        expectLoading()
        expect(heading()!.closest('[data-slot="dialog-content"]')).toHaveFocus()
        await refuse(gets[2])
        expect(await screen.findByText("Couldn't load campaign")).toBeInTheDocument()

        press("Try again")
        await waitFor(() => expect(gets).toHaveLength(4))
        await answer(gets[3], server({ name: "Server name" }))
        expect(nameField()).toHaveValue("Server name")
        expect(screen.queryByText("Couldn't load campaign")).not.toBeInTheDocument()
    })

    it("shows the error when the device is offline, and Retry works when it is online again", async () => {
        await openPage()
        onlineManager.setOnline(false)
        api.getCampaign.mockRejectedValueOnce(new TypeError("Failed to fetch"))
        clickEdit()
        expect(await screen.findByText("Couldn't load campaign")).toBeInTheDocument()
        expectNoForm()

        // The page refetches on its own when it is online again; the editor waits for Retry.
        await act(async () => onlineManager.setOnline(true))
        expect(gets).toHaveLength(2)
        expectNoForm()
        press("Try again")
        await waitFor(() => expect(gets).toHaveLength(3))
        await answer(gets[2], server({ name: "Server name" }))
        expect(nameField()).toHaveValue("Server name")
    })

    it("keeps the draft when a background refetch brings another campaign", async () => {
        await openEditor()
        rename("Typed")
        await act(async () => { void client.invalidateQueries() })
        const refetched = gets.slice(2)
        expect(refetched.length).toBeGreaterThan(0)
        for (const get of refetched) {
            await answer(get, server({ name: "Other name", description: "Other", filter_criteria: newStage }))
        }

        expect(nameField()).toHaveValue("Typed")
        expect(screen.getByLabelText(/description/i)).toHaveValue("")
        expect(screen.getByRole("checkbox", { name: "New" })).not.toBeChecked()
        await startSave()
        expectOnlyName("Typed")
    })
})

describe("campaign editor save", () => {
    it.each([
        ["Cancel", () => press("Cancel")],
        ["the close button", () => press("Close")],
        ["Escape", pressEscape],
        ["a click outside", pressOutside],
    ])("%s closes an idle form but not one that is saving", async (action, dismiss) => {
        await openEditor()
        await act(async () => dismiss())
        await expectClosed()

        clickEdit()
        await answer(gets[2], campaign)
        rename("Renamed")
        await startSave()
        await act(async () => dismiss())
        expectOpen()
        // Cancel is disabled, so it never asks the dialog to close.
        if (action !== "Cancel") expect(screen.getByRole("button", { name: /save changes/i })).toHaveFocus()

        // The reload of the page never answers.
        await answer(saves[0], server({ name: "Renamed" }))
        await expectClosed()
    })

    it.each(["fails", "does not answer"])("reports a successful save when the reload %s", async (reload) => {
        const showSuccess = vi.spyOn(toast, "success")
        const showError = vi.spyOn(toast, "error")
        await openEditor()
        await startSave()
        await answer(saves[0], campaign)
        expect(gets).toHaveLength(3)
        if (reload === "fails") await refuse(gets[2])

        await expectClosed()
        expect(showSuccess).toHaveBeenCalledWith("Campaign updated")
        expect(showError).not.toHaveBeenCalled()
        showSuccess.mockRestore()
        showError.mockRestore()
    })

    it("does not take changes during the save", async () => {
        await openEditor()
        rename("Renamed")
        await startSave()

        rename("Typed during the save")
        expect(nameField()).toHaveValue("Renamed")
        toggle("California")
        expect(screen.getByRole("checkbox", { name: "California" })).not.toBeChecked()
        for (const control of [
            nameField(),
            screen.getByRole("combobox", { name: "Recipient type" }),
            screen.getByRole("checkbox", { name: "New" }),
            screen.getByLabelText("Search states"),
            screen.getByRole("combobox", { name: "Email template" }),
            screen.getByLabelText(/send time/i),
        ]) {
            expect(control.closest("[inert]")).not.toBeNull()
        }
        save()
        expect(api.updateCampaign).toHaveBeenCalledTimes(1)
    })

    it("announces the save and keeps the focus on the save button", async () => {
        await openEditor()
        rename("Renamed")
        const button = screen.getByRole("button", { name: /save changes/i })
        button.focus()
        await startSave()

        expect(await screen.findByText("Saving…")).toHaveAttribute("role", "status")
        expect(button).toHaveFocus()
        expect(button).toHaveAccessibleName("Save changes")
        expect(button).toHaveAttribute("aria-disabled", "true")
        expect(button).not.toHaveAttribute("disabled")

        await refuse(saves[0])
        await waitFor(() => expect(screen.queryByText("Saving…")).not.toBeInTheDocument())
        expect(button).toHaveFocus()
    })

    it("unlocks with the same draft when the save fails", async () => {
        await openEditor()
        rename("Renamed")
        toggle("California")
        await startSave()
        rename("Typed during the save")
        await refuse(saves[0])

        await expectUnlocked()
        expect(nameField()).toHaveValue("Renamed")
        expect(screen.getByRole("checkbox", { name: "California" })).toBeChecked()
        rename("Renamed again")
        await startSave(2)
        expect(api.updateCampaign.mock.lastCall![1]).toMatchObject({
            name: "Renamed again",
            filter_criteria: { states: ["CA"] },
        })
        await refuse(saves[1])
        await expectUnlocked()
        press("Cancel")
        await expectClosed()
    })

    it("fails an offline save at once and keeps the draft", async () => {
        const showError = vi.spyOn(toast, "error")
        await openEditor()
        rename("Renamed")
        onlineManager.setOnline(false)
        api.updateCampaign.mockRejectedValueOnce(new TypeError("Failed to fetch"))
        save()

        await waitFor(() => expect(showError).toHaveBeenCalledWith("Failed to update campaign"))
        showError.mockRestore()
        await expectUnlocked()
        expectOpen()
        expect(nameField()).toHaveValue("Renamed")

        // The failed save is not sent later on its own.
        await act(async () => onlineManager.setOnline(true))
        expect(api.updateCampaign).toHaveBeenCalledTimes(1)
    })

    it("shows the saved campaign on the page when the refetch ends", async () => {
        await openEditor()
        toggle("New")
        rename("Renamed")
        await startSave()
        await answer(saves[0], server({ name: "Answer of the save" }))
        await expectClosed()
        expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Test Campaign")

        const saved = server({ name: "Renamed", filter_criteria: newStage })
        await answer(gets[2], saved)
        await waitFor(() => expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Renamed"))

        clickEdit()
        expectLoading()
        await answer(gets[3], saved)
        expect(nameField()).toHaveValue("Renamed")
        expect(screen.getByRole("checkbox", { name: "New" })).toBeChecked()
    })

    it("does not show an older page GET that answers after the save", async () => {
        const { leave, show } = await openEditor()
        rename("Renamed")
        await startSave()
        leave()
        show()
        await waitFor(() => expect(gets).toHaveLength(3))
        leave()
        await answer(saves[0], server({ name: "Renamed" }))
        await answer(gets[2], campaign)
        client.setQueryDefaults(["campaigns"], { staleTime: 60_000 })
        show()
        await waitFor(() => expect(gets).toHaveLength(4))
        await answer(gets[3], server({ name: "Renamed" }))
        await waitFor(() => expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Renamed"))
    })
})

describe("campaign editor open request during a save", () => {
    it("drops an edit link when the save succeeds, and the next open loads the saved campaign", async () => {
        const { show } = await openEditor()
        rename("Renamed")
        await startSave()
        page.search = "edit=1"
        show()
        expectOpen()
        expect(nameField()).toHaveValue("Renamed")
        expect(gets).toHaveLength(2)

        await answer(saves[0], server({ name: "Renamed" }))
        await expectClosed()
        await refuse(gets[2])
        show()
        expect(heading()).not.toBeInTheDocument()

        clickEdit()
        expectLoading()
        await answer(gets[3], server({ name: "Renamed" }))
        fireEvent.change(screen.getByLabelText(/description/i), { target: { value: "New text" } })
        await startSave(2)
        expect(api.updateCampaign.mock.lastCall![1]).toMatchObject({ name: "Renamed", description: "New text" })
    })

    it("keeps the draft when an edit link arrives and the save fails", async () => {
        const { show } = await openEditor()
        rename("Renamed")
        toggle("California")
        await startSave()
        page.search = "edit=1"
        show()
        await refuse(saves[0])

        await expectUnlocked()
        expectOpen()
        expect(nameField()).toHaveValue("Renamed")
        expect(screen.getByRole("checkbox", { name: "California" })).toBeChecked()
        expect(gets).toHaveLength(2)
    })

    it("keeps a draft that is not saved yet when an edit link arrives", async () => {
        const { show } = await openEditor()
        rename("Renamed")
        page.search = "edit=1"
        show()
        expect(nameField()).toHaveValue("Renamed")
        expect(gets).toHaveLength(2)
    })

    it.each([
        { way: "the Edit button", result: "success" },
        { way: "the Edit button", result: "failure" },
        { way: "an edit link", result: "success" },
        { way: "an edit link", result: "failure" },
    ])("waits for the save of a page that was left: $way, $result", async ({ way, result }) => {
        const { leave, show } = await openEditor()
        toggle("New")
        await startSave()
        leave()
        if (way === "an edit link") page.search = "edit=1"
        show()
        await waitFor(() => expect(gets).toHaveLength(3))
        await answer(gets[2], campaign)
        if (way === "the Edit button") clickEdit()
        expectLoading()
        expect(gets).toHaveLength(3)

        const current = result === "success" ? server({ filter_criteria: newStage }) : campaign
        if (result === "success") await answer(saves[0], current)
        else await refuse(saves[0])
        const started = result === "success" ? 5 : 4
        await waitFor(() => expect(gets).toHaveLength(started))
        expectLoading()
        for (const get of gets.slice(3)) await answer(get, current)

        // The older save does not close this editor or change its draft.
        expectOpen()
        expect(screen.getByRole("checkbox", { name: "New" })).toHaveAttribute(
            "aria-checked",
            String(result === "success"),
        )
        toggle("New")
        toggle("New")
        rename("Renamed")
        await startSave(2)
        expectOnlyName("Renamed")
    })

    it.each(["success", "failure"])("sends no GET for a closed editor when an older save ends: %s", async (result) => {
        const { leave, show } = await openEditor()
        await startSave()
        leave()
        show()
        await waitFor(() => expect(gets).toHaveLength(3))
        await answer(gets[2], campaign)
        const edit = screen.getByRole("button", { name: /^edit$/i })
        edit.focus()
        clickEdit()
        expectLoading()
        press("Close")
        await expectClosed()
        expect(edit).toHaveFocus()

        if (result === "success") await answer(saves[0], campaign)
        else await refuse(saves[0])
        // Only the page itself loads the campaign again, and only after a success.
        expect(gets).toHaveLength(result === "success" ? 4 : 3)
        expect(heading()).not.toBeInTheDocument()

        clickEdit()
        await answer(gets.at(-1), server({ name: "Server name" }))
        expect(nameField()).toHaveValue("Server name")
    })

    it("keeps unsubscribed recipients excluded after the page is left during the save", async () => {
        const { leave, show } = await openEditor(server({ include_unsubscribed: true }))
        toggle("Include unsubscribed recipients")
        await startSave()
        expect(api.updateCampaign.mock.lastCall![1].include_unsubscribed).toBe(false)
        leave()
        show()
        clickEdit()
        await answer(saves[0], campaign)
        await waitFor(() => expect(gets.length).toBeGreaterThan(3))
        for (const get of gets.slice(2)) await answer(get, campaign)
        rename("Renamed")
        await startSave(2)
        expectOnlyName("Renamed")
    })
})

describe("campaign editor refused status filter", () => {
    it("recovers from a filter with a current and a removed status", async () => {
        const showError = vi.spyOn(toast, "error")
        const showSuccess = vi.spyOn(toast, "success")
        await openEditor(server({ filter_criteria: { stage_ids: ["stage-new", "stage-removed"] } }))
        toggle("California")
        await startSave()
        await refuse(saves[0], new ApiError(400, "Bad Request", "Stage filter not found in pipeline"))
        expect(showError.mock.calls).toEqual([
            ["This filter includes a removed status. Clear it and select the statuses again."],
        ])

        await expectUnlocked()
        expect(screen.getByRole("checkbox", { name: "New" })).toBeChecked()
        fireEvent.click(screen.getAllByRole("button", { name: "Clear" })[0]!)
        toggle("New")
        await startSave(2)
        expect(api.updateCampaign.mock.lastCall![1].filter_criteria).toEqual({
            stage_ids: ["stage-new"],
            states: ["CA"],
        })
        await answer(saves[1], campaign)
        await expectClosed()
        expect(showSuccess).toHaveBeenCalledWith("Campaign updated")
        expect(showError).toHaveBeenCalledTimes(1)
        showError.mockRestore()
        showSuccess.mockRestore()
    })
})

describe("campaign editor templates", () => {
    const channels = [
        {
            channel: "email",
            loaded: campaign,
            other: smsCampaign,
            label: "Email template",
            saved: "Template",
            names: ["Template", "Second email"],
            sent: { email_template_id: "tmpl2" },
            kept: { email_template_id: "tmpl1" },
            absent: "message_template_version_id",
        },
        {
            channel: "SMS",
            loaded: smsCampaign,
            other: campaign,
            label: "SMS template",
            saved: "First SMS",
            names: ["First SMS", "Second SMS"],
            sent: { message_template_version_id: "sms2" },
            kept: { message_template_version_id: "sms1" },
            absent: "email_template_id",
        },
    ]
    const field = (name: string) => screen.getByRole("combobox", { name })
    const expectChoices = async (label: string, names: string[]) => {
        fireEvent.click(field(label))
        await waitFor(() =>
            expect(screen.getAllByRole("option").map((option) => option.textContent)).toEqual(names),
        )
    }
    const expectSent = (template: Record<string, string>, absent: string) => {
        const data = api.updateCampaign.mock.lastCall![1]
        expect(data).toMatchObject(template)
        expect(data).not.toHaveProperty(absent)
    }

    it.each(channels)("offers and saves $channel templates when the page shows the other channel", async (row) => {
        await openPage(row.other)
        clickEdit()
        await answer(gets[1], row.loaded)
        expect(field(row.label)).toHaveTextContent(row.saved)
        await expectChoices(row.label, row.names)
        const second = screen.getByRole("option", { name: row.names[1]! })
        fireEvent.mouseMove(second)
        fireEvent.click(second)
        await waitFor(() => expect(field(row.label)).toHaveTextContent(row.names[1]!))
        await startSave()
        expectSent(row.sent, row.absent)
    })

    it.each(channels)("keeps the $channel templates when the channel changes in the background", async (row) => {
        await openEditor(row.loaded)
        await act(async () => { void client.invalidateQueries() })
        const refetched = gets.slice(2)
        expect(refetched.length).toBeGreaterThan(0)
        for (const get of refetched) await answer(get, row.other)

        expect(field(row.label)).toHaveTextContent(row.saved)
        await expectChoices(row.label, row.names)
        fireEvent.keyDown(screen.getByRole("listbox"), { key: "Escape" })
        rename("Renamed")
        await startSave()
        expectOnlyName("Renamed")
        expectSent(row.kept, row.absent)
    })

    it.each([
        { ...channels[0]!, list: "loads" },
        { ...channels[1]!, list: "loads" },
        { ...channels[1]!, list: "fails" },
    ])("keeps the saved $channel template visible while the list $list", async (row) => {
        templates.email = undefined
        templates.listMessagingTemplates.mockImplementation(() =>
            row.list === "fails" ? Promise.reject(new Error("Unavailable")) : new Promise(() => {}),
        )
        await openEditor(row.loaded)
        expect(field(row.label)).toHaveTextContent(row.saved)
        rename("Renamed")
        await startSave()
        expectSent(row.kept, row.absent)
    })
})
