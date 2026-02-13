'use client'

import { useState, useEffect, useCallback } from 'react'
import { toast } from 'sonner'
import { useAuth } from '@/context/AuthContext'

// ─── Retry Logic ─────────────────────────────────────────────

interface RetryOptions {
    maxRetries?: number
    initialDelay?: number
    maxDelay?: number
    backoffMultiplier?: number
}

const DEFAULT_RETRY: RetryOptions = {
    maxRetries: 5,
    initialDelay: 1000,
    maxDelay: 30000,
    backoffMultiplier: 2
}

async function fetchWithRetry<T>(
    url: string,
    options: RequestInit = {},
    retryOptions: RetryOptions = DEFAULT_RETRY
): Promise<T> {
    const { maxRetries, initialDelay, maxDelay, backoffMultiplier } = { ...DEFAULT_RETRY, ...retryOptions }

    let lastError: Error | null = null

    for (let attempt = 0; attempt <= maxRetries!; attempt++) {
        try {
            const response = await fetch(url, options)

            if (response.status === 429) {
                const retryAfter = parseInt(response.headers.get('Retry-After') || '5', 10)
                toast.warning(`Rate limited. Retrying in ${retryAfter}s...`)
                await new Promise(resolve => setTimeout(resolve, retryAfter * 1000))
                continue
            }

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`)
            }

            // Handle 204 No Content
            if (response.status === 204) {
                return null as T
            }

            return await response.json()
        } catch (error) {
            lastError = error as Error

            const isNetworkError = error instanceof TypeError && error.message === 'Failed to fetch'
            const isServerError = lastError.message.startsWith('HTTP 5')

            if ((isNetworkError || isServerError) && attempt < maxRetries!) {
                const delay = Math.min(initialDelay! * Math.pow(backoffMultiplier!, attempt), maxDelay!)
                console.log(`Retry ${attempt + 1}/${maxRetries} in ${delay}ms...`)
                await new Promise(resolve => setTimeout(resolve, delay))
            } else {
                throw error
            }
        }
    }

    throw lastError
}

// ─── Main Hook ───────────────────────────────────────────────

export function useApi() {
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const { session, user } = useAuth()

    const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

    const request = useCallback(async <T>(
        endpoint: string,
        options: RequestInit = {}
    ): Promise<T | null> => {
        setLoading(true)
        setError(null)

        try {
            const headers = new Headers(options.headers)
            if (!headers.has('Content-Type')) {
                headers.set('Content-Type', 'application/json')
            }

            // 🔐 Inject Auth & Tenant Headers
            if (session?.access_token) {
                headers.set('Authorization', `Bearer ${session.access_token}`)
            }
            if (user?.id) {
                headers.set('X-Tenant-ID', user.id)
            }

            const data = await fetchWithRetry<T>(
                `${baseUrl}${endpoint}`,
                { ...options, headers }
            )
            return data

        } catch (err: any) {
            const message = err.message || 'Something went wrong'
            setError(message)
            console.error(`API Error (${endpoint}):`, err)
            return null
        } finally {
            setLoading(false)
        }
    }, [baseUrl, session, user])

    return { loading, error, request }
}

// ─── Task Operations Hook ────────────────────────────────────

export function useTasks() {
    const api = useApi()
    const [tasks, setTasks] = useState<any[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<Error | null>(null)

    const fetchTasks = useCallback(async () => {
        try {
            setError(null)
            const data = await api.request<any[]>('/tasks')
            setTasks(data || [])
        } catch (err) {
            setError(err as Error)
            toast.error('Failed to fetch tasks')
        } finally {
            setLoading(false)
        }
    }, [api])

    useEffect(() => {
        fetchTasks()
    }, [fetchTasks])

    const executeTask = useCallback(async (taskId: number) => {
        try {
            await api.request(`/execute/${taskId}`, { method: 'POST' })
            toast.success(`Task ${taskId} started`)
            await fetchTasks()
        } catch (err) {
            toast.error('Failed to execute task')
        }
    }, [api, fetchTasks])

    const updateTask = useCallback(async (taskId: number, data: { title?: string; description?: string }) => {
        try {
            await api.request(`/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(data) })
            toast.success('Task updated')
            await fetchTasks()
        } catch (err) {
            toast.error('Failed to update task')
        }
    }, [api, fetchTasks])

    const reorderTask = useCallback(async (taskId: number, status: string, orderIndex: number) => {
        try {
            await api.request(`/tasks/${taskId}/reorder`, {
                method: 'PATCH',
                body: JSON.stringify({ status, order_index: orderIndex })
            })
            await fetchTasks()
        } catch (err) {
            toast.error('Failed to move task')
        }
    }, [api, fetchTasks])

    const deleteTask = useCallback(async (taskId: number) => {
        try {
            await api.request(`/tasks/${taskId}`, { method: 'DELETE' })
            toast.success('Task deleted')
            await fetchTasks()
        } catch (err) {
            toast.error('Failed to delete task')
        }
    }, [api, fetchTasks])

    return {
        tasks,
        loading,
        error,
        fetchTasks,
        executeTask,
        updateTask,
        reorderTask,
        deleteTask
    }
}
