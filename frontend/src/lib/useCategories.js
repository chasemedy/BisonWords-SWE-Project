import { useEffect, useState } from 'react'
import { api } from './api'

let cache = null

export function useCategories() {
  const [categories, setCategories] = useState(cache || [])
  useEffect(() => {
    if (cache) return
    api.get('/categories/').then((data) => {
      cache = data
      setCategories(data)
    }).catch(() => {})
  }, [])
  return categories
}
