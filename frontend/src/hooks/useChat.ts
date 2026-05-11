import { useReducer, useCallback } from 'react'
import type { ChatState, ChatAction, ChatMessage } from '../types/chat'
import { generateId } from '../utils/formatters'
import { streamChat } from '../api/chat'
import { STORAGE_KEY_MODEL } from '../utils/constants'

const storedModel = localStorage.getItem(STORAGE_KEY_MODEL) || 'gpt-4o'

const initialState: ChatState = {
  messages: [],
  isStreaming: false,
  currentStreamId: null,
  error: null,
  selectedModel: storedModel,
}

function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'ADD_USER_MESSAGE': {
      const msg: ChatMessage = {
        id: generateId(),
        role: 'user',
        content: action.payload,
        timestamp: new Date().toISOString(),
      }
      return { ...state, messages: [...state.messages, msg], error: null }
    }
    case 'START_STREAMING': {
      const msg: ChatMessage = {
        id: action.payload,
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
      }
      return { ...state, isStreaming: true, currentStreamId: action.payload, messages: [...state.messages, msg] }
    }
    case 'APPEND_TOKEN':
      return {
        ...state,
        messages: state.messages.map(m =>
          m.id === state.currentStreamId ? { ...m, content: m.content + action.payload } : m,
        ),
      }
    case 'FINISH_STREAMING':
      return { ...state, isStreaming: false, currentStreamId: null }
    case 'SET_ERROR':
      return { ...state, error: action.payload, isStreaming: false, currentStreamId: null }
    case 'SET_MODEL':
      localStorage.setItem(STORAGE_KEY_MODEL, action.payload)
      return { ...state, selectedModel: action.payload }
    case 'CLEAR_MESSAGES':
      return { ...state, messages: [] }
    default:
      return state
  }
}

export function useChat() {
  const [state, dispatch] = useReducer(chatReducer, initialState)

  const sendMessage = useCallback(async (content: string) => {
    if (!content.trim() || state.isStreaming) return

    dispatch({ type: 'ADD_USER_MESSAGE', payload: content })
    const streamId = generateId()
    dispatch({ type: 'START_STREAMING', payload: streamId })

    await streamChat(
      content,
      state.messages,
      state.selectedModel,
      (token) => dispatch({ type: 'APPEND_TOKEN', payload: token }),
      () => {},
      () => dispatch({ type: 'FINISH_STREAMING' }),
      (error) => dispatch({ type: 'SET_ERROR', payload: error }),
    )
  }, [state.isStreaming, state.messages, state.selectedModel])

  const setModel = useCallback((model: string) => {
    dispatch({ type: 'SET_MODEL', payload: model })
  }, [])

  const clearMessages = useCallback(() => {
    dispatch({ type: 'CLEAR_MESSAGES' })
  }, [])

  return { state, sendMessage, setModel, clearMessages }
}
