<template>
  <div id="app-shell">
    <header class="app-header">
      <div class="breadcrumb">
        <router-link to="/">Deployments</router-link>
        <template v-if="store.current">
          <span class="sep">/</span>
          <span class="current-name">{{ store.current.name }}</span>
        </template>
      </div>
      <nav class="step-nav" v-if="store.current">
        <router-link :to="`/${store.current.name}/add`" class="step">1. Select</router-link>
        <router-link :to="`/${store.current.name}/finetune`" class="step">2. Fine-tune</router-link>
        <router-link :to="`/${store.current.name}/export`" class="step">3. Export</router-link>
      </nav>
    </header>
    <main>
      <RouterView />
    </main>
  </div>
</template>

<script setup>
import { useDeploymentStore } from './stores/deployment.js'
const store = useDeploymentStore()
</script>
