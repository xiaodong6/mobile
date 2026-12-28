<script setup>
import { Plus, X } from 'lucide-vue-next'
import { kinds } from '../api'

const props = defineProps({ item: { type: Object, required: true }, survey: Boolean })
const emit = defineEmits(['change'])

function changeKind() {
  if (props.item.kind === 'text') props.item.options = []
  else if (props.item.options.length < 2) props.item.options = ['', '']
  emit('change')
}
</script>

<template>
  <div class="question-editor" @input="emit('change')">
    <div class="row wrap">
      <label class="inline-field">题型 <select v-model="item.kind" @change="changeKind"><option v-for="(label, id) in kinds" :key="id" :value="id">{{ label }}</option></select></label>
      <label v-if="survey" class="check-field"><input v-model="item.required" type="checkbox"> 必答</label>
    </div>
    <label>题干<textarea v-model="item.prompt" rows="2" maxlength="1000" required placeholder="输入问题"></textarea></label>
    <div v-if="item.kind !== 'text'" class="option-editor">
      <label v-for="(_, index) in item.options" :key="index" class="option-edit-row">
        <span class="option-letter">{{ String.fromCharCode(65 + index) }}</span>
        <input v-model="item.options[index]" :aria-label="`选项 ${String.fromCharCode(65 + index)}`" placeholder="输入选项" maxlength="300" required>
        <button v-if="item.options.length > 2" class="icon-button" type="button" :aria-label="`删除选项 ${index + 1}`" @click="item.options.splice(index, 1); emit('change')"><X :size="17" /></button>
      </label>
      <button class="button quiet compact" type="button" :disabled="item.options.length === 26" @click="item.options.push(''); emit('change')"><Plus :size="16" /> 添加选项</button>
    </div>
  </div>
</template>
