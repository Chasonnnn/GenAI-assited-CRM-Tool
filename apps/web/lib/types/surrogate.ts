/**
 * Surrogate contracts generated from backend OpenAPI with a stable frontend facade.
 */

import type {
    SurrogateListItem as GeneratedSurrogateListItem,
    SurrogateListResponse as GeneratedSurrogateListResponse,
    SurrogateRead as GeneratedSurrogateRead,
    SurrogateSource as GeneratedSurrogateSource,
    SurrogateStatusChange as GeneratedSurrogateStatusChange,
    SurrogateStatusChangePayload as GeneratedSurrogateStatusChangePayload,
    SurrogateStatusChangeResponse as GeneratedSurrogateStatusChangeResponse,
    SurrogateStatusHistory as GeneratedSurrogateStatusHistory,
    SurrogateStatusHistoryRead as GeneratedSurrogateStatusHistoryRead,
} from './surrogate.generated';

export type SurrogateSource = GeneratedSurrogateSource;
export type EmbryoStage = 'day_3' | 'day_5' | 'day_6' | 'unknown';
/** One baby recorded after delivery. The server trims values, stores blanks as null and drops a baby with no values. */
export type DeliveryBaby = {
    name: string | null;
    gender: string | null;
    weight: string | null;
    length: string | null;
};

/** delivery_babies: present replaces the stored list; omitted or null leaves it untouched. */
export type SurrogateStatusChange = Omit<GeneratedSurrogateStatusChange, 'delivery_babies'> & {
    delivery_babies?: DeliveryBaby[] | null;
};
export type SurrogateStatusChangePayload = Omit<GeneratedSurrogateStatusChangePayload, 'delivery_babies'> & {
    delivery_babies?: DeliveryBaby[] | null;
};
export type SurrogateStatusHistoryRead = GeneratedSurrogateStatusHistoryRead;
export type SurrogateStatusHistory = GeneratedSurrogateStatusHistory;

export type SurrogateListItem = Omit<GeneratedSurrogateListItem, 'owner_type'> & {
    owner_type: 'user' | 'queue' | null;
};

export type SurrogateLeadIntakeWarning = {
    field_key: 'email' | 'phone' | 'state' | 'height_ft' | 'weight_lb';
    issue: 'missing_value' | 'invalid_value';
    raw_value: string;
};

export type LatestContactOutcome = {
    outcome: 'reached' | 'no_answer' | 'voicemail' | 'wrong_number' | 'email_bounced';
    at: string;
};

export type SurrogateRead = Omit<
    GeneratedSurrogateRead,
    | 'owner_type'
    | 'height_ft'
    | 'delivery_babies'
    | 'lead_intake_warnings'
    | 'latest_contact_outcome'
> & {
    owner_type: 'user' | 'queue' | null;
    stage_slug: string | null;
    stage_type: string | null;
    age: number | null;
    bmi: number | null;
    last_activity_at: string | null;
    embryo_stage: EmbryoStage | null;
    height_ft: number | string | null;
    delivery_babies: DeliveryBaby[];
    lead_intake_warnings?: SurrogateLeadIntakeWarning[];
    latest_contact_outcome: LatestContactOutcome | null;
};

export type SurrogateListResponse = Omit<GeneratedSurrogateListResponse, 'items'> & {
    items: SurrogateListItem[];
};

export type SurrogateStatusChangeResponse = Omit<
    GeneratedSurrogateStatusChangeResponse,
    'status' | 'surrogate'
> & {
    status: 'applied' | 'pending_approval';
    surrogate?: SurrogateRead | null;
};
