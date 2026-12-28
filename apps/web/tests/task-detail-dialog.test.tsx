import { afterAll, beforeEach, describe, expect, it, vi } from "vitest"
import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { TaskDetailDialog } from "@/components/tasks/TaskDetailDialog"
import SurrogateTasksPage from "@/app/(app)/surrogates/[id]/tasks/page"
import type { TaskRead } from "@/lib/api/tasks"

// A US zone, set before modules build their Intl formatters, so a date-only due date read as
// UTC midnight would show the previous day.
const originalTimeZone = vi.hoisted(() => {
    const original = process.env.TZ
    process.env.TZ = "America/New_York"
    return original
})
afterAll(() => {
    if (originalTimeZone === undefined) delete process.env.TZ
    else process.env.TZ = originalTimeZone
})

const mocks = vi.hoisted(() => ({ task: vi.fn(), save: vi.fn(), close: vi.fn(), remove: vi.fn(), auth: vi.fn(), permissions: vi.fn(), toggle: vi.fn() }))
vi.mock("@/lib/hooks/use-tasks", () => ({
    useTask: mocks.task,
    useTasks: () => ({ data: { items: [fullTask] } }),
}))
vi.mock("@/lib/auth-context", () => ({ useAuth: mocks.auth }))
vi.mock("@/lib/hooks/use-permissions", () => ({ useEffectivePermissions: () => ({ data: mocks.permissions() }) }))
vi.mock("@/components/surrogates/detail/SurrogateDetailLayout/context", () => ({ useSurrogateDetailData: () => ({ effectivePermissions: mocks.permissions() }) }))
vi.mock("@/components/tasks/TaskRelatedRecordPicker", () => ({ TaskRelatedRecordPicker: () => null }))
vi.mock("next/navigation", () => ({ useParams: () => ({ id: "surrogate-1" }), useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }))
vi.mock("@/lib/hooks/use-surrogates", () => ({ useSurrogate: () => ({ data: { full_name: "Surrogate" } }) }))
vi.mock("@/lib/hooks/use-task-actions", () => ({ useTaskActions: () => ({ update: mocks.save, remove: mocks.remove, create: vi.fn(), toggle: mocks.toggle, isCreating: false, isDeleting: false }) }))
vi.mock("@/components/surrogates/AddSurrogateTaskDialog", () => ({ AddSurrogateTaskDialog: () => null }))
vi.mock("@/components/surrogates/tabs/SurrogateTasksTab", () => ({ SurrogateTasksTab: ({ onTaskClick, canCreateTask, canToggleTask, onTaskToggle }: {
    onTaskClick: (task: object) => void; canCreateTask: boolean; canToggleTask: (task: TaskRead) => boolean; onTaskToggle: (id: string, completed: boolean) => void
}) => <>
    <button onClick={() => onTaskClick(fullTask)}>Open listed task</button>
    <button disabled={!canCreateTask}>Create listed task</button>
    <button disabled={!canToggleTask(fullTask)} onClick={() => onTaskToggle(fullTask.id, false)}>Complete listed task</button>
</> }))

const fullTask = {
    id: "task-1", title: "Review screening", description: "Existing screening instructions", task_type: "review",
    surrogate_id: "surrogate-1", surrogate_number: "S10001", intended_parent_id: null, donor_id: null, donor_number: null, donor_type: null, donor_name: null,
    owner_type: "user", owner_id: "another-owner", owner_name: "Owner", created_by_user_id: "user-1", created_by_name: "Creator",
    due_date: "2026-09-10", due_time: null, duration_minutes: null, is_completed: false, completed_at: null, completed_by_name: null, completed_by_user_id: null, created_at: "2026-09-01T00:00:00Z", updated_at: "2026-09-01T00:00:00Z",
} satisfies TaskRead
const props = { taskId: fullTask.id, onClose: mocks.close, onSave: mocks.save, onDelete: mocks.remove, isDeleting: false }

describe("TaskDetailDialog", () => {
    beforeEach(() => {
        vi.clearAllMocks()
        mocks.permissions.mockReturnValue({ policy_version: 1, permissions: ["edit_tasks", "delete_tasks"] })
        mocks.auth.mockReturnValue({ user: { user_id: "user-1", role: "case_manager" } })
        mocks.task.mockReturnValue({ data: fullTask, isLoading: false, isError: false })
        mocks.save.mockResolvedValue({})
    })

    it("loads full details and preserves the description when only the title changes", async () => {
        render(<TaskDetailDialog {...props} />)
        expect(mocks.task).toHaveBeenCalledWith(fullTask.id)
        expect(screen.getByLabelText("Description")).toHaveValue(fullTask.description)
        fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Updated title" } })
        fireEvent.click(screen.getByRole("button", { name: "Save changes" }))
        await waitFor(() => expect(mocks.save).toHaveBeenCalledWith(fullTask.id, expect.objectContaining({ title: "Updated title", description: fullTask.description })))
    })

    it("blocks editing during loading and failed fetches, then retries full details", () => {
        mocks.task.mockReturnValue({ data: undefined, isLoading: true })
        const { rerender } = render(<TaskDetailDialog {...props} />)
        expect(screen.getByRole("status")).toHaveTextContent("Loading task")
        expect(screen.queryByRole("button", { name: "Save changes" })).not.toBeInTheDocument()
        const retry = vi.fn()
        mocks.task.mockReturnValue({ data: undefined, isError: true, refetch: retry })
        rerender(<TaskDetailDialog {...props} />)
        expect(screen.getByRole("alert")).toHaveTextContent("Failed to load task")
        expect(screen.queryByLabelText("Description")).not.toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Delete task" })).not.toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: "Retry task" }))
        expect(retry).toHaveBeenCalledOnce()
        mocks.task.mockReturnValue({ data: fullTask, isError: false })
        rerender(<TaskDetailDialog {...props} />)
        expect(screen.getByLabelText("Description")).toHaveValue(fullTask.description)
    })

    it("links a review task to its form submission in the edit and read-only views", () => {
        const reviewTask = { ...fullTask, form_submission_id: "submission-1", form_id: "form-1", form_name: "Surrogate Application" }
        mocks.task.mockReturnValue({ data: reviewTask, isLoading: false, isError: false })
        const { unmount } = render(<TaskDetailDialog {...props} />)
        expect(screen.getByLabelText("Description")).toBeInTheDocument()
        expect(screen.getByRole("link", { name: "Surrogate Application" })).toHaveAttribute("href", "/automation/form-submissions?form=form-1")
        unmount()

        mocks.auth.mockReturnValue({ user: { user_id: "not-owner-or-creator", role: "case_manager" } })
        mocks.task.mockReturnValue({ data: { ...reviewTask, form_name: null }, isLoading: false, isError: false })
        render(<TaskDetailDialog {...props} />)
        expect(screen.queryByLabelText("Description")).not.toBeInTheDocument()
        expect(screen.getByRole("link", { name: "Open submission" })).toHaveAttribute("href", "/automation/form-submissions?form=form-1")
    })

    it("shows the due time of a review task whose time carries seconds", async () => {
        const reviewTask = { ...fullTask, due_date: "2026-10-09", due_time: "16:00:12.345678", form_submission_id: "submission-1", form_id: "form-1" }
        mocks.task.mockReturnValue({ data: reviewTask, isLoading: false, isError: false })
        render(<TaskDetailDialog {...props} />)
        expect(screen.getByLabelText("Due Time")).toHaveValue("16:00")
        fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Review application" } })
        fireEvent.click(screen.getByRole("button", { name: "Save changes" }))
        await waitFor(() => expect(mocks.save).toHaveBeenCalledWith(fullTask.id, expect.objectContaining({ due_date: "2026-10-09", due_time: "16:00:00" })))
    })

    it("shows the due time in the read-only view", () => {
        mocks.auth.mockReturnValue({ user: { user_id: "not-owner-or-creator", role: "case_manager" } })
        mocks.task.mockReturnValue({ data: { ...fullTask, due_date: "2026-10-09", due_time: "16:00:12.345678" }, isLoading: false, isError: false })
        render(<TaskDetailDialog {...props} />)
        expect(screen.getByText(/Oct 9, 2026 · 4:00 PM/)).toBeInTheDocument()
    })

    it("uses creator metadata from full details and shows read-only data for others", () => {
        mocks.auth.mockReturnValue({ user: { user_id: "not-owner-or-creator", role: "case_manager" } })
        render(<TaskDetailDialog {...props} />)
        expect(screen.getByText(fullTask.description)).toBeInTheDocument()
        expect(screen.queryByRole("button", { name: "Save changes" })).not.toBeInTheDocument()
    })

    it("offers Delete to the creator but not to the assigned user", () => {
        const view = render(<TaskDetailDialog {...props} />)
        expect(screen.getByRole("button", { name: /delete/i })).toBeInTheDocument()
        view.unmount()
        mocks.auth.mockReturnValue({ user: { user_id: "another-owner", role: "case_manager" } })
        render(<TaskDetailDialog {...props} />)
        expect(screen.getByRole("button", { name: "Save changes" })).toBeInTheDocument()
        expect(screen.queryByRole("button", { name: /delete/i })).not.toBeInTheDocument()
    })

    it("disables completion of a colleague's task under the first policy version", () => {
        mocks.auth.mockReturnValue({ user: { user_id: "not-owner-or-creator", role: "case_manager" } })
        render(<SurrogateTasksPage />)
        expect(screen.getByRole("button", { name: "Complete listed task" })).toBeDisabled()
    })

    it('keeps Operations tasks readable and requires separate task actions under v2', () => {
        mocks.auth.mockReturnValue({ user: { user_id: 'user-1', role: 'operations' } })
        mocks.permissions.mockReturnValue({ policy_version: 2, permissions: ['view_tasks'] })
        const view = render(<SurrogateTasksPage />)
        expect(screen.getByRole('button', { name: 'Create listed task' })).toBeDisabled()
        expect(screen.getByRole('button', { name: 'Complete listed task' })).toBeDisabled()
        fireEvent.click(screen.getByRole('button', { name: 'Open listed task' }))
        expect(screen.getByText(fullTask.description)).toBeInTheDocument()
        expect(screen.queryByRole('button', { name: 'Save changes' })).not.toBeInTheDocument()
        expect(mocks.toggle).not.toHaveBeenCalled()
        mocks.permissions.mockReturnValue({ policy_version: 2, permissions: ['view_tasks', 'create_tasks', 'edit_tasks'] })
        view.rerender(<SurrogateTasksPage />)
        expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled()
        expect(screen.getByRole('button', { name: 'Create listed task', hidden: true })).toBeEnabled()
        expect(screen.getByRole('button', { name: 'Complete listed task', hidden: true })).toBeEnabled()
    })

    it("fetches full details from surrogate list selections before editing", async () => {
        render(<SurrogateTasksPage />)
        expect(mocks.task).not.toHaveBeenCalled()
        fireEvent.click(screen.getByRole("button", { name: "Open listed task" }))
        expect(mocks.task).toHaveBeenCalledWith(fullTask.id)
        expect(screen.getByLabelText("Description")).toHaveValue(fullTask.description)
        fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Revised review" } })
        fireEvent.click(screen.getByRole("button", { name: "Save changes" }))
        await waitFor(() => expect(mocks.save).toHaveBeenCalledWith(fullTask.id, expect.objectContaining({ description: fullTask.description })))
    })
})
