import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { CaseDetailsPrintView } from "@/components/surrogates/detail/print/CaseDetailsPrintView"

describe("CaseDetailsPrintView", () => {
    it("renders the header without helper copy and maps empty values and the source", () => {
        render(
            <CaseDetailsPrintView
                data={
                    {
                        surrogate: {
                            id: "sur-1",
                            surrogate_number: "S10001",
                            full_name: "Taylor Example",
                            email: "taylor@example.com",
                            phone: null,
                            state: null,
                            created_at: "2026-03-15T12:00:00Z",
                            date_of_birth: null,
                            race: null,
                            height_ft: null,
                            weight_lb: null,
                            bmi: null,
                            source: "manual",
                        },
                        activities: [],
                        tasks: [],
                        show_pregnancy: false,
                        medical_records: [],
                    } as never
                }
            />,
        )

        expect(screen.getByRole("heading", { level: 1, name: "Case Details" })).toBeInTheDocument()
        expect(screen.queryByText("Generated from current case data")).not.toBeInTheDocument()
        expect(screen.getByText("Manual")).toBeInTheDocument()
        expect(screen.queryByText("manual")).not.toBeInTheDocument()
        expect(screen.queryByText("-")).not.toBeInTheDocument()
        expect(screen.getAllByText("—").length).toBeGreaterThan(0)
    })

    it("renders each current medical record as its own section", () => {
        const record = {
            id: "rec-1",
            section: "clinic",
            status: "current",
            effective_date: "2026-01-05",
            end_date: null,
            source: "manual",
            provider_name: null,
            name: "Austin Fertility Center",
            address_line1: "100 Main St",
            address_line2: null,
            city: "Austin",
            state: "TX",
            postal: "78701",
            phone: null,
            fax: null,
            email: null,
            plan_name: null,
            policy_number: null,
            member_id: null,
            group_number: null,
            subscriber_name: null,
            subscriber_dob: null,
            archived_on: null,
            archived_by_name: null,
            revision: 1,
            created_by_name: "Case Manager",
            created_at: "2026-01-05T12:00:00Z",
            corrections: [],
        }
        render(
            <CaseDetailsPrintView
                data={
                    {
                        surrogate: {
                            id: "sur-1",
                            surrogate_number: "S10001",
                            full_name: "Taylor Example",
                            email: "taylor@example.com",
                            phone: null,
                            state: null,
                            created_at: "2026-03-15T12:00:00Z",
                            date_of_birth: null,
                            race: null,
                            height_ft: null,
                            weight_lb: null,
                            bmi: null,
                        },
                        activities: [],
                        tasks: [],
                        show_pregnancy: false,
                        medical_records: [
                            record,
                            { ...record, id: "rec-2", section: "insurance", name: "Blue Shield", subscriber_dob: "1990-05-14" },
                        ],
                    } as never
                }
            />,
        )

        const headings = screen.getAllByRole("heading", { level: 3 }).map((heading) => heading.textContent)
        expect(headings.indexOf("Insurance")).toBeLessThan(headings.indexOf("IVF Clinic"))
        expect(screen.getByText("Austin Fertility Center")).toBeInTheDocument()
        expect(screen.getByText("100 Main St, Austin, TX, 78701")).toBeInTheDocument()
        expect(screen.getByText("Blue Shield")).toBeInTheDocument()
        expect(screen.getByText("May 14, 1990")).toBeInTheDocument()
        expect(screen.queryByText("Pregnancy Tracker")).not.toBeInTheDocument()
    })

    it("renders the API-provided eligibility checklist rows", () => {
        render(
            <CaseDetailsPrintView
                data={
                    {
                        surrogate: {
                            id: "sur-1",
                            surrogate_number: "S10001",
                            full_name: "Taylor Example",
                            email: "taylor@example.com",
                            phone: null,
                            state: null,
                            created_at: "2026-03-15T12:00:00Z",
                            date_of_birth: null,
                            race: null,
                            height_ft: null,
                            weight_lb: null,
                            bmi: null,
                            source: "manual",
                            has_surrogate_experience: true,
                            journey_timing_preference: null,
                            eligibility_checklist: [
                                {
                                    key: "is_age_eligible",
                                    label: "Age Eligible (21-36)",
                                    type: "boolean",
                                    value: true,
                                    display_value: "Yes",
                                },
                                {
                                    key: "journey_timing_preference",
                                    label: "Journey Timing",
                                    type: "text",
                                    value: "months_0_3",
                                    display_value: "0–3 months",
                                },
                            ],
                        },
                        activities: [],
                        tasks: [],
                        show_pregnancy: false,
                        medical_records: [],
                    } as never
                }
            />,
        )

        expect(screen.getByText("Journey Timing")).toBeInTheDocument()
        expect(screen.getByText("0–3 months")).toBeInTheDocument()
        expect(screen.queryByText("Prior Surrogate Experience")).not.toBeInTheDocument()
    })

    describe("delivered babies", () => {
        const emma = { name: "Emma Chen", gender: "Female", weight: "7 lb 11 oz", length: "20 in" }
        const noah = { name: "Noah Chen", gender: "Male", weight: "6 lb 9 oz", length: null }

        function pregnancyRows(deliveryBabies: Array<Record<string, string | null>>) {
            render(
                <CaseDetailsPrintView
                    data={
                        {
                            surrogate: {
                                id: "sur-1",
                                surrogate_number: "S10001",
                                full_name: "Taylor Example",
                                email: "taylor@example.com",
                                created_at: "2026-03-15T12:00:00Z",
                                source: "manual",
                                pregnancy_start_date: "2026-03-27",
                                pregnancy_due_date: "2026-12-14",
                                actual_delivery_date: "2026-12-09",
                                delivery_babies: deliveryBabies,
                            },
                            activities: [],
                            tasks: [],
                            show_pregnancy: true,
                            medical_records: [],
                        } as never
                    }
                />,
            )
            const section = screen.getByRole("heading", { level: 3, name: "Pregnancy Tracker" }).closest("section")
            if (!section) throw new Error("Pregnancy Tracker section not found")
            return Array.from(section.querySelectorAll(":scope > div > div")).map((row) => [
                row.children[0]?.textContent,
                row.children[1]?.textContent,
            ])
        }

        it("prints unnumbered rows for one baby", () => {
            expect(pregnancyRows([emma]).slice(3)).toEqual([
                ["Baby Name", "Emma Chen"],
                ["Gender", "Female"],
                ["Weight", "7 lb 11 oz"],
                ["Length", "20 in"],
            ])
        })

        it("prints unnumbered empty rows when no baby is stored", () => {
            expect(pregnancyRows([]).slice(3)).toEqual([
                ["Baby Name", "—"],
                ["Gender", "—"],
                ["Weight", "—"],
                ["Length", "—"],
            ])
        })

        it("prints numbered rows for two babies", () => {
            expect(pregnancyRows([emma, noah]).slice(3)).toEqual([
                ["Baby 1 Name", "Emma Chen"],
                ["Baby 1 Gender", "Female"],
                ["Baby 1 Weight", "7 lb 11 oz"],
                ["Baby 1 Length", "20 in"],
                ["Baby 2 Name", "Noah Chen"],
                ["Baby 2 Gender", "Male"],
                ["Baby 2 Weight", "6 lb 9 oz"],
                ["Baby 2 Length", "—"],
            ])
        })
    })
})
