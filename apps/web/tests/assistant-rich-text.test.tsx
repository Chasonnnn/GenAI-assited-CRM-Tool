import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { AssistantRichText } from "@/components/ai/AssistantRichText"

describe("AssistantRichText", () => {
    it("renders common assistant Markdown and keeps unsafe links inert", async () => {
        const { container } = render(
            <AssistantRichText
                content={[
                    "Conversion is **0.5%**.",
                    "",
                    "### Funnel Actions",
                    "* **Data:** 6 contacted leads",
                    "* [Good link](https://example.com)",
                    "* [Bad link](javascript:alert(1))",
                    "<script>alert(1)</script>",
                ].join("\n")}
            />,
        )

        expect(await screen.findByText("0.5%", { selector: "strong" })).toBeInTheDocument()
        expect(screen.getByRole("heading", { level: 3, name: "Funnel Actions" })).toBeInTheDocument()
        expect(screen.getByText("Data:", { selector: "strong" })).toBeInTheDocument()
        expect(screen.getByRole("link", { name: "Good link" })).toHaveAttribute("href", "https://example.com")
        expect(screen.queryByRole("link", { name: "Bad link" })).not.toBeInTheDocument()
        expect(container.querySelector("script")).toBeNull()
    })

    // These cases run the real markdown-it and linkify-it. They pin the link detection that
    // assistant replies had before linkify-it 6 changed its defaults.
    it.each([
        ["bare domain", "Visit example.com today", "example.com", "http://example.com"],
        ["www domain before a period", "See www.example.com.", "www.example.com", "http://www.example.com"],
        ["bare domain with a query before a semicolon", "Try example.org/path?q=1;", "example.org/path?q=1", "http://example.org/path?q=1"],
        ["URL before a period", "Go to https://example.com/path.", "https://example.com/path", "https://example.com/path"],
        ["URL before a comma", "https://example.com/page?x=1, then", "https://example.com/page?x=1", "https://example.com/page?x=1"],
        ["URL before an exclamation mark", "Read https://example.com/foo!", "https://example.com/foo", "https://example.com/foo"],
        ["URL before a question mark", "Is it https://example.com/faq?", "https://example.com/faq", "https://example.com/faq"],
        ["URL inside parentheses", "Wrapped (see https://example.com/docs).", "https://example.com/docs", "https://example.com/docs"],
        ["URL with balanced parentheses", "Wrapped (https://example.com/a_(b)) here", "https://example.com/a_(b)", "https://example.com/a_(b)"],
        ["URL with user info", "http://user:pass@example.com/x", "http://user:pass@example.com/x", "http://user:pass@example.com/x"],
        ["email before a period", "Email jane@example.com.", "jane@example.com", "mailto:jane@example.com"],
        ["mailto link", "Write to mailto:jane@example.com", "mailto:jane@example.com", "mailto:jane@example.com"],
    ])("links a %s", async (_case, content, name, href) => {
        render(<AssistantRichText content={content} />)

        const links = await screen.findAllByRole("link")
        expect(links).toHaveLength(1)
        expect(links[0]).toHaveAccessibleName(name)
        expect(links[0]).toHaveAttribute("href", href)
        expect(links[0]).toHaveAttribute("target", "_blank")
    })

    it.each([
        ["version numbers and IP addresses", "Version 1.2.3 and 192.168.0.1"],
        ["file names with unknown extensions", "Open notes.txt"],
        ["phone numbers and amounts", "Phone 555-1234 and $10.50"],
    ])("does not link %s", (_case, content) => {
        render(<AssistantRichText content={content} />)

        expect(screen.getByText(content)).toBeInTheDocument()
        expect(screen.queryByRole("link")).not.toBeInTheDocument()
    })
})
