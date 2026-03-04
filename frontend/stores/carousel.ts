import { defineStore } from 'pinia'

interface Slide {
  id: number
  order: number
  title: string
  body: string
  footer: string
}

interface GenerationRecord {
  id: number
  status: string
  tokens_spent: number
  error: string | null
  created_at: string
}

interface Carousel {
  id: string
  title: string
  source_type: 'text' | 'video'
  source_payload: Record<string, any>
  slides_count: number
  language: string
  style_hint: string
  status: string
  design_settings: Record<string, any>
  created_at: string
}

export const useCarouselStore = defineStore('carousel', {
  state: () => ({
    carousels: [] as Carousel[],
    selectedCarousel: null as Carousel | null,
    slides: [] as Slide[],
    activeSlideId: null as number | null,
    loading: false,
    generationId: null as number | null,
    exportId: null as number | null,
    generationStatus: null as string | null,
    exportStatus: null as string | null,
    estimatedTokens: null as number | null,
    exportFileUrl: null as string | null,
    lastError: null as string | null,
    generationHistory: [] as GenerationRecord[]
  }),
  getters: {
    activeSlide(state): Slide | null {
      return state.slides.find((s) => s.id === state.activeSlideId) || null
    }
  },
  actions: {
    async loadCarousels(filters?: { status?: string; lang?: string }) {
      const api = useApi()
      const params: Record<string, string> = {}
      if (filters?.status) params.status = filters.status
      if (filters?.lang) params.lang = filters.lang

      const { data } = await api.get('/carousels', { params })
      this.carousels = data
      if (!this.selectedCarousel && data.length > 0) {
        await this.selectCarousel(data[0].id)
      }
    },

    async createCarousel(payload: {
      title: string
      source_type: 'text' | 'video'
      source_payload: Record<string, any>
      slides_count: number
      language: string
      style_hint: string
    }) {
      const api = useApi()
      const { data } = await api.post('/carousels', payload)
      this.selectedCarousel = data
      await this.loadCarousels()
      await this.loadSlides(data.id)
      return data
    },

    async selectCarousel(id: string) {
      const api = useApi()
      const { data } = await api.get(`/carousels/${id}`)
      this.selectedCarousel = data
      await this.loadSlides(id)
      await this.loadGenerationHistory(id)
    },

    async loadSlides(carouselId: string) {
      const api = useApi()
      const { data } = await api.get(`/carousels/${carouselId}/slides`)
      this.slides = data
      this.activeSlideId = data.length > 0 ? data[0].id : null
    },

    async reorderSlides(items: Array<{ id: number; order: number }>) {
      if (!this.selectedCarousel) return
      const api = useApi()
      const { data } = await api.post(`/carousels/${this.selectedCarousel.id}/slides/reorder`, { items })
      this.slides = data
    },

    async loadGenerationHistory(carouselId?: string) {
      const target = carouselId || this.selectedCarousel?.id
      if (!target) return
      const api = useApi()
      const { data } = await api.get(`/generations/carousel/${target}`)
      this.generationHistory = data
    },

    setActiveSlide(id: number) {
      this.activeSlideId = id
    },

    async updateSlide(slideId: number, patch: Partial<Slide>) {
      if (!this.selectedCarousel) return
      const api = useApi()
      const { data } = await api.patch(`/carousels/${this.selectedCarousel.id}/slides/${slideId}`, patch)
      const idx = this.slides.findIndex((s) => s.id === slideId)
      if (idx >= 0) this.slides[idx] = data
    },

    async estimateGenerationTokens() {
      if (!this.selectedCarousel) return null
      try {
        const api = useApi()
        const { data } = await api.get('/generations/estimate', {
          params: { carousel_id: this.selectedCarousel.id }
        })
        this.estimatedTokens = data.estimated_tokens
        return data.estimated_tokens as number
      } catch {
        this.estimatedTokens = null
        return null
      }
    },

    async generate() {
      if (!this.selectedCarousel) return
      const api = useApi()
      this.generationStatus = 'queued'
      const { data } = await api.post('/generations', { carousel_id: this.selectedCarousel.id })
      this.generationId = data.id
      return await this.streamGeneration(data.id)
    },

    async streamGeneration(generationId: number) {
      const config = useRuntimeConfig()
      this.loading = true
      this.lastError = null
      try {
        if (process.client && typeof EventSource !== 'undefined') {
          const apiKey = localStorage.getItem('api_key') || ''
          const streamUrl = `${config.public.apiBase}/generations/${generationId}/stream${apiKey ? `?api_key=${encodeURIComponent(apiKey)}` : ''}`
          const status = await new Promise<string>((resolve) => {
            const source = new EventSource(streamUrl)
            source.onmessage = (event) => {
              const payload = JSON.parse(event.data)
              this.generationStatus = payload.status
              if (payload.status === 'done' || payload.status === 'failed') {
                if (payload.status === 'failed') this.lastError = payload.error || 'Generation failed'
                source.close()
                resolve(payload.status)
              }
            }
            source.onerror = () => {
              source.close()
              resolve('fallback')
            }
          })

          if (status !== 'fallback') {
            if (this.selectedCarousel) await this.selectCarousel(this.selectedCarousel.id)
            await this.loadGenerationHistory()
            return status
          }
        }
        return await this.pollGeneration(generationId)
      } finally {
        this.loading = false
      }
    },

    async pollGeneration(generationId: number) {
      const api = useApi()
      this.lastError = null
      try {
        for (let i = 0; i < 90; i++) {
          const { data } = await api.get(`/generations/${generationId}`)
          this.generationStatus = data.status
          if (data.status === 'done' || data.status === 'failed') {
            if (this.selectedCarousel) {
              await this.selectCarousel(this.selectedCarousel.id)
            }
            if (data.status === 'failed') {
              this.lastError = data.error || 'Generation failed'
            }
            await this.loadGenerationHistory()
            return data.status
          }
          await new Promise((r) => setTimeout(r, 2000))
        }
        this.lastError = 'Generation timeout'
        this.generationStatus = 'failed'
        return 'failed'
      } catch (error) {
        this.lastError = (error as Error)?.message || 'Generation error'
        this.generationStatus = 'failed'
        return 'failed'
      }
    },

    async saveDesign(patch: Record<string, any>) {
      if (!this.selectedCarousel) return
      const api = useApi()
      const { data } = await api.patch(`/carousels/${this.selectedCarousel.id}/design`, patch)
      this.selectedCarousel = data
    },

    async uploadBackground(file: File): Promise<string> {
      const api = useApi()
      const fd = new FormData()
      fd.append('file', file)
      const { data } = await api.post('/assets/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return data.file_url
    },

    async uploadVideo(file: File): Promise<string> {
      const api = useApi()
      const fd = new FormData()
      fd.append('file', file)
      const { data } = await api.post('/assets/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return data.file_url
    },

    async createExport(options?: { format?: 'png' | 'jpg' | 'webp'; slide_ids?: number[]; as_zip?: boolean }) {
      if (!this.selectedCarousel) return
      const api = useApi()
      this.exportStatus = 'queued'
      const { data } = await api.post('/exports', {
        carousel_id: this.selectedCarousel.id,
        format: options?.format || 'png',
        slide_ids: options?.slide_ids,
        as_zip: options?.as_zip ?? true
      })
      this.exportId = data.id
      return await this.streamExport(data.id)
    },

    async streamExport(exportId: number) {
      const config = useRuntimeConfig()
      this.loading = true
      this.lastError = null
      try {
        if (process.client && typeof EventSource !== 'undefined') {
          const apiKey = localStorage.getItem('api_key') || ''
          const streamUrl = `${config.public.apiBase}/exports/${exportId}/stream${apiKey ? `?api_key=${encodeURIComponent(apiKey)}` : ''}`
          const status = await new Promise<string>((resolve) => {
            const source = new EventSource(streamUrl)
            source.onmessage = (event) => {
              const payload = JSON.parse(event.data)
              this.exportStatus = payload.status
              if (payload.status === 'done') {
                this.exportFileUrl = payload.file_url
                source.close()
                resolve('done')
              }
              if (payload.status === 'failed') {
                this.lastError = payload.error || 'Export failed'
                source.close()
                resolve('failed')
              }
            }
            source.onerror = () => {
              source.close()
              resolve('fallback')
            }
          })
          if (status !== 'fallback') return this.exportFileUrl
        }
        return await this.pollExport(exportId)
      } finally {
        this.loading = false
      }
    },

    async pollExport(exportId: number) {
      const api = useApi()
      this.lastError = null
      try {
        for (let i = 0; i < 120; i++) {
          const { data } = await api.get(`/exports/${exportId}`)
          this.exportStatus = data.status
          if (data.status === 'done') {
            this.exportFileUrl = data.file_url
            return data.file_url
          }
          if (data.status === 'failed') {
            this.lastError = data.error || 'Export failed'
            return null
          }
          await new Promise((r) => setTimeout(r, 2000))
        }
        this.lastError = 'Export timeout'
        this.exportStatus = 'failed'
        return null
      } catch (error) {
        this.lastError = (error as Error)?.message || 'Export error'
        this.exportStatus = 'failed'
        return null
      }
    }
  }
})
