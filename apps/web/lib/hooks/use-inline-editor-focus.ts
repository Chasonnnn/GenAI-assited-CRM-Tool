"use client"

import { useCallback, useMemo, useRef, type FocusEventHandler } from "react"

function focusIsLost() {
    const active = document.activeElement
    return active === null || active === document.body
}

/**
 * Focus handling for an inline editor that swaps with a display control.
 *
 * Spread `editorFocusProps` on the editor's root. React focus events bubble through portals,
 * so focus in the editor's own popups (select lists, calendars) counts as inside the editor.
 * Call `returnFocusOnClose` just before the editor closes: when focus is in the editor, or the
 * focused control was disabled or removed, the control given `returnTargetRef` takes focus as
 * it mounts. Focus the user moved elsewhere stays where it is. Call `keepFocusIn` after a failed
 * save to put focus back on the editor control under the same rule.
 */
export function useInlineEditorFocus<T extends HTMLElement = HTMLElement>() {
    const focusInsideRef = useRef(false)
    const returnPendingRef = useRef(false)

    const ownsFocus = useCallback(() => focusInsideRef.current || focusIsLost(), [])

    const returnTargetRef = useCallback((node: T | null) => {
        if (!node || !returnPendingRef.current) return
        returnPendingRef.current = false
        focusInsideRef.current = false
        node.focus({ preventScroll: true })
    }, [])

    const returnFocusOnClose = useCallback(() => {
        returnPendingRef.current = ownsFocus()
    }, [ownsFocus])

    const keepFocusIn = useCallback(
        (element: HTMLElement | null) => {
            if (element && ownsFocus()) element.focus({ preventScroll: true })
        },
        [ownsFocus],
    )

    const editorFocusProps = useMemo<{
        onFocus: FocusEventHandler<HTMLElement>
        onBlur: FocusEventHandler<HTMLElement>
    }>(
        () => ({
            onFocus: () => {
                focusInsideRef.current = true
            },
            onBlur: () => {
                focusInsideRef.current = false
            },
        }),
        [],
    )

    return { returnTargetRef, editorFocusProps, returnFocusOnClose, keepFocusIn }
}
