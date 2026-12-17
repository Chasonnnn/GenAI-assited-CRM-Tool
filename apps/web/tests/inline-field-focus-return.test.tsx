import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { useState } from "react"
import { createPortal } from "react-dom"
import { describe, expect, it, vi } from "vitest"

import { InlineDateField } from "@/components/inline-date-field"
import { InlineEditField } from "@/components/inline-edit-field"
import { useInlineEditorFocus } from "@/lib/hooks/use-inline-editor-focus"
import {
    InlineHeightField,
    InlineRaceField,
    InlineSelectField,
    InlineWeightField,
    SsnField,
} from "@/components/records/RecordProfileFields"

function deferred() {
    let resolve!: () => void
    let reject!: (error: Error) => void
    const promise = new Promise<void>((res, rej) => {
        resolve = res
        reject = rej
    })
    return { promise, resolve, reject }
}

function openText(onSave: (value: string) => Promise<void>) {
    render(
        <>
            <InlineEditField value="Original" label="Name" onSave={onSave} />
            <button type="button">Elsewhere</button>
        </>,
    )
    fireEvent.click(screen.getByRole("button", { name: "Edit Name" }))
    const input = screen.getByRole("textbox", { name: "Name" })
    expect(input).toHaveFocus()
    return input
}

describe("inline field focus after closing", () => {
    it("returns focus to the value button after Enter saves", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        const input = openText(onSave)
        fireEvent.change(input, { target: { value: "Updated" } })
        fireEvent.keyDown(input, { key: "Enter" })
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus())
        expect(onSave).toHaveBeenCalledWith("Updated")
    })

    it("returns focus to the value button after Enter with no change", () => {
        const input = openText(vi.fn())
        fireEvent.keyDown(input, { key: "Enter" })
        expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus()
    })

    it("returns focus to the value button after Escape", () => {
        const input = openText(vi.fn())
        fireEvent.change(input, { target: { value: "Discarded" } })
        fireEvent.keyDown(input, { key: "Escape" })
        const edit = screen.getByRole("button", { name: "Edit Name" })
        expect(edit).toHaveFocus()
        expect(edit).toHaveTextContent("Original")
    })

    it("returns focus to the value button after the Save and Cancel buttons", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        const input = openText(onSave)
        fireEvent.change(input, { target: { value: "Updated" } })
        const save = screen.getByRole("button", { name: "Save Name" })
        act(() => save.focus())
        fireEvent.click(save)
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus())

        fireEvent.click(screen.getByRole("button", { name: "Edit Name" }))
        const cancel = screen.getByRole("button", { name: "Cancel Name" })
        act(() => cancel.focus())
        fireEvent.click(cancel)
        expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus()
    })

    it("keeps focus in the input while a save is pending and after it fails", async () => {
        const save = deferred()
        const input = openText(vi.fn(() => save.promise))
        fireEvent.change(input, { target: { value: "Updated" } })
        fireEvent.keyDown(input, { key: "Enter" })
        expect(input).toHaveFocus()
        expect(input).toHaveAttribute("readonly")
        expect(screen.getByRole("button", { name: "Save Name" })).toBeDisabled()

        await act(async () => save.reject(new Error("Save unavailable")))
        expect(screen.getByText("Save unavailable")).toBeVisible()
        expect(input).toHaveFocus()
        expect(input).not.toHaveAttribute("readonly")
        expect(input).toHaveValue("Updated")
    })

    it("moves focus from a disabled Save button back to the input when the save fails", async () => {
        const save = deferred()
        const input = openText(vi.fn(() => save.promise))
        fireEvent.change(input, { target: { value: "Updated" } })
        const saveButton = screen.getByRole("button", { name: "Save Name" })
        act(() => saveButton.focus())
        fireEvent.click(saveButton)
        // A browser drops focus from a control that becomes disabled.
        act(() => saveButton.blur())
        await act(async () => save.reject(new Error("Save unavailable")))
        expect(input).toHaveFocus()
    })

    it("leaves focus where the user moved it when a blur save finishes", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        const input = openText(onSave)
        fireEvent.change(input, { target: { value: "Updated" } })
        const elsewhere = screen.getByRole("button", { name: "Elsewhere" })
        act(() => elsewhere.focus())
        await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
        expect(elsewhere).toHaveFocus()
    })

    it("returns focus from the date field after Escape and after Enter", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        render(<InlineDateField value="2026-01-05" label="Due date" onSave={onSave} />)
        fireEvent.click(screen.getByRole("button", { name: "Edit Due date" }))
        const trigger = screen.getByRole("button", { name: "Due date" })
        expect(trigger).toHaveFocus()
        fireEvent.keyDown(trigger, { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit Due date" })).toHaveFocus()

        fireEvent.click(screen.getByRole("button", { name: "Edit Due date" }))
        const again = screen.getByRole("button", { name: "Due date" })
        expect(again).toHaveFocus()
        fireEvent.keyDown(again, { key: "Enter" })
        expect(screen.getByRole("button", { name: "Edit Due date" })).toHaveFocus()
    })

    it("focuses the select field when it opens and returns focus after Cancel and Escape", () => {
        render(
            <InlineSelectField
                value="a"
                label="Education"
                options={[{ value: "a", label: "Alpha" }, { value: "b", label: "Beta" }]}
                onSave={vi.fn()}
            />,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit Education" }))
        expect(screen.getByRole("combobox", { name: "Education" })).toHaveFocus()
        const cancel = screen.getByRole("button", { name: "Cancel Education" })
        act(() => cancel.focus())
        fireEvent.click(cancel)
        expect(screen.getByRole("button", { name: "Edit Education" })).toHaveFocus()

        fireEvent.click(screen.getByRole("button", { name: "Edit Education" }))
        fireEvent.keyDown(screen.getByRole("combobox", { name: "Education" }), { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit Education" })).toHaveFocus()
    })

    it("focuses the height and race fields when they open and returns focus after Cancel", () => {
        render(
            <>
                <InlineHeightField value={5.5} onSave={vi.fn()} />
                <InlineRaceField value="asian" onSave={vi.fn()} />
            </>,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit Height" }))
        expect(screen.getByRole("combobox", { name: "Height feet" })).toHaveFocus()
        const cancelHeight = screen.getByRole("button", { name: "Cancel Height" })
        act(() => cancelHeight.focus())
        fireEvent.click(cancelHeight)
        expect(screen.getByRole("button", { name: "Edit Height" })).toHaveFocus()

        fireEvent.click(screen.getByRole("button", { name: "Edit Race / Ethnicity" }))
        expect(screen.getByRole("combobox", { name: "Race / Ethnicity" })).toHaveFocus()
        const cancelRace = screen.getByRole("button", { name: "Cancel Race / Ethnicity" })
        act(() => cancelRace.focus())
        fireEvent.click(cancelRace)
        expect(screen.getByRole("button", { name: "Edit Race / Ethnicity" })).toHaveFocus()
    })

    it("returns focus from the weight field after Enter and after Escape", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        render(<InlineWeightField value={150} onSave={onSave} />)
        fireEvent.click(screen.getByRole("button", { name: "Edit Weight" }))
        const input = screen.getByRole("spinbutton", { name: "Weight" })
        expect(input).toHaveFocus()
        fireEvent.change(input, { target: { value: "152" } })
        fireEvent.keyDown(input, { key: "Enter" })
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Weight" })).toHaveFocus())

        fireEvent.click(screen.getByRole("button", { name: "Edit Weight" }))
        const again = screen.getByRole("spinbutton", { name: "Weight" })
        expect(again).toHaveFocus()
        fireEvent.keyDown(again, { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit Weight" })).toHaveFocus()
    })

    it("keeps focus in the weight input while a save is pending and after it fails", async () => {
        const save = deferred()
        render(<InlineWeightField value={150} onSave={vi.fn(() => save.promise)} />)
        fireEvent.click(screen.getByRole("button", { name: "Edit Weight" }))
        const input = screen.getByRole("spinbutton", { name: "Weight" })
        fireEvent.change(input, { target: { value: "152" } })
        fireEvent.keyDown(input, { key: "Enter" })
        expect(input).toHaveFocus()
        expect(input).toHaveAttribute("readonly")
        await act(async () => save.reject(new Error("Save unavailable")))
        expect(screen.getByText("Save unavailable")).toBeVisible()
        expect(input).toHaveFocus()
        expect(input).toHaveValue(152)
    })

    it("returns focus to the SSN edit button after Enter and after Escape", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        render(
            <SsnField
                label="SSN"
                maskedValue="***-**-1234"
                revealedValue={null}
                onReveal={vi.fn()}
                onSave={onSave}
                isRevealPending={false}
            />,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit SSN" }))
        const input = screen.getByRole("textbox", { name: "SSN" })
        expect(input).toHaveFocus()
        fireEvent.keyDown(input, { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit SSN" })).toHaveFocus()

        fireEvent.click(screen.getByRole("button", { name: "Edit SSN" }))
        const again = screen.getByRole("textbox", { name: "SSN" })
        expect(again).toHaveFocus()
        fireEvent.change(again, { target: { value: "123-45-6789" } })
        fireEvent.keyDown(again, { key: "Enter" })
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit SSN" })).toHaveFocus())
    })
})

/**
 * Chromium reports document.activeElement as BODY while blur and focusout run; jsdom still reports
 * the old element. This moves focus the Chromium way: focusout with BODY active, then the move
 * completes only if no handler took focus during the blur.
 */
function chromiumMoveFocus(from: HTMLElement, to: HTMLElement | null) {
    const active = vi.spyOn(document, "activeElement", "get").mockReturnValue(document.body)
    try {
        fireEvent.focusOut(from, { relatedTarget: to })
    } finally {
        active.mockRestore()
    }
    if (to && (document.activeElement === from || document.activeElement === document.body || !document.activeElement)) {
        act(() => to.focus())
    }
}

function flushOutsideChecks() {
    return act(() => new Promise<void>((resolve) => setTimeout(resolve, 0)))
}

function renderTextWithNeighbours(onSave: (value: string) => Promise<void>) {
    render(
        <>
            <InlineEditField value="Original" label="Name" onSave={onSave} />
            <InlineEditField value="Second" label="City" onSave={vi.fn().mockResolvedValue(undefined)} />
            <input aria-label="Notes" />
            <div data-testid="blank">Blank area</div>
        </>,
    )
    fireEvent.click(screen.getByRole("button", { name: "Edit Name" }))
    const input = screen.getByRole("textbox", { name: "Name" })
    expect(input).toHaveFocus()
    return input
}

describe("inline field focus when the user leaves (Chromium blur)", () => {
    for (const changed of [false, true]) {
        const kind = changed ? "a changed" : "an unchanged"

        it(`keeps focus on the next control after Tab away from ${kind} value`, async () => {
            const onSave = vi.fn().mockResolvedValue(undefined)
            const input = renderTextWithNeighbours(onSave)
            if (changed) fireEvent.change(input, { target: { value: "Updated" } })
            const notes = screen.getByRole("textbox", { name: "Notes" })
            chromiumMoveFocus(input, notes)
            await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
            await flushOutsideChecks()
            expect(notes).toHaveFocus()
            expect(onSave).toHaveBeenCalledTimes(changed ? 1 : 0)
        })

        it(`opens another field's editor with one click after ${kind} value`, async () => {
            const input = renderTextWithNeighbours(vi.fn().mockResolvedValue(undefined))
            if (changed) fireEvent.change(input, { target: { value: "Updated" } })
            const editCity = screen.getByRole("button", { name: "Edit City" })
            fireEvent.pointerDown(editCity)
            chromiumMoveFocus(input, editCity)
            expect(editCity).toHaveFocus()
            fireEvent.click(editCity)
            await waitFor(() => expect(screen.getByRole("textbox", { name: "City" })).toHaveFocus())
            await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
            await flushOutsideChecks()
            expect(screen.getByRole("textbox", { name: "City" })).toHaveFocus()
        })

        it(`does not pull focus back after a click on a blank area with ${kind} value`, async () => {
            const save = deferred()
            const input = renderTextWithNeighbours(vi.fn(() => save.promise))
            if (changed) fireEvent.change(input, { target: { value: "Updated" } })
            fireEvent.pointerDown(screen.getByTestId("blank"))
            chromiumMoveFocus(input, null)
            act(() => input.blur())
            await flushOutsideChecks()
            await act(async () => save.resolve())
            await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
            expect(screen.getByRole("button", { name: "Edit Name" })).not.toHaveFocus()
        })

        it(`keeps a later focus elsewhere when blur had no related target with ${kind} value`, async () => {
            const save = deferred()
            const input = renderTextWithNeighbours(vi.fn(() => save.promise))
            if (changed) fireEvent.change(input, { target: { value: "Updated" } })
            chromiumMoveFocus(input, null)
            const notes = screen.getByRole("textbox", { name: "Notes" })
            if (document.activeElement === input || document.activeElement === document.body) act(() => notes.focus())
            await flushOutsideChecks()
            await act(async () => save.resolve())
            await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
            expect(notes).toHaveFocus()
        })
    }

    it("keeps focus where the user went when a blur save fails", async () => {
        const save = deferred()
        const input = renderTextWithNeighbours(vi.fn(() => save.promise))
        fireEvent.change(input, { target: { value: "Updated" } })
        const notes = screen.getByRole("textbox", { name: "Notes" })
        chromiumMoveFocus(input, notes)
        await act(async () => save.reject(new Error("Save unavailable")))
        expect(screen.getByText("Save unavailable")).toBeVisible()
        expect(notes).toHaveFocus()
    })

    it("does not return focus when the user leaves while an Enter save runs", async () => {
        const save = deferred()
        const input = renderTextWithNeighbours(vi.fn(() => save.promise))
        fireEvent.change(input, { target: { value: "Updated" } })
        fireEvent.keyDown(input, { key: "Enter" })
        const notes = screen.getByRole("textbox", { name: "Notes" })
        fireEvent.pointerDown(notes)
        chromiumMoveFocus(input, notes)
        await flushOutsideChecks()
        await act(async () => save.resolve())
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toBeInTheDocument())
        expect(notes).toHaveFocus()
    })

    it("still returns focus after Enter and Escape with BODY active during the close", async () => {
        const input = renderTextWithNeighbours(vi.fn().mockResolvedValue(undefined))
        fireEvent.change(input, { target: { value: "Updated" } })
        fireEvent.keyDown(input, { key: "Enter" })
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus())
        fireEvent.click(screen.getByRole("button", { name: "Edit Name" }))
        fireEvent.keyDown(screen.getByRole("textbox", { name: "Name" }), { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus()
    })

    it("leaves the date editor open and focus outside after Tab away", async () => {
        render(
            <>
                <InlineDateField value="2026-01-05" label="Due date" onSave={vi.fn()} />
                <input aria-label="Notes" />
            </>,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit Due date" }))
        const trigger = screen.getByRole("button", { name: "Due date" })
        expect(trigger).toHaveFocus()
        const notes = screen.getByRole("textbox", { name: "Notes" })
        chromiumMoveFocus(trigger, notes)
        await flushOutsideChecks()
        expect(notes).toHaveFocus()
        // An explicit Escape later still returns focus.
        act(() => trigger.focus())
        fireEvent.keyDown(trigger, { key: "Escape" })
        expect(screen.getByRole("button", { name: "Edit Due date" })).toHaveFocus()
    })

    it("does not pull focus back when the user leaves during a Save-button save", async () => {
        const save = deferred()
        render(
            <>
                <InlineWeightField value={150} onSave={vi.fn(() => save.promise)} />
                <input aria-label="Notes" />
            </>,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit Weight" }))
        fireEvent.change(screen.getByRole("spinbutton", { name: "Weight" }), { target: { value: "152" } })
        const saveButton = screen.getByRole("button", { name: "Save Weight" })
        act(() => saveButton.focus())
        fireEvent.click(saveButton)
        const notes = screen.getByRole("textbox", { name: "Notes" })
        fireEvent.pointerDown(notes)
        chromiumMoveFocus(saveButton, notes)
        await flushOutsideChecks()
        await act(async () => save.resolve())
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Weight" })).toBeInTheDocument())
        expect(notes).toHaveFocus()
    })

    it("returns focus after a saving selection made in the select's popup", async () => {
        const onSave = vi.fn().mockResolvedValue(undefined)
        render(
            <InlineSelectField
                value="a"
                label="Education"
                options={[{ value: "a", label: "Alpha" }, { value: "b", label: "Beta" }]}
                onSave={onSave}
            />,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit Education" }))
        const trigger = screen.getByRole("combobox", { name: "Education" })
        fireEvent.click(trigger)
        const option = await screen.findByRole("option", { name: "Beta" })
        // Focus moves into the portal; Chromium gives the trigger's blur no related target.
        chromiumMoveFocus(trigger, null)
        fireEvent.pointerDown(option)
        act(() => option.focus())
        fireEvent.click(option)
        await waitFor(() => expect(onSave).toHaveBeenCalledWith("b"))
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Education" })).toHaveFocus())
    })
})

/** An editor with a portal child, as a select list or calendar has. */
function PortalEditor() {
    const [open, setOpen] = useState(false)
    const { returnTargetRef, editorProps, requestReturn, returnFocusOnClose } =
        useInlineEditorFocus<HTMLButtonElement>(open)
    if (!open) {
        return (
            <button type="button" ref={returnTargetRef} onClick={() => setOpen(true)}>
                Edit probe
            </button>
        )
    }
    return (
        <div {...editorProps}>
            <button type="button" onClick={requestReturn}>
                Request
            </button>
            <button
                type="button"
                onClick={() => {
                    returnFocusOnClose()
                    setOpen(false)
                }}
            >
                Close
            </button>
            {createPortal(<button type="button">In portal</button>, document.body)}
        </div>
    )
}

/** A mouse press on a focusable control: pointerdown, then focusin, in one task. */
function pressInside(element: HTMLElement) {
    fireEvent.pointerDown(element)
    act(() => element.focus())
}

describe("inline field focus when a click stays inside the editor", () => {
    it("returns focus after a click into the field while a Save-button save runs", async () => {
        const save = deferred()
        const input = renderTextWithNeighbours(vi.fn(() => save.promise))
        fireEvent.change(input, { target: { value: "Updated" } })
        const saveButton = screen.getByRole("button", { name: "Save Name" })
        act(() => saveButton.focus())
        fireEvent.click(saveButton)
        pressInside(input)
        fireEvent.click(input)
        await flushOutsideChecks()
        await act(async () => save.resolve())
        await waitFor(() => expect(screen.getByRole("button", { name: "Edit Name" })).toHaveFocus())
    })

    it("returns focus after a click on a portal child while a return is pending", async () => {
        render(<PortalEditor />)
        fireEvent.click(screen.getByRole("button", { name: "Edit probe" }))
        fireEvent.click(screen.getByRole("button", { name: "Request" }))
        const portalButton = screen.getByRole("button", { name: "In portal" })
        pressInside(portalButton)
        fireEvent.click(portalButton)
        await flushOutsideChecks()
        fireEvent.click(screen.getByRole("button", { name: "Close" }))
        expect(screen.getByRole("button", { name: "Edit probe" })).toHaveFocus()
    })

    it("still cancels the return after a click outside while a return is pending", async () => {
        render(
            <>
                <PortalEditor />
                <input aria-label="Notes" />
            </>,
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit probe" }))
        fireEvent.click(screen.getByRole("button", { name: "Request" }))
        const notes = screen.getByRole("textbox", { name: "Notes" })
        pressInside(notes)
        await flushOutsideChecks()
        fireEvent.click(screen.getByRole("button", { name: "Close" }))
        expect(notes).toHaveFocus()
    })
})
