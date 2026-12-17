import { describe, expect, it } from "vitest"

import { getAcceptMatchChanges } from "@/app/(app)/intended-parents/matches/[id]/components/AcceptMatchDialog"

const ipStages = [
    { id: "ip-new", stage_key: "new", label: "New", order: 1, system_role: "intake" },
    { id: "ip-ready", stage_key: "ready_to_match", label: "Ready to Match", order: 2, system_role: null },
    { id: "ip-matched", stage_key: "matched", label: "Matched", order: 3, system_role: "matched" },
    { id: "ip-delivered", stage_key: "delivered", label: "Delivered", order: 4, system_role: "delivered" },
]

const donorMatch = {
    match_kind: "donor" as const,
    surrogate_id: null,
    surrogate_stage_id: null,
    surrogate_stage_label: null,
}

function ipChanges(intendedParent: { stage_id: string; stage_key: string }) {
    return getAcceptMatchChanges({
        match: donorMatch,
        intendedParent,
        surrogateStages: undefined,
        intendedParentStages: ipStages,
    })
}

describe("getAcceptMatchChanges", () => {
    it("lists the move back to Matched for an intended parent at Delivered", () => {
        expect(ipChanges({ stage_id: "ip-delivered", stage_key: "delivered" })).toEqual([
            "Intended parent stage: Delivered → Matched",
        ])
    })

    it("lists the move for an intended parent at an earlier stage", () => {
        expect(ipChanges({ stage_id: "ip-ready", stage_key: "ready_to_match" })).toEqual([
            "Intended parent stage: Ready to Match → Matched",
        ])
    })

    it("lists no intended parent move when the intended parent is already Matched", () => {
        expect(ipChanges({ stage_id: "ip-matched", stage_key: "matched" })).toEqual([])
    })

    it("finds the current stage by key when the stage id is not in the pipeline", () => {
        expect(ipChanges({ stage_id: "missing", stage_key: "delivered" })).toEqual([
            "Intended parent stage: Delivered → Matched",
        ])
    })
})
