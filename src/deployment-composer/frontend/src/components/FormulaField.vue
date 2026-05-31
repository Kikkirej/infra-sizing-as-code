<template>
  <div class="formula-field">
    <div v-if="modelValue.type === 'static'" class="static-field">
      <input
        type="number"
        :value="modelValue.value"
        :disabled="readonly"
        @input="emitStatic($event.target.value)"
        step="any"
      />
      <select v-if="availableUnits.length" class="unit-select" :value="modelValue.unit" :disabled="readonly" @change="emitUnit($event.target.value)">
        <option v-for="u in unitOptions" :key="u" :value="u">{{ u }}</option>
      </select>
      <span v-else class="unit">{{ modelValue.unit }}</span>
    </div>

    <template v-else>
      <div class="formula-header">
        <div class="formula-expr">{{ modelValue.formula }}</div>
        <select v-if="availableUnits.length" class="unit-select" :value="modelValue.unit" :disabled="readonly" @change="emitUnit($event.target.value)">
          <option v-for="u in unitOptions" :key="u" :value="u">{{ u }}</option>
        </select>
        <span v-else class="unit">{{ modelValue.unit }}</span>
      </div>
      <div v-for="variable in extractedVars" :key="variable" class="var-input">
        <label>{{ variable }}:</label>
        <input
          type="number"
          :value="localVars[variable]"
          :disabled="readonly"
          @input="updateVar(variable, $event.target.value)"
          step="any"
        />
      </div>
      <div class="resolved" :class="{ error: resolvedError }">
        <template v-if="resolvedError">
          <span class="err-msg">{{ resolvedError }}</span>
        </template>
        <template v-else>
          = {{ resolvedValue }} {{ modelValue.unit }}
        </template>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { evaluate } from 'mathjs'

const props = defineProps({
  modelValue: { type: Object, required: true },
  formulaVariables: { type: Object, default: () => ({}) },
  availableUnits: { type: Array, default: () => [] },
  readonly: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'update:formulaVariables'])

const localVars = ref({ ...props.formulaVariables })

watch(() => props.formulaVariables, v => { localVars.value = { ...v } }, { deep: true })

const unitOptions = computed(() => {
  const current = props.modelValue.unit
  return props.availableUnits.includes(current)
    ? props.availableUnits
    : [current, ...props.availableUnits]
})

const extractedVars = computed(() => {
  if (props.modelValue.type !== 'dynamic') return []
  const matches = [...props.modelValue.formula.matchAll(/\{(\w+)\}/g)]
  return [...new Set(matches.map(m => m[1]))]
})

const resolvedValue = computed(() => {
  if (props.modelValue.type !== 'dynamic') return null
  try {
    const expr = props.modelValue.formula.replace(/\{(\w+)\}/g, (_, name) => {
      const val = localVars.value[name]
      if (val === undefined || val === '') throw new Error(`Missing: ${name}`)
      return String(val)
    })
    const result = evaluate(expr)
    return typeof result === 'number' ? result : null
  } catch {
    return null
  }
})

const resolvedError = computed(() => {
  if (props.modelValue.type !== 'dynamic') return null
  for (const v of extractedVars.value) {
    if (localVars.value[v] === undefined || localVars.value[v] === '') {
      return `Missing value for '${v}'`
    }
  }
  const r = resolvedValue.value
  if (r === null || !isFinite(r)) return 'Formula did not produce a valid number'
  if (r <= 0) return 'Result must be positive'
  return null
})

function emitStatic(raw) {
  const val = parseFloat(raw)
  emit('update:modelValue', { ...props.modelValue, value: isNaN(val) ? 0 : val })
}

function emitUnit(unit) {
  emit('update:modelValue', { ...props.modelValue, unit })
}

function updateVar(variable, raw) {
  const val = parseFloat(raw)
  localVars.value = { ...localVars.value, [variable]: isNaN(val) ? '' : val }
  emit('update:formulaVariables', { ...localVars.value })
}
</script>

<style scoped>
.formula-field { display: flex; flex-direction: column; gap: 6px; }

/* ── Static (number + unit inline) ─────────────────────── */
.static-field { display: flex; align-items: center; gap: 8px; }
.static-field input { max-width: 120px; }

/* ── Dynamic header (formula + unit) ───────────────────── */
.formula-header { display: flex; align-items: center; gap: 8px; }

/* ── Unit select ────────────────────────────────────────── */
.unit-select {
  width: auto; padding: 4px 6px; font-size: 12px; font-weight: 500;
  border: 1px solid #d1d5db; border-radius: 5px; background: #fff;
  color: #374151; cursor: pointer;
}
.unit { font-size: 12px; color: #64748b; font-weight: 500; white-space: nowrap; }

/* ── Formula expression ─────────────────────────────────── */
.formula-expr {
  flex: 1; font-family: 'Courier New', monospace; font-size: 12px;
  color: #4338ca; background: #eef2ff;
  padding: 4px 8px; border-radius: 4px; border: 1px solid #c7d2fe;
}

.var-input { display: flex; align-items: center; gap: 8px; }
.var-input label { font-size: 12px; color: #64748b; white-space: nowrap; min-width: 80px; }
.var-input input { max-width: 120px; }

.resolved {
  font-size: 12px; color: #059669; font-weight: 500;
  background: #f0fdf4; padding: 4px 8px; border-radius: 4px; border: 1px solid #bbf7d0;
}
.resolved.error { color: #dc2626; background: #fef2f2; border-color: #fca5a5; }
.err-msg { font-size: 12px; }
</style>
