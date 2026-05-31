<template>
  <div class="view">
    <div class="view-header">
      <h2>Deployments</h2>
      <button class="btn-primary" @click="showModal = true">New Deployment</button>
    </div>

    <div v-if="store.deployments.length === 0" class="empty-state">
      No deployments yet. Create one to get started.
    </div>

    <table v-else class="deployment-table">
      <thead>
        <tr>
          <th>Name</th>
          <th>Status</th>
          <th>Version</th>
          <th>Last Modified</th>
          <th>Components</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="d in store.deployments" :key="d.name">
          <td>{{ d.name }}</td>
          <td><span :class="['badge', d.status]">{{ d.status }}</span></td>
          <td>{{ d.export_version > 0 ? `v${d.export_version}` : '—' }}</td>
          <td>{{ d.last_modified }}</td>
          <td>{{ d.component_count }}</td>
          <td>
            <button class="btn-sm" @click="open(d.name)">Open</button>
          </td>
        </tr>
      </tbody>
    </table>

    <!-- New Deployment Modal -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <h3>New Deployment</h3>
        <label>
          Name
          <input
            v-model="newName"
            placeholder="e.g. acme-crm-prod"
            @keyup.enter="create"
          />
        </label>
        <p v-if="nameError" class="error">{{ nameError }}</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="closeModal">Cancel</button>
          <button class="btn-primary" @click="create" :disabled="creating">Create</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useDeploymentStore } from '../stores/deployment.js'

const store = useDeploymentStore()
const router = useRouter()

const showModal = ref(false)
const newName = ref('')
const nameError = ref('')
const creating = ref(false)

const NAME_RE = /^[A-Za-z0-9._-]+$/

onMounted(() => store.fetchDeployments())

function open(name) {
  router.push(`/${name}/finetune`)
}

function closeModal() {
  showModal.value = false
  newName.value = ''
  nameError.value = ''
}

async function create() {
  nameError.value = ''
  if (!NAME_RE.test(newName.value)) {
    nameError.value = 'Name must match: letters, digits, dots, hyphens, underscores only.'
    return
  }
  if (store.deployments.some(d => d.name === newName.value)) {
    nameError.value = 'A deployment with this name already exists.'
    return
  }
  creating.value = true
  try {
    await store.createDeployment(newName.value)
    closeModal()
    router.push('/new')
  } catch (e) {
    nameError.value = e.response?.data?.detail ?? 'Failed to create deployment.'
  } finally {
    creating.value = false
  }
}
</script>
