import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { useState } from "react"
import { describe, expect, it, vi } from "vitest"
import { RichTextEditorEmojiPopover } from "@/components/rich-text-editor-emoji-popover"

// Runs the real emoji-picker-react picker inside the real popover.
function Harness({ onSelectEmoji }: { onSelectEmoji: (emoji: string) => void }) {
    const [open, setOpen] = useState(false)
    return <RichTextEditorEmojiPopover open={open} onOpenChange={setOpen} onSelectEmoji={onSelectEmoji} />
}

describe("RichTextEditorEmojiPopover", () => {
    it("fills the popover width, picks by search and returns focus after Escape", async () => {
        const onSelectEmoji = vi.fn()
        render(<Harness onSelectEmoji={onSelectEmoji} />)
        const trigger = screen.getByRole("button", { name: "Insert Emoji" })
        act(() => trigger.focus())
        fireEvent.click(trigger)

        const pickerRoot = await screen.findByTestId("emoji-picker-root")
        const picker = pickerRoot.querySelector<HTMLElement>("[data-epr-part=root]")
        expect(picker).not.toBeNull()
        expect(picker!.style.width).toBe("100%")
        expect(pickerRoot).toHaveClass("[&_[data-epr-part=root]]:w-full")

        const search = screen.getByPlaceholderText("Search emojis")
        await waitFor(() => expect(search).toHaveFocus())
        fireEvent.change(search, { target: { value: "rocket" } })
        fireEvent.keyDown(search, { key: "Enter" })
        await waitFor(() => expect(onSelectEmoji).toHaveBeenCalledWith("🚀"))

        // The first Escape clears the search inside the picker; the next one closes the popover.
        fireEvent.keyDown(search, { key: "Escape" })
        await waitFor(() => expect(search).toHaveValue(""))
        expect(screen.getByTestId("emoji-picker-root")).toBeInTheDocument()
        fireEvent.keyDown(search, { key: "Escape" })
        await waitFor(() => expect(screen.queryByTestId("emoji-picker-root")).not.toBeInTheDocument())
        await waitFor(() => expect(trigger).toHaveFocus())
    })
})
