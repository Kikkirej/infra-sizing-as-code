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
