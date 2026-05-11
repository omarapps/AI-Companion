import { useState, useEffect } from 'react'
import type { ModelInfo } from '../types/chat'
import { fetchModels } from '../api/models'

export function useModels() {
  const [models, setModels] = useState<ModelInfo[]>([])
  const [defaultModel, setDefaultModel] = useState<string>('gpt-4o')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchModels()
      .then((data) => {
        setModels(data.models)
        setDefaultModel(data.default_model)
        setLoading(false)
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Failed to load models')
        setLoading(false)
      })
  }, [])

  return { models, defaultModel, loading, error }
}
