<template>
  <div class="component-card">
    <div class="card-header">
      <input
        class="label-input"
        v-model="local.label"
        placeholder="Server label"
        :disabled="readonly"
        @input="emit"
        @blur="emitSave"
      />
      <input
        class="system-input"
        v-model="local.system"
        placeholder="System"
        :disabled="readonly"
        @change="emit"
      />
    </div>

    <div class="field-row">
      <label>Count</label>
      <input type="number" v-model.number="local.count" min="1" :disabled="readonly" @change="emit" />
    </div>

    <div class="field-row">
      <label>CPU</label>
      <FormulaField
        v-model="local.cpu"
        v-model:formulaVariables="local.formula_variables"
        :availableUnits="availableUnits"
        :readonly="readonly"
        @update:modelValue="emit"
        @update:formulaVariables="emit"
      />
    </div>

    <div class="field-row">
      <label>CPU Clocking</label>
      <input type="text" v-model="local.cpu_clocking" :disabled="readonly" @change="emit" />
    </div>

    <div class="field-row">
      <label>Memory</label>
      <FormulaField
        v-model="local.memory"
        v-model:formulaVariables="local.formula_variables"
        :availableUnits="availableUnits"
        :readonly="readonly"
        @update:modelValue="emit"
        @update:formulaVariables="emit"
      />
    </div>

    <div class="field-row">
      <label>Comment</label>
      <input type="text" v-model="local.comment" :disabled="readonly" @change="emit" />
    </div>

    <div class="field-row">
      <label>Prefix Text</label>
      <textarea v-model="local.prefix_text" :disabled="readonly" @change="emit" rows="2" />
    </div>

    <div class="field-row">
      <label>Suffix Text</label>
      <textarea v-model="local.suffix_text" :disabled="readonly" @change="emit" rows="2" />
    </div>
  </div>
</template>

<script setup>
import { reactive, watch } from 'vue'
import FormulaField from './FormulaField.vue'

const props = defineProps({
  component: { type: Object, required: true },
  availableUnits: { type: Array, default: () => [] },
  readonly: { type: Boolean, default: false },
})
const emits = defineEmits(['update:component', 'save'])

const local = reactive({ ...props.component, formula_variables: { ...props.component.formula_variables } })

watch(() => props.component, c => Object.assign(local, { ...c, formula_variables: { ...c.formula_variables } }), { deep: true })

function emit() {
  emits('update:component', { ...local })
}

function emitSave() {
  emit()
  emits('save')
}
</script>

<style scoped>
.component-card {
  flex: 1; min-width: 0;
  background: #fff; border: 1px solid #e2e8f0; border-radius: 8px;
  padding: 14px 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}

/* ── Card header ────────────────────────────────────────── */
.card-header {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px solid #f1f5f9;
}
.label-input {
  flex: 1; font-size: 14px; font-weight: 600; color: #1e293b;
  border: 1px solid transparent; border-radius: 4px; padding: 3px 6px;
  background: transparent;
}
.label-input:hover { border-color: #e2e8f0; background: #f8fafc; }
.label-input:focus { border-color: #3b82f6; box-shadow: 0 0 0 2px rgba(59,130,246,0.12); background: #fff; }

.system-input {
  flex-shrink: 0; width: 140px; font-size: 11px; font-weight: 500;
  color: #6366f1; background: #eef2ff; border: 1px solid #c7d2fe;
  border-radius: 9999px; padding: 2px 10px; text-align: center;
}
.system-input:focus { outline: none; border-color: #6366f1; box-shadow: 0 0 0 2px rgba(99,102,241,0.15); }

/* ── Field rows ─────────────────────────────────────────── */
.field-row input[type="number"] { max-width: 120px; }
</style>
