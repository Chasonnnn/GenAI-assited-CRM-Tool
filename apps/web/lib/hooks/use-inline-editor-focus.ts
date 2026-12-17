"use client"

import { useCallback, useEffect, useMemo, useRef, type FocusEvent, type PointerEvent } from "react"

/**
 * Focus handling for an inline editor that swaps with a display control.
 *
 * Focus returns to the display control only after an explicit action: call `requestReturn` for
 * Enter, Escape, the Save and Cancel buttons, and a selection that saves. A blur never requests
 * a return, so focus stays where the user moved it whether the value was unchanged, saved or
 * failed to save.
 *
 * Spread `editorProps` on the editor root. React focus and pointer events bubble through portals,
 * so the editor's own popups (select lists, calendars) count as inside it. Between the request and
 * the close, focus or a pointer press that lands outside the editor cancels the request: a user who
 * tabs or clicks away while a save runs keeps their place.
 */
export function useInlineEditorFocus<T extends HTMLElement = HTMLElement>(active: boolean) {
    const requestedRef = useRef(false)
    const returnPendingRef = useRef(false)
    // Every event the editor's own handlers saw. A click sends pointerdown and focusin in one task,
    // so keeping only the last event would count the pointerdown as outside.
    const seenInsideRef = useRef(new WeakSet<Event>())

    useEffect(() => {
        if (!active) return
        // Capture sees every focus move and press, even one a handler stops. The check waits until
        // the event finishes, so the editor's own React handlers have marked it first.
        const onOutsideCandidate = (event: Event) => {
            if (!requestedRef.current) return
            setTimeout(() => {
                if (!seenInsideRef.current.has(event)) requestedRef.current = false
            }, 0)
        }
        document.addEventListener("focusin", onOutsideCandidate, true)
        document.addEventListener("pointerdown", onOutsideCandidate, true)
        return () => {
            document.removeEventListener("focusin", onOutsideCandidate, true)
            document.removeEventListener("pointerdown", onOutsideCandidate, true)
        }
    }, [active])

    const requestReturn = useCallback(() => {
        requestedRef.current = true
    }, [])

    /** Call just before the editor closes. */
    const returnFocusOnClose = useCallback(() => {
        returnPendingRef.current = requestedRef.current
        requestedRef.current = false
    }, [])

    /** Call after a failed save: an explicit save keeps focus on `element`; a blur save does not. */
    const keepFocusIn = useCallback((element: HTMLElement | null) => {
        const requested = requestedRef.current
        requestedRef.current = false
        if (requested && element) element.focus({ preventScroll: true })
    }, [])

    const returnTargetRef = useCallback((node: T | null) => {
        if (!node || !returnPendingRef.current) return
        returnPendingRef.current = false
        node.focus({ preventScroll: true })
    }, [])

    const editorProps = useMemo(
        () => ({
            onFocus: (event: FocusEvent<HTMLElement>) => {
                seenInsideRef.current.add(event.nativeEvent)
            },
            onPointerDown: (event: PointerEvent<HTMLElement>) => {
                seenInsideRef.current.add(event.nativeEvent)
            },
        }),
        [],
    )

    return { returnTargetRef, editorProps, requestReturn, returnFocusOnClose, keepFocusIn }
}
