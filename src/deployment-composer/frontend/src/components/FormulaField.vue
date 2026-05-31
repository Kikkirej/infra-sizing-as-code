<template>
  <div class="formula-field">
    <template v-if="modelValue.type === 'static'">
      <input
        type="number"
        :value="modelValue.value"
        @input="emitStatic($event.target.value)"
        step="any"
      />
      <span class="unit">{{ modelValue.unit }}</span>
    </template>

    <template v-else>
      <div class="formula-expr">{{ modelValue.formula }} {{ modelValue.unit }}</div>
      <div v-for="variable in extractedVars" :key="variable" class="var-input">
        <label>{{ variable }}:</label>
        <input
          type="number"
          :value="localVars[variable]"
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
})

const emit = defineEmits(['update:modelValue', 'update:formulaVariables'])

const localVars = ref({ ...props.formulaVariables })

watch(() => props.formulaVariables, v => { localVars.value = { ...v } }, { deep: true })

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

function updateVar(variable, raw) {
  const val = parseFloat(raw)
  localVars.value = { ...localVars.value, [variable]: isNaN(val) ? '' : val }
  emit('update:formulaVariables', { ...localVars.value })
}
</script>
