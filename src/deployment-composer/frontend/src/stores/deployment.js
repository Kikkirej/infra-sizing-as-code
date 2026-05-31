import { defineStore } from 'pinia'
import axios from 'axios'

const api = axios.create({ baseURL: '/composer/api' })
const editorApi = axios.create({ baseURL: '/editor/api' })

export const useDeploymentStore = defineStore('deployment', {
  state: () => ({
    deployments: [],
    current: null,
    catalogue: [],
    units: [],
  }),

  getters: {
    unresolvedFormulas(state) {
      if (!state.current) return []
      const unresolved = []
      for (const comp of state.current.components) {
        for (const field of ['cpu', 'memory']) {
          const tv = comp[field]
          if (tv && tv.type === 'dynamic') {
            const vars = [...tv.formula.matchAll(/\{(\w+)\}/g)].map(m => m[1])
            for (const v of vars) {
              const val = comp.formula_variables?.[v]
              if (val === undefined || val === null || val === '') {
                unresolved.push({ componentLabel: comp.label, field, variable: v })
              } else {
                try {
                  const expr = tv.formula.replace(/\{(\w+)\}/g, (_, name) =>
                    String(comp.formula_variables[name] ?? 0)
                  )
                  const result = Function('"use strict"; return (' + expr + ')')()
                  if (!isFinite(result) || result <= 0) {
                    unresolved.push({ componentLabel: comp.label, field, variable: v })
                  }
                } catch {
                  unresolved.push({ componentLabel: comp.label, field, variable: v })
                }
              }
            }
          }
        }
      }
      return unresolved
    },

    isExportReady(state) {
      if (!state.current) return false
      if (state.current.components.length === 0) return false
      return this.unresolvedFormulas.length === 0
    },
  },

  actions: {
    async fetchDeployments() {
      const { data } = await api.get('/deployments')
      this.deployments = data
    },

    async fetchDeployment(name) {
      const { data } = await api.get(`/deployments/${name}`)
      this.current = data
      return data
    },

    async createDeployment(name) {
      const { data } = await api.post('/deployments', { name })
      this.current = data
      this.deployments.push({
        name: data.name,
        status: data.status,
        export_version: data.export_version,
        last_modified: data.last_modified,
        component_count: 0,
      })
      return data
    },

    async fetchCatalogue() {
      const { data } = await api.get('/catalogue')
      this.catalogue = data
      return data
    },

    async fetchUnits() {
      try {
        const { data } = await editorApi.get('/units')
        this.units = data.units ?? []
      } catch {
        this.units = ['vCPU', 'GB', 'GiB', 'TB', 'TiB', 'GHz', 'MHz']
      }
    },

    addManualComponent() {
      if (!this.current) return
      const maxPos = this.current.components.reduce((m, c) => Math.max(m, c.position), 0)
      this.current.components.push({
        position: maxPos + 1,
        label: 'New Server',
        source_product: 'manual',
        source_size: 'manual',
        source_flavour: 'manual',
        prefix_text: '',
        suffix_text: '',
        system: 'Server',
        count: 1,
        cpu: { type: 'static', value: 4, unit: this.units[0] ?? 'vCPU' },
        cpu_clocking: '',
        memory: { type: 'static', value: 16, unit: 'GB' },
        disk: [],
        network: [],
        software: [],
        comment: '',
        formula_variables: {},
      })
    },

    async importFlavour(product, size, flavour) {
      if (!this.current) return
      const { data } = await api.get(`/catalogue/${product}/${size}/${flavour}`)
      for (const server of data.servers) {
        const maxPos = this.current.components.reduce((m, c) => Math.max(m, c.position), 0)
        this.current.components.push({
          position: maxPos + 1,
          label: data.display_name,
          source_product: product,
          source_size: size,
          source_flavour: flavour,
          prefix_text: '',
          suffix_text: '',
          system: server.system,
          count: server.count ?? 1,
          cpu: server.cpu,
          cpu_clocking: server.cpu_clocking ?? '',
          memory: server.memory,
          disk: server.disk ?? [],
          network: server.network ?? [],
          software: server.software ?? [],
          comment: server.comment ?? '',
          formula_variables: {},
        })
      }
    },

    async saveDeployment() {
      if (!this.current) return
      const { data } = await api.put(`/deployments/${this.current.name}`, this.current)
      this.current = data
      return data
    },

    async removeComponent(position) {
      if (!this.current) return
      this.current.components = this.current.components.filter(c => c.position !== position)
      await this.saveDeployment()
    },

    async exportDeployment(author, notes) {
      if (!this.current) return
      const { data } = await api.post(`/deployments/${this.current.name}/export`, { author, notes })
      this.current = data
      return data
    },

    async revertDeployment() {
      if (!this.current) return
      const { data } = await api.post(`/deployments/${this.current.name}/revert`)
      this.current = data
      return data
    },
  },
})
