import { useState, useEffect, useCallback } from 'react'
import type { UserFact, MemoryTask, CalendarEvent, MemoryStats } from '../types/memory'
import * as memoryApi from '../api/memory'

export function useFacts() {
  const [facts, setFacts] = useState<UserFact[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async (category?: string) => {
    setLoading(true)
    try {
      const data = await memoryApi.fetchFacts(category)
      setFacts(data.facts)
      setCategories(data.categories)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const addFact = useCallback(async (data: Partial<UserFact>) => {
    await memoryApi.createFact(data)
    await load()
  }, [load])

  const removeFact = useCallback(async (id: string) => {
    await memoryApi.deleteFact(id)
    await load()
  }, [load])

  return { facts, categories, loading, addFact, removeFact, reload: load }
}

export function useTasks() {
  const [tasks, setTasks] = useState<MemoryTask[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async (status?: string) => {
    setLoading(true)
    try {
      const data = await memoryApi.fetchTasks(status)
      setTasks(data.tasks)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const addTask = useCallback(async (data: Partial<MemoryTask>) => {
    await memoryApi.createTask(data)
    await load()
  }, [load])

  const updateTask = useCallback(async (id: string, data: Partial<MemoryTask>) => {
    await memoryApi.updateTask(id, data)
    await load()
  }, [load])

  const removeTask = useCallback(async (id: string) => {
    await memoryApi.deleteTask(id)
    await load()
  }, [load])

  return { tasks, loading, addTask, updateTask, removeTask, reload: load }
}

export function useEvents() {
  const [events, setEvents] = useState<CalendarEvent[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await memoryApi.fetchEvents()
      setEvents(data.events)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const removeEvent = useCallback(async (id: string) => {
    await memoryApi.deleteEvent(id)
    await load()
  }, [load])

  return { events, loading, removeEvent, reload: load }
}

export function usePreferences() {
  const [preferences, setPreferences] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async (domain?: string) => {
    setLoading(true)
    try {
      const data = await memoryApi.fetchPreferences(domain)
      setPreferences(data.preferences)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const addPreference = useCallback(async (data: { domain: string; key: string; value: string }) => {
    await memoryApi.createPreference(data)
    await load()
  }, [load])

  const removePreference = useCallback(async (id: string) => {
    await memoryApi.deletePreference(id)
    await load()
  }, [load])

  return { preferences, loading, addPreference, removePreference, reload: load }
}

export function useMemoryStats() {
  const [stats, setStats] = useState<MemoryStats | null>(null)

  useEffect(() => {
    memoryApi.fetchMemoryStats().then(setStats).catch(() => {})
  }, [])

  return stats
}
