import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { useState } from "react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { PregnancyTrackerCard } from "@/components/surrogates/PregnancyTrackerCard"
import type { DeliveryBaby, SurrogateRead } from "@/lib/types/surrogate"

const TODAY = new Date("2026-07-14T12:00:00-04:00")

function buildSurrogate(
    overrides: Partial<SurrogateRead> = {}
): SurrogateRead {
    return {
        embryo_stage: "day_5",
        pregnancy_start_date: "2026-03-26",
        pregnancy_due_date: "2026-12-12",
        actual_delivery_date: null,
        delivery_babies: [],
        ...overrides,
    } as SurrogateRead
}

function renderTracker(overrides: Partial<SurrogateRead> = {}) {
    return render(
        <PregnancyTrackerCard
            surrogateData={buildSurrogate(overrides)}
            onUpdate={vi.fn().mockResolvedValue(undefined)}
        />
    )
}

describe("PregnancyTrackerCard", () => {
    beforeEach(() => {
        vi.useFakeTimers()
        vi.setSystemTime(TODAY)
    })

    afterEach(() => {
        vi.useRealTimers()
    })

    it("labels and displays Day-5 gestational age separately from post-transfer time", () => {
        renderTracker()

        expect(screen.getByText("Gestational Age")).toBeInTheDocument()
        expect(screen.getByText("18")).toBeInTheDocument()
        expect(screen.getByText("3")).toBeInTheDocument()
        expect(screen.getByText("weeks")).toBeInTheDocument()
        expect(screen.getByText("days")).toBeInTheDocument()
        expect(screen.getByText("(15w 5d post transfer)")).toBeInTheDocument()
        expect(screen.getByText("150 days remaining")).toBeInTheDocument()
        expect(screen.getByText("Second Trimester")).toBeInTheDocument()
    })

    it.each([
        ["day_3", "18", "1", "Dec 14, 2026"],
        ["day_6", "18", "4", "Dec 11, 2026"],
    ] as const)(
        "keeps the %s IVF offset unchanged",
        (embryoStage, expectedWeeks, expectedDays, expectedDueDate) => {
            renderTracker({
                embryo_stage: embryoStage,
                pregnancy_due_date: null,
            })

            expect(screen.getByText(expectedWeeks)).toBeInTheDocument()
            expect(screen.getByText(expectedDays)).toBeInTheDocument()
            expect(screen.getByText(expectedDueDate)).toBeInTheDocument()
            expect(screen.getByText("calculated")).toBeInTheDocument()
        }
    )

    it("withholds stage-dependent values but preserves a manual due date", () => {
        renderTracker({ embryo_stage: "unknown" })

        expect(screen.getByText("Gestational Age")).toBeInTheDocument()
        // Empty inline fields (the missing delivery date) render their own EmptyValue dash.
        const gestationalAgeDash = screen
            .getAllByText("—")
            .filter((element) => !element.closest("[data-slot=empty-value]"))
        expect(gestationalAgeDash).toHaveLength(1)
        expect(
            screen.getByText("Unavailable until embryo stage is set")
        ).toBeInTheDocument()
        expect(screen.getByText("(15w 5d post transfer)")).toBeInTheDocument()
        expect(screen.getByText("Dec 12, 2026")).toBeInTheDocument()
        expect(
            screen.getByText("150 days remaining · based on manual due date")
        ).toBeInTheDocument()
        expect(screen.getByText("manual")).toBeInTheDocument()
        expect(screen.queryByText("Second Trimester")).not.toBeInTheDocument()
        expect(screen.queryByText("calculated")).not.toBeInTheDocument()
    })

    it("does not invent a calculated due date when embryo stage is unknown", () => {
        renderTracker({
            embryo_stage: "unknown",
            pregnancy_due_date: null,
        })

        expect(
            screen.getByText("Select embryo stage to calculate")
        ).toBeInTheDocument()
        expect(screen.queryByText("calculated")).not.toBeInTheDocument()
        expect(screen.queryByText(/days remaining/)).not.toBeInTheDocument()
    })

    it("stops counting after delivery and shows the gestational age at delivery", () => {
        vi.setSystemTime(new Date("2027-01-20T12:00:00-05:00"))
        renderTracker({ actual_delivery_date: "2026-12-10" })

        expect(screen.getByText("Delivered at 39w 5d")).toBeInTheDocument()
        expect(screen.queryByText(/post transfer/)).not.toBeInTheDocument()
        expect(screen.queryByText(/days remaining/)).not.toBeInTheDocument()
        expect(screen.queryByText(/Trimester/)).not.toBeInTheDocument()
    })

    it("hides the embryo-stage notice and manual due-date countdown once delivered", () => {
        vi.setSystemTime(new Date("2027-01-20T12:00:00-05:00"))
        renderTracker({ embryo_stage: "unknown", actual_delivery_date: "2026-12-10" })

        expect(screen.queryByText("Unavailable until embryo stage is set")).not.toBeInTheDocument()
        expect(screen.queryByText(/days remaining/)).not.toBeInTheDocument()
        expect(screen.queryByText(/post transfer/)).not.toBeInTheDocument()
    })

    it("derives the age at delivery from the manual due date when the embryo stage is unknown", () => {
        vi.setSystemTime(new Date("2027-01-20T12:00:00-05:00"))
        // Due Aug 18, delivered Aug 11: 7 days before 40w 0d.
        renderTracker({
            embryo_stage: "unknown",
            pregnancy_start_date: "2025-11-11",
            pregnancy_due_date: "2026-08-18",
            actual_delivery_date: "2026-08-11",
        })

        expect(screen.getByText("Delivered at 39w 0d")).toBeInTheDocument()
    })

    it("shows no age at delivery when neither the embryo stage nor a due date is known", () => {
        vi.setSystemTime(new Date("2027-01-20T12:00:00-05:00"))
        renderTracker({
            embryo_stage: "unknown",
            pregnancy_due_date: null,
            actual_delivery_date: "2026-12-10",
        })

        expect(screen.queryByText(/Delivered at/)).not.toBeInTheDocument()
        expect(screen.queryByText("Unavailable until embryo stage is set")).not.toBeInTheDocument()
    })

    it("retains the existing warning for a future transfer date", () => {
        renderTracker({ pregnancy_start_date: "2026-07-20" })

        expect(
            screen.getByText("Transferred date is in the future (5 days from now)")
        ).toBeInTheDocument()
        expect(screen.queryByText(/post transfer/)).not.toBeInTheDocument()
    })
})

const EMMA: DeliveryBaby = { name: "Emma Chen", gender: "Female", weight: "7 lb 11 oz", length: "20 in" }
const NOAH: DeliveryBaby = { name: "Noah Chen", gender: "Male", weight: "6 lb 9 oz", length: "19.5 in" }
const MIA: DeliveryBaby = { name: "Mia Chen", gender: "Female", weight: "5 lb 14 oz", length: "18.75 in" }

function renderDelivered(babies: DeliveryBaby[], { readOnly = false } = {}) {
    const onUpdate = vi.fn().mockResolvedValue(undefined)
    render(
        <PregnancyTrackerCard
            readOnly={readOnly}
            surrogateData={buildSurrogate({ actual_delivery_date: "2026-12-09", delivery_babies: babies })}
            onUpdate={onUpdate}
        />
    )
    return onUpdate
}

/** A tracker whose saves replace the stored list, as the surrogate page does. */
function renderSaving(babies: DeliveryBaby[]) {
    const onUpdate = vi.fn<(data: { delivery_babies?: DeliveryBaby[] | null }) => Promise<void>>()
    onUpdate.mockResolvedValue(undefined)
    function SavingTracker() {
        const [stored, setStored] = useState<DeliveryBaby[]>(babies)
        return (
            <PregnancyTrackerCard
                surrogateData={buildSurrogate({ actual_delivery_date: "2026-12-09", delivery_babies: stored })}
                onUpdate={async (data) => {
                    await onUpdate(data)
                    setStored(data.delivery_babies ?? [])
                }}
            />
        )
    }
    render(<SavingTracker />)
    return onUpdate
}

async function confirmRemove(number: number) {
    fireEvent.click(screen.getByRole("button", { name: `Remove baby ${number}` }))
    const dialog = await screen.findByRole("alertdialog", { name: `Remove baby ${number}?` })
    fireEvent.click(within(dialog).getByRole("button", { name: "Remove baby" }))
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument())
}

function babyBlock(number: number) {
    return screen.getByRole("group", { name: `Baby ${number}` })
}

/** The row's value text, or null when the row shows the empty-value marker. */
function rowValue(block: HTMLElement, label: string) {
    const value = within(block).getByText(label).nextElementSibling
    if (value?.querySelector("[data-slot=empty-value]")) return null
    return value?.textContent
}

async function saveField(label: string, value: string) {
    fireEvent.click(screen.getByRole("button", { name: `Edit ${label}` }))
    const input = screen.getByRole("textbox", { name: label })
    fireEvent.change(input, { target: { value } })
    fireEvent.keyDown(input, { key: "Enter" })
}

describe("PregnancyTrackerCard delivered babies", () => {
    it("shows one empty Baby 1 block when no baby is stored", () => {
        renderDelivered([])

        const block = babyBlock(1)
        for (const label of ["Name:", "Gender:", "Weight:", "Length:"]) {
            expect(within(block).getByText(label)).toBeInTheDocument()
            expect(rowValue(block, label)).toBeNull()
        }
        expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: /Remove baby/ })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Add baby" })).not.toBeInTheDocument()
    })

    it("shows one block with the stored values for one baby", () => {
        renderDelivered([EMMA])

        const block = babyBlock(1)
        expect(rowValue(block, "Name:")).toBe("Emma Chen")
        expect(rowValue(block, "Gender:")).toBe("Female")
        expect(rowValue(block, "Weight:")).toBe("7 lb 11 oz")
        expect(rowValue(block, "Length:")).toBe("20 in")
        expect(screen.queryByRole("button", { name: "Remove baby 1" })).not.toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Add baby" })).toBeInTheDocument()
    })

    it("shows one block for each of two babies, each with a remove button", () => {
        renderDelivered([EMMA, NOAH])

        expect(rowValue(babyBlock(1), "Name:")).toBe("Emma Chen")
        expect(rowValue(babyBlock(2), "Name:")).toBe("Noah Chen")
        expect(rowValue(babyBlock(2), "Length:")).toBe("19.5 in")
        expect(screen.getByRole("button", { name: "Remove baby 1" })).toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Remove baby 2" })).toBeInTheDocument()
    })

    it("sends the full list when a field is saved", async () => {
        const onUpdate = renderDelivered([EMMA, NOAH])

        await saveField("Baby 2 weight", "6 lb 10 oz")

        await waitFor(() => expect(onUpdate).toHaveBeenCalledTimes(1))
        expect(onUpdate).toHaveBeenCalledWith({
            delivery_babies: [EMMA, { ...NOAH, weight: "6 lb 10 oz" }],
        })
    })

    it("saves the first baby from the empty block", async () => {
        const onUpdate = renderDelivered([])

        await saveField("Baby 1 name", "Emma Chen")

        await waitFor(() => expect(onUpdate).toHaveBeenCalledTimes(1))
        expect(onUpdate).toHaveBeenCalledWith({
            delivery_babies: [{ name: "Emma Chen", gender: null, weight: null, length: null }],
        })
    })

    it("adds an unsaved block that is saved only once a field has a value", async () => {
        const onUpdate = renderDelivered([EMMA])

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))

        const added = babyBlock(2)
        expect(rowValue(added, "Name:")).toBeNull()
        expect(screen.queryByRole("button", { name: "Add baby" })).not.toBeInTheDocument()
        expect(onUpdate).not.toHaveBeenCalled()

        await saveField("Baby 2 gender", "Male")

        await waitFor(() => expect(onUpdate).toHaveBeenCalledTimes(1))
        expect(onUpdate).toHaveBeenCalledWith({
            delivery_babies: [EMMA, { name: null, gender: "Male", weight: null, length: null }],
        })
    })

    it("shows the saved baby in place of the added block once the list grows", () => {
        const onUpdate = vi.fn().mockResolvedValue(undefined)
        const surrogate = buildSurrogate({ actual_delivery_date: "2026-12-09", delivery_babies: [EMMA] })
        const { rerender } = render(<PregnancyTrackerCard surrogateData={surrogate} onUpdate={onUpdate} />)

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
        rerender(
            <PregnancyTrackerCard surrogateData={{ ...surrogate, delivery_babies: [EMMA, NOAH] }} onUpdate={onUpdate} />
        )

        expect(rowValue(babyBlock(2), "Name:")).toBe("Noah Chen")
        expect(screen.queryByRole("group", { name: "Baby 3" })).not.toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Add baby" })).toBeInTheDocument()
    })

    it("hides an unsaved block without saving or asking", () => {
        const onUpdate = renderDelivered([EMMA])

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
        fireEvent.click(screen.getByRole("button", { name: "Remove baby 2" }))

        expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument()
        expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
        expect(screen.getByRole("button", { name: "Add baby" })).toBeInTheDocument()
        expect(onUpdate).not.toHaveBeenCalled()
    })

    it("asks before removing a saved baby and then saves the list without it", async () => {
        const onUpdate = renderDelivered([EMMA, NOAH])

        fireEvent.click(screen.getByRole("button", { name: "Remove baby 1" }))

        const dialog = await screen.findByRole("alertdialog", { name: "Remove baby 1?" })
        expect(onUpdate).not.toHaveBeenCalled()
        fireEvent.click(within(dialog).getByRole("button", { name: "Remove baby" }))

        await waitFor(() => expect(onUpdate).toHaveBeenCalledWith({ delivery_babies: [NOAH] }))
    })

    it("keeps the list when the removal is cancelled", async () => {
        const onUpdate = renderDelivered([EMMA, NOAH])

        fireEvent.click(screen.getByRole("button", { name: "Remove baby 2" }))
        const dialog = await screen.findByRole("alertdialog", { name: "Remove baby 2?" })
        fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }))

        await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument())
        expect(onUpdate).not.toHaveBeenCalled()
    })

    it("adds no block after removing the only saved baby while an added block is open", async () => {
        const onUpdate = vi.fn<(data: { delivery_babies?: DeliveryBaby[] | null }) => Promise<void>>()
        function StatefulTracker() {
            const [babies, setBabies] = useState<DeliveryBaby[]>([EMMA])
            return (
                <PregnancyTrackerCard
                    surrogateData={buildSurrogate({ actual_delivery_date: "2026-12-09", delivery_babies: babies })}
                    onUpdate={async (data) => {
                        await onUpdate(data)
                        setBabies(data.delivery_babies ?? [])
                    }}
                />
            )
        }
        onUpdate.mockResolvedValue(undefined)
        render(<StatefulTracker />)

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
        fireEvent.click(screen.getByRole("button", { name: "Remove baby 1" }))
        const dialog = await screen.findByRole("alertdialog", { name: "Remove baby 1?" })
        fireEvent.click(within(dialog).getByRole("button", { name: "Remove baby" }))
        await waitFor(() => expect(onUpdate).toHaveBeenCalledWith({ delivery_babies: [] }))
        await waitFor(() => expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument())

        await saveField("Baby 1 name", "Noah Chen")

        await waitFor(() => expect(rowValue(babyBlock(1), "Name:")).toBe("Noah Chen"))
        expect(onUpdate).toHaveBeenLastCalledWith({
            delivery_babies: [{ name: "Noah Chen", gender: null, weight: null, length: null }],
        })
        expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument()
    })

    it("shows the save error and keeps the typed value to retry", async () => {
        const onUpdate = renderDelivered([EMMA])
        onUpdate.mockRejectedValueOnce(new Error("Couldn't save the weight"))

        await saveField("Baby 1 weight", "7 lb 12 oz")

        expect(await screen.findByText("Couldn't save the weight")).toBeInTheDocument()
        const input = screen.getByRole("textbox", { name: "Baby 1 weight" })
        expect(input).toHaveValue("7 lb 12 oz")

        fireEvent.click(screen.getByRole("button", { name: "Save Baby 1 weight" }))
        await waitFor(() => expect(onUpdate).toHaveBeenCalledTimes(2))
        expect(onUpdate).toHaveBeenLastCalledWith({ delivery_babies: [{ ...EMMA, weight: "7 lb 12 oz" }] })
    })

    it("keeps the baby and shows the dialog error when the removal fails", async () => {
        const onUpdate = renderDelivered([EMMA, NOAH])
        onUpdate.mockRejectedValueOnce(new Error("Network down"))

        fireEvent.click(screen.getByRole("button", { name: "Remove baby 2" }))
        const dialog = await screen.findByRole("alertdialog", { name: "Remove baby 2?" })
        fireEvent.click(within(dialog).getByRole("button", { name: "Remove baby" }))

        expect(await within(dialog).findByRole("alert")).toHaveTextContent("Couldn't complete this action. Try again.")
        expect(screen.getByRole("alertdialog", { name: "Remove baby 2?" })).toBeInTheDocument()
        expect(onUpdate).toHaveBeenCalledWith({ delivery_babies: [EMMA] })

        fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }))
        await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument())
        expect(rowValue(babyBlock(2), "Name:")).toBe("Noah Chen")
        expect(screen.getByRole("button", { name: "Remove baby 2" })).toBeInTheDocument()
    })

    it("left-aligns an editable value that wraps, like the read-only text", () => {
        renderDelivered([EMMA])

        expect(screen.getByRole("button", { name: "Edit Baby 1 name" })).toHaveClass("text-left")
    })

    it("moves focus to the name of the added block", () => {
        renderDelivered([EMMA])

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))

        expect(screen.getByRole("button", { name: "Edit Baby 2 name" })).toHaveFocus()
    })

    it("moves focus to Add baby after hiding the unsaved block", () => {
        renderDelivered([EMMA])

        fireEvent.click(screen.getByRole("button", { name: "Add baby" }))
        fireEvent.click(screen.getByRole("button", { name: "Remove baby 2" }))

        expect(screen.getByRole("button", { name: "Add baby" })).toHaveFocus()
    })

    it("moves focus to the block that takes the removed baby's place", async () => {
        renderSaving([EMMA, NOAH, MIA])

        await confirmRemove(2)

        expect(rowValue(babyBlock(2), "Name:")).toBe("Mia Chen")
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Baby 2 name" })).toHaveFocus())
    })

    it("moves focus to the previous block after removing the last baby", async () => {
        renderSaving([EMMA, NOAH])

        await confirmRemove(2)

        expect(screen.queryByRole("group", { name: "Baby 2" })).not.toBeInTheDocument()
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Baby 1 name" })).toHaveFocus())
    })

    it("returns focus to the remove button when the removal is cancelled", async () => {
        renderSaving([EMMA, NOAH])
        const trigger = screen.getByRole("button", { name: "Remove baby 2" })
        trigger.focus()

        fireEvent.click(trigger)
        const dialog = await screen.findByRole("alertdialog", { name: "Remove baby 2?" })
        fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }))

        await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument())
        await waitFor(() => expect(screen.getByRole("button", { name: "Remove baby 2" })).toHaveFocus())
    })

    it("offers no add once six blocks are shown", () => {
        renderDelivered([EMMA, NOAH, EMMA, NOAH, EMMA, NOAH])

        expect(babyBlock(6)).toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Add baby" })).not.toBeInTheDocument()
    })

    it("shows read-only values without add, remove or edit controls", () => {
        renderDelivered([EMMA, NOAH], { readOnly: true })

        expect(rowValue(babyBlock(1), "Name:")).toBe("Emma Chen")
        expect(rowValue(babyBlock(2), "Weight:")).toBe("6 lb 9 oz")
        expect(screen.queryByRole("button", { name: "Add baby" })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: /Remove baby/ })).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: /Edit Baby/ })).not.toBeInTheDocument()
    })
})
