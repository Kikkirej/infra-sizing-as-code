<template>
  <div class="view">
    <div class="view-header">
      <h2>Fine-tune — {{ store.current?.name }}</h2>
      <div class="gate-indicator" :class="store.isExportReady ? 'gate-ok' : 'gate-blocked'">
        <template v-if="store.isExportReady">✓ All formulas resolved — Export ready</template>
        <template v-else>
          ✗ {{ store.unresolvedFormulas.length }} unresolved field(s):
          <ul>
            <li v-for="u in store.unresolvedFormulas" :key="`${u.componentLabel}-${u.field}-${u.variable}`">
              {{ u.componentLabel }} / {{ u.field }} — missing <code>{{ u.variable }}</code>
            </li>
          </ul>
        </template>
      </div>
    </div>

    <div v-if="!store.current" class="loading">Loading…</div>

    <div v-else>
      <div class="deployment-prefix">
        <label>Deployment Prefix Text</label>
        <textarea v-model="store.current.prefix_text" rows="3" @change="save" />
      </div>

      <div class="components">
        <div
          v-for="(comp, idx) in sortedComponents"
          :key="comp.position"
          class="component-row"
        >
          <div class="reorder-buttons">
            <button @click="moveUp(idx)" :disabled="idx === 0">▲</button>
            <button @click="moveDown(idx)" :disabled="idx === sortedComponents.length - 1">▼</button>
          </div>
          <ComponentCard
            :component="comp"
            @update:component="updateComponent(idx, $event)"
          />
          <button
            class="btn-remove"
            :disabled="store.current.status !== 'draft'"
            @click="removeComp(comp.position)"
          >
            Remove
          </button>
        </div>
      </div>

      <div class="deployment-suffix">
        <label>Deployment Suffix Text</label>
        <textarea v-model="store.current.suffix_text" rows="3" @change="save" />
      </div>

      <div class="action-bar">
        <router-link :to="`/${store.current.name}/add`" class="btn-secondary">Add more flavours</router-link>
        <button class="btn-primary" @click="save">Save</button>
        <router-link
          :to="`/${store.current.name}/export`"
          class="btn-export"
          :class="{ disabled: !store.isExportReady }"
          @click.prevent="goExport"
        >
          Continue to Export
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDeploymentStore } from '../stores/deployment.js'
import ComponentCard from '../components/ComponentCard.vue'

const store = useDeploymentStore()
const route = useRoute()
const router = useRouter()

onMounted(async () => {
  if (!store.current || store.current.name !== route.params.name) {
    await store.fetchDeployment(route.params.name)
  }
})

const sortedComponents = computed(() =>
  [...(store.current?.components ?? [])].sort((a, b) => a.position - b.position)
)

function updateComponent(idx, updated) {
  const pos = sortedComponents.value[idx].position
  const i = store.current.components.findIndex(c => c.position === pos)
  if (i !== -1) store.current.components[i] = updated
}

function moveUp(idx) {
  if (idx === 0) return
  const arr = sortedComponents.value
  const a = arr[idx - 1]
  const b = arr[idx]
  const ia = store.current.components.findIndex(c => c.position === a.position)
  const ib = store.current.components.findIndex(c => c.position === b.position)
  const tmp = store.current.components[ia].position
  store.current.components[ia].position = store.current.components[ib].position
  store.current.components[ib].position = tmp
}

function moveDown(idx) {
  if (idx === sortedComponents.value.length - 1) return
  moveUp(idx + 1)
}

async function removeComp(position) {
  await store.removeComponent(position)
}

async function save() {
  await store.saveDeployment()
}

function goExport() {
  if (store.isExportReady) {
    router.push(`/${store.current.name}/export`)
  }
}
</script>

<style scoped>
/* ── Gate indicator (view-level, overrides global to add margin) */
.gate-indicator { margin-bottom: 20px; }

/* ── Prefix / suffix text areas ──────────────────────────── */
.deployment-prefix,
.deployment-suffix {
  margin-bottom: 16px;
}
.deployment-prefix label,
.deployment-suffix label {
  display: block; font-size: 12px; font-weight: 500; color: #374151; margin-bottom: 4px;
}

/* ── Component list ───────────────────────────────────────── */
.components { display: flex; flex-direction: column; gap: 12px; margin-bottom: 20px; }

.component-row {
  display: flex; align-items: flex-start; gap: 10px;
}

/* ── Reorder buttons ─────────────────────────────────────── */
.reorder-buttons {
  display: flex; flex-direction: column; gap: 4px; flex-shrink: 0; padding-top: 10px;
}
.reorder-buttons button {
  width: 28px; height: 28px; border-radius: 5px; border: 1px solid #e2e8f0;
  background: #fff; cursor: pointer; font-size: 11px; color: #64748b;
  display: flex; align-items: center; justify-content: center;
  transition: background 0.15s;
}
.reorder-buttons button:hover:not(:disabled) { background: #f1f5f9; color: #1e293b; }
.reorder-buttons button:disabled { opacity: 0.35; cursor: not-allowed; }
</style>
