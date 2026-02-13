'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import { toast } from 'sonner'
import { io, Socket } from 'socket.io-client'
import { useAuth } from '@/context/AuthContext'

interface AIOSEvent {
  type: string
  payload: any
  timestamp: string
}

interface UseWebSocketOptions {
  url?: string
  projectId?: string
  onFileChange?: (data: { path: string; content: string }) => void
  onBuildComplete?: () => void
  onBuildError?: (error: { message: string; stack: string }) => void
  onAIOSEvent?: (event: AIOSEvent) => void
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const {
    url = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
    projectId,
    onFileChange,
    onBuildComplete,
    onBuildError,
    onAIOSEvent
  } = options

  const [isConnected, setIsConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<any>(null)
  const socketRef = useRef<Socket | null>(null)
  const { user } = useAuth()

  const connect = useCallback(() => {
    if (socketRef.current?.connected) return

    console.log(`🔌 Connecting Socket.IO to ${url}...`)

    // Pass tenant_id in query params for server room assignment
    const query: Record<string, string> = {}
    if (user?.id) {
      query.tenant_id = user.id
    }

    const socket = io(url, {
      transports: ['websocket'],
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 1000,
      query
    })

    socketRef.current = socket

    socket.on('connect', () => {
      setIsConnected(true)
      console.log('✅ Socket.IO connected')
      if (projectId) {
        socket.emit('join_preview', { project_id: projectId })
      }
    })

    socket.on('disconnect', () => {
      setIsConnected(false)
      console.log('❌ Socket.IO disconnected')
    })

    socket.on('connect_error', (err) => {
      console.error('Socket.IO Connection Error:', err)
    })

    // --- Event Handlers ---
    socket.on('file_changed', (data) => {
      setLastMessage(data)
      onFileChange?.(data)
    })

    socket.on('build_complete', () => {
      onBuildComplete?.()
      toast.success('Build complete!')
    })

    socket.on('build_error', (data) => {
      onBuildError?.(data)
      toast.error(`Build error: ${data.message}`)
    })

    // AIOS Events (Queue, Agents, Context)
    socket.on('aios_event', (event: AIOSEvent) => {
      console.log('🧠 AIOS Event:', event)
      setLastMessage(event)
      onAIOSEvent?.(event)

      if (event.type === 'TOKEN_THROTTLE') {
        toast.warning(`⏳ AIOS Throttled: ${event.payload.reason}`)
      }
      if (event.type === 'TASK_STARTED') {
        toast.info(`▶️ Agent ${event.payload.agent_id} started task`)
      }
    })

    // QUEUE_UPDATE for QueueStatus component
    socket.on('QUEUE_UPDATE', (data) => {
      setLastMessage({ type: 'QUEUE_UPDATE', payload: data })
    })

  }, [url, projectId, user, onFileChange, onBuildComplete, onBuildError, onAIOSEvent])

  // Auto-connect on mount
  useEffect(() => {
    connect()

    return () => {
      if (socketRef.current) {
        if (projectId) {
          socketRef.current.emit('leave_preview', { project_id: projectId })
        }
        socketRef.current.disconnect()
        socketRef.current = null
      }
    }
  }, [connect])

  const send = useCallback((event: string, data: any) => {
    if (socketRef.current?.connected) {
      socketRef.current.emit(event, data)
    } else {
      console.warn('Socket not connected')
    }
  }, [])

  return {
    isConnected,
    lastMessage,
    socket: socketRef.current,
    send,
    connect
  }
}
