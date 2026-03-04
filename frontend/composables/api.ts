import axios from 'axios'

export const useApi = () => {
  const config = useRuntimeConfig()
  const client = axios.create({
    baseURL: config.public.apiBase,
    timeout: 60000
  })
  client.interceptors.request.use((request) => {
    if (process.client) {
      const apiKey = localStorage.getItem('api_key') || ''
      if (apiKey) {
        request.headers = request.headers || {}
        request.headers['X-API-Key'] = apiKey
      }
    }
    return request
  })
  return client
}
