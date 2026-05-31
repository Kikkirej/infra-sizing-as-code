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
      <div class="header-meta" v-if="store.units.length">
        <span class="units-chip" :title="store.units.join(', ')">
          {{ store.units.length }} units
        </span>
      </div>
    </header>
    <main>
      <RouterView />
    </main>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useDeploymentStore } from './stores/deployment.js'
const store = useDeploymentStore()
onMounted(() => store.fetchUnits())
</script>

<style>
/* ── Reset & base ─────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: system-ui, sans-serif; font-size: 14px; color: #1a1a1a; background: #f8fafc; }
a { color: inherit; text-decoration: none; }

/* ── Shell ────────────────────────────────────────────────── */
#app-shell { display: flex; flex-direction: column; min-height: 100vh; }

/* ── Header ───────────────────────────────────────────────── */
.app-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 20px; height: 48px; flex-shrink: 0;
  background: #1e293b; color: #f1f5f9;
  border-bottom: 1px solid #0f172a;
}

.breadcrumb { display: flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 500; }
.breadcrumb a { color: #94a3b8; }
.breadcrumb a:hover { color: #f1f5f9; }
.sep { color: #475569; }
.current-name { color: #f1f5f9; }

.header-meta { margin-left: auto; display: flex; align-items: center; gap: 8px; }
.units-chip {
  font-size: 11px; font-weight: 500; color: #94a3b8;
  border: 1px solid #334155; border-radius: 9999px; padding: 2px 9px;
  cursor: default;
}

/* ── Step nav ─────────────────────────────────────────────── */
.step-nav { display: flex; align-items: center; gap: 4px; }
.step {
  padding: 6px 14px; border-radius: 6px; font-size: 13px; font-weight: 500;
  color: #94a3b8; transition: background 0.15s, color 0.15s;
}
.step:hover { color: #f1f5f9; background: #334155; }
.step.router-link-active { color: #f1f5f9; background: #3b82f6; }

/* ── Main content ─────────────────────────────────────────── */
main { flex: 1; padding: 28px 32px; max-width: 1100px; width: 100%; margin: 0 auto; }

/* ── View layout ──────────────────────────────────────────── */
.view-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 20px; padding-bottom: 16px;
  border-bottom: 1px solid #e2e8f0;
}
.view-header h2 { font-size: 18px; font-weight: 600; color: #1e293b; }

.loading { padding: 32px; text-align: center; color: #64748b; font-size: 14px; }
.empty-state {
  padding: 48px 24px; text-align: center; color: #94a3b8;
  border: 2px dashed #e2e8f0; border-radius: 10px; font-size: 14px;
}

/* ── Action bar ───────────────────────────────────────────── */
.action-bar {
  display: flex; align-items: center; gap: 10px;
  padding: 16px 0; margin-top: 20px;
  border-top: 1px solid #e2e8f0;
}

/* ── Buttons ──────────────────────────────────────────────── */
.btn-primary {
  padding: 8px 20px; border-radius: 6px; border: none; cursor: pointer;
  background: #3b82f6; color: #fff; font-weight: 500; font-size: 13px;
  transition: background 0.15s;
}
.btn-primary:hover:not(:disabled) { background: #2563eb; }
.btn-primary:disabled { background: #93c5fd; cursor: not-allowed; }

.btn-secondary {
  padding: 8px 16px; border-radius: 6px; border: 1px solid #d1d5db; cursor: pointer;
  background: #fff; color: #374151; font-weight: 500; font-size: 13px;
  transition: background 0.15s, border-color 0.15s;
}
.btn-secondary:hover:not(:disabled) { background: #f1f5f9; border-color: #94a3b8; }
.btn-secondary:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-sm {
  padding: 4px 12px; border-radius: 5px; border: 1px solid #d1d5db; cursor: pointer;
  background: #fff; color: #374151; font-weight: 500; font-size: 12px;
  transition: background 0.15s;
}
.btn-sm:hover { background: #f1f5f9; }

.btn-export {
  padding: 8px 20px; border-radius: 6px; border: none; cursor: pointer;
  background: #059669; color: #fff; font-weight: 500; font-size: 13px;
  transition: background 0.15s;
}
.btn-export:hover { background: #047857; }
.btn-export.disabled { background: #6ee7b7; cursor: not-allowed; pointer-events: none; }

.btn-remove {
  padding: 5px 12px; border-radius: 5px; border: 1px solid #fca5a5; cursor: pointer;
  background: #fff; color: #dc2626; font-weight: 500; font-size: 12px;
  transition: background 0.15s;
  flex-shrink: 0;
}
.btn-remove:hover:not(:disabled) { background: #fef2f2; }
.btn-remove:disabled { opacity: 0.4; cursor: not-allowed; }

/* ── Form elements ────────────────────────────────────────── */
input[type="text"],
input[type="number"],
input:not([type]),
textarea,
select {
  width: 100%; padding: 7px 10px; font-size: 13px; font-family: inherit;
  border: 1px solid #d1d5db; border-radius: 6px; background: #fff; color: #1a1a1a;
  outline: none; transition: border-color 0.15s, box-shadow 0.15s;
}
input:focus, textarea:focus, select:focus {
  border-color: #3b82f6; box-shadow: 0 0 0 3px rgba(59,130,246,0.12);
}
input:disabled, textarea:disabled, select:disabled {
  background: #f1f5f9; color: #94a3b8; cursor: not-allowed; border-color: #e2e8f0;
}
textarea { resize: vertical; }

.field-row { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; }
.field-row label { font-size: 12px; font-weight: 500; color: #374151; }
.field-row .hint { font-size: 11px; color: #94a3b8; font-weight: 400; }

/* ── Error / success banners ──────────────────────────────── */
.error { color: #dc2626; font-size: 12px; margin-top: 4px; }
.error-banner {
  padding: 10px 14px; border-radius: 6px; background: #fef2f2;
  border: 1px solid #fca5a5; color: #dc2626; font-size: 13px; margin-bottom: 16px;
}
.success-banner {
  padding: 10px 14px; border-radius: 6px; background: #f0fdf4;
  border: 1px solid #86efac; color: #16a34a; font-size: 13px; margin-bottom: 16px;
}

/* ── Badges ───────────────────────────────────────────────── */
.badge {
  display: inline-block; padding: 2px 8px; border-radius: 9999px;
  font-size: 11px; font-weight: 500;
}
.badge.draft   { background: #dbeafe; color: #1d4ed8; }
.badge.export  { background: #dcfce7; color: #15803d; }

/* ── Gate indicator ───────────────────────────────────────── */
.gate-ok {
  padding: 10px 14px; border-radius: 6px;
  background: #f0fdf4; border: 1px solid #86efac; color: #15803d; font-size: 13px;
}
.gate-blocked {
  padding: 10px 14px; border-radius: 6px;
  background: #fef2f2; border: 1px solid #fca5a5; color: #dc2626; font-size: 13px;
}
.gate-blocked ul { margin: 6px 0 0 18px; font-size: 12px; }
.gate-blocked code { font-family: monospace; background: #fee2e2; padding: 1px 4px; border-radius: 3px; }
</style>
