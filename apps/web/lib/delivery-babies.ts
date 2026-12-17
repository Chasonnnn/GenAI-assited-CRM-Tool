import type { DeliveryBaby } from "@/lib/types/surrogate"

/** Babies a surrogate can record in one request; the API rejects more. */
export const MAX_DELIVERY_BABIES = 6

export const EMPTY_DELIVERY_BABY: DeliveryBaby = { name: null, gender: null, weight: null, length: null }

const DELIVERY_BABY_FIELDS = ["name", "gender", "weight", "length"] as const

export type DeliveryBabyField = (typeof DELIVERY_BABY_FIELDS)[number]

function cleanValue(value: string | null | undefined): string | null {
    const trimmed = value?.trim() ?? ""
    return trimmed ? trimmed : null
}

export function deliveryBabyHasValue(baby: DeliveryBaby): boolean {
    return DELIVERY_BABY_FIELDS.some((field) => cleanValue(baby[field]) !== null)
}

/** Mirrors the server: values are trimmed, blanks become null and a baby with no values is dropped. */
export function normalizeDeliveryBabies(babies: readonly DeliveryBaby[] | null | undefined): DeliveryBaby[] {
    return (babies ?? [])
        .map((baby) => ({
            name: cleanValue(baby.name),
            gender: cleanValue(baby.gender),
            weight: cleanValue(baby.weight),
            length: cleanValue(baby.length),
        }))
        .filter(deliveryBabyHasValue)
}

export function sameDeliveryBabies(a: readonly DeliveryBaby[], b: readonly DeliveryBaby[]): boolean {
    return (
        a.length === b.length &&
        a.every((baby, index) => DELIVERY_BABY_FIELDS.every((field) => baby[field] === b[index]?.[field]))
    )
}
