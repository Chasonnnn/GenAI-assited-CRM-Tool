import { render, screen, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"
import { USMapChart } from "@/components/charts/us-map-chart"

// Runs the real react-simple-maps components; only the network fetch of the atlas is replaced.
function square(id: string, name: string, [lon, lat]: [number, number]) {
    return {
        type: "Feature",
        id,
        properties: { name },
        geometry: {
            type: "Polygon",
            coordinates: [[[lon, lat], [lon, lat + 1], [lon + 1, lat + 1], [lon + 1, lat], [lon, lat]]],
        },
    }
}

const atlas = {
    type: "FeatureCollection",
    features: [square("06", "California", [-120, 36]), square("36", "New York", [-75, 42])],
}

describe("USMapChart", () => {
    afterEach(() => vi.restoreAllMocks())

    it("renders each state with its count color and the CSS hover style", async () => {
        const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(atlas)))

        const { container } = render(
            <USMapChart data={[{ state: "CA", count: 10 }, { state: "TX", count: 5 }]} />,
        )

        await waitFor(() => expect(container.querySelectorAll("path.rsm-geography")).toHaveLength(2))
        expect(fetchSpy).toHaveBeenCalledWith("https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json")

        const [california, newYork] = Array.from(container.querySelectorAll<SVGPathElement>("path.rsm-geography"))
        expect(california).toHaveAttribute("fill", "#0284c7")
        expect(newYork).toHaveAttribute("fill", "#f5f5f5")
        for (const state of [california, newYork]) {
            expect(state).toHaveAttribute("d", expect.stringMatching(/^M/))
            expect(state).toHaveClass("cursor-pointer", "outline-none", "hover:fill-[#60a5fa]", "focus-visible:fill-[#60a5fa]")
            // A click must not keep the hover color: only keyboard focus highlights a state.
            expect(state).not.toHaveClass("focus:fill-[#60a5fa]")
            expect(state).not.toHaveAttribute("style")
            expect(state).toHaveAttribute("tabindex", "0")
        }
        expect(screen.getByText("Total: 15 surrogates")).toBeInTheDocument()
    })
})
