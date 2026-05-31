<template>
  <div class="component-card">
    <div class="card-header">
      <input class="label-input" v-model="local.label" @change="emit" />
      <span class="system-tag">{{ local.system }}</span>
    </div>

    <div class="field-row">
      <label>Count</label>
      <input type="number" v-model.number="local.count" min="1" @change="emit" />
    </div>

    <div class="field-row">
      <label>CPU</label>
      <FormulaField
        v-model="local.cpu"
        v-model:formulaVariables="local.formula_variables"
        @update:modelValue="emit"
        @update:formulaVariables="emit"
      />
    </div>

    <div class="field-row">
      <label>CPU Clocking</label>
      <input type="text" v-model="local.cpu_clocking" @change="emit" />
    </div>

    <div class="field-row">
      <label>Memory</label>
      <FormulaField
        v-model="local.memory"
        v-model:formulaVariables="local.formula_variables"
        @update:modelValue="emit"
        @update:formulaVariables="emit"
      />
    </div>

    <div class="field-row">
      <label>Comment</label>
      <input type="text" v-model="local.comment" @change="emit" />
    </div>

    <div class="field-row">
      <label>Prefix Text</label>
      <textarea v-model="local.prefix_text" @change="emit" rows="2" />
    </div>

    <div class="field-row">
      <label>Suffix Text</label>
      <textarea v-model="local.suffix_text" @change="emit" rows="2" />
    </div>
  </div>
</template>

<script setup>
import { reactive, watch } from 'vue'
import FormulaField from './FormulaField.vue'

const props = defineProps({ component: { type: Object, required: true } })
const emits = defineEmits(['update:component'])

const local = reactive({ ...props.component, formula_variables: { ...props.component.formula_variables } })

watch(() => props.component, c => Object.assign(local, { ...c, formula_variables: { ...c.formula_variables } }), { deep: true })

function emit() {
  emits('update:component', { ...local })
}
</script>
