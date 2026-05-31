<template>
  <div class="view">
    <div class="view-header">
      <h2>Export — {{ store.current?.name }}</h2>
    </div>

    <div v-if="!store.current" class="loading">Loading…</div>

    <div v-else>
      <!-- Gate status -->
      <div class="gate-status" :class="store.isExportReady ? 'gate-ok' : 'gate-blocked'">
        <template v-if="store.isExportReady">
          ✓ All formula variables resolved — ready to export
        </template>
        <template v-else>
          ✗ Export blocked — {{ store.unresolvedFormulas.length }} unresolved variable(s):
          <ul>
            <li v-for="u in store.unresolvedFormulas" :key="`${u.componentLabel}-${u.field}-${u.variable}`">
              {{ u.componentLabel }} / {{ u.field }} — <code>{{ u.variable }}</code>
            </li>
          </ul>
        </template>
      </div>

      <!-- Export form (only when in draft status) -->
      <div v-if="store.current.status === 'draft'" class="export-form">
        <h3>Export Deployment</h3>
        <div class="field-row">
          <label>Author(s) <span class="hint">(Surname, Firstname; semicolon-separated)</span></label>
          <input v-model="author" placeholder="Doe, John" @input="authorError = ''" />
          <span v-if="authorError" class="error">{{ authorError }}</span>
        </div>
        <div class="field-row">
          <label>Notes (optional)</label>
          <textarea v-model="notes" rows="3" />
        </div>
        <button
          class="btn-primary"
          :disabled="!store.isExportReady || !author || !!authorError || exporting"
          @click="doExport"
        >
          Export
        </button>
        <p v-if="exportError" class="error">{{ exportError }}</p>
      </div>

      <!-- Revert button (only when exported) -->
      <div v-if="store.current.status === 'export'" class="revert-section">
        <p class="export-badge">✓ Exported (v{{ store.current.export_version }})</p>
        <button class="btn-secondary" @click="doRevert" :disabled="reverting">Revert to Draft</button>
      </div>

      <VersionHistoryTable :version-history="store.current.version_history" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDeploymentStore } from '../stores/deployment.js'
import VersionHistoryTable from '../components/VersionHistoryTable.vue'

const store = useDeploymentStore()
const route = useRoute()
const router = useRouter()

const author = ref('')
const notes = ref('')
const authorError = ref('')
const exportError = ref('')
const exporting = ref(false)
const reverting = ref(false)

// Surname, Firstname (semicolon-separated)
const AUTHOR_TOKEN = /^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]*, [A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]*$/

function validateAuthor() {
  const tokens = author.value.split(';').map(t => t.trim()).filter(Boolean)
  const invalid = tokens.filter(t => !AUTHOR_TOKEN.test(t))
  if (invalid.length > 0) {
    authorError.value = `Invalid format: "${invalid[0]}". Use "Surname, Firstname".`
    return false
  }
  return true
}

onMounted(async () => {
  if (!store.current || store.current.name !== route.params.name) {
    await store.fetchDeployment(route.params.name)
  }
})

async function doExport() {
  authorError.value = ''
  exportError.value = ''
  if (!validateAuthor()) return
  exporting.value = true
  try {
    await store.exportDeployment(author.value, notes.value)
  } catch (e) {
    const detail = e.response?.data?.detail
    if (typeof detail === 'object' && detail?.unresolved) {
      exportError.value = 'Unresolved formula variables — please fix in Fine-tune step.'
    } else {
      exportError.value = typeof detail === 'string' ? detail : 'Export failed.'
    }
  } finally {
    exporting.value = false
  }
}

async function doRevert() {
  reverting.value = true
  try {
    await store.revertDeployment()
    router.push(`/${store.current.name}/finetune`)
  } finally {
    reverting.value = false
  }
}
</script>

<style scoped>
/* ── Gate status ─────────────────────────────────────────── */
.gate-status { margin-bottom: 20px; }

/* ── Export form card ────────────────────────────────────── */
.export-form {
  padding: 20px; background: #fff; border: 1px solid #e2e8f0;
  border-radius: 8px; margin-bottom: 20px;
}
.export-form h3 { font-size: 15px; font-weight: 600; color: #1e293b; margin-bottom: 16px; }

/* ── Revert section ──────────────────────────────────────── */
.revert-section {
  display: flex; align-items: center; gap: 16px;
  padding: 16px 20px; background: #fff; border: 1px solid #e2e8f0;
  border-radius: 8px; margin-bottom: 20px;
}
.export-badge {
  font-size: 13px; font-weight: 600; color: #15803d;
  background: #dcfce7; padding: 4px 12px; border-radius: 9999px;
}
</style>
