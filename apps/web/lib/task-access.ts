type TaskViewer = { user_id: string; role: string } | null | undefined

type TaskParties = {
    created_by_user_id?: string | null
    owner_type?: string | null
    owner_id?: string | null
}

const isAdministrator = (user: TaskViewer) => user?.role === "admin" || user?.role === "developer"

/** The API lets only the creator or an administrator delete a task. */
export function canDeleteTask(user: TaskViewer, task: TaskParties): boolean {
    return Boolean(user) && (isAdministrator(user) || task.created_by_user_id === user?.user_id)
}

/** The API lets the creator, the assigned user or an administrator change a task. */
export function canChangeTask(user: TaskViewer, task: TaskParties): boolean {
    return canDeleteTask(user, task)
        || (Boolean(user) && task.owner_type === "user" && task.owner_id === user?.user_id)
}
