<template>
  <div class="view">
    <div class="view-header">
      <h2>{{ deploymentName ? `Add Flavours — ${deploymentName}` : 'Select Flavours' }}</h2>
      <span v-if="store.current" class="component-count">
        {{ store.current.components.length }} component(s) selected
      </span>
    </div>

    <div v-if="loading" class="loading">Loading catalogue…</div>

    <div v-else>
      <div v-for="product in store.catalogue" :key="product.shortname" class="product-section">
        <h3>{{ product.display_name }}</h3>
        <div v-for="size in product.sizes" :key="size.shortname" class="size-section">
          <h4>{{ size.display_name }}</h4>
          <div class="flavour-list">
            <div v-for="flavour in size.flavours" :key="flavour.shortname" class="flavour-row">
              <span class="flavour-name">{{ flavour.display_name }}</span>
              <button class="btn-sm" @click="addFlavour(product.shortname, size.shortname, flavour.shortname)">
                Add
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="store.current && store.current.components.length > 0" class="action-bar">
      <button class="btn-primary" @click="continueToFinetune">Continue to Fine-tuning</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDeploymentStore } from '../stores/deployment.js'

const store = useDeploymentStore()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const deploymentName = ref(route.params.name ?? null)

onMounted(async () => {
  if (deploymentName.value) {
    await store.fetchDeployment(deploymentName.value)
  }
  await store.fetchCatalogue()
  loading.value = false
})

async function addFlavour(product, size, flavour) {
  await store.importFlavour(product, size, flavour)
  if (store.current) {
    await store.saveDeployment()
  }
}

function continueToFinetune() {
  if (store.current) {
    router.push(`/${store.current.name}/finetune`)
  }
}
</script>

<style scoped>
/* ── Component count chip ─────────────────────────────────── */
.component-count {
  font-size: 12px; color: #64748b; background: #f1f5f9;
  padding: 3px 10px; border-radius: 9999px; border: 1px solid #e2e8f0;
}

/* ── Catalogue ────────────────────────────────────────────── */
.product-section {
  margin-bottom: 24px; padding: 16px 20px;
  background: #fff; border: 1px solid #e2e8f0; border-radius: 8px;
}
.product-section > h3 {
  font-size: 15px; font-weight: 600; color: #1e293b; margin-bottom: 12px;
}

.size-section { margin-bottom: 12px; }
.size-section:last-child { margin-bottom: 0; }
.size-section > h4 {
  font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase;
  letter-spacing: 0.05em; margin-bottom: 8px; padding-bottom: 4px;
  border-bottom: 1px solid #f1f5f9;
}

.flavour-list { display: flex; flex-direction: column; gap: 4px; }
.flavour-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 6px 10px; border-radius: 6px; background: #f8fafc;
  border: 1px solid #f1f5f9; transition: border-color 0.15s;
}
.flavour-row:hover { border-color: #e2e8f0; background: #f1f5f9; }
.flavour-name { font-size: 13px; color: #374151; font-weight: 500; }
</style>
