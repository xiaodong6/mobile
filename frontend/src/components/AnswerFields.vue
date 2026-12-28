<script setup>
import { kinds } from '../api'

const props = defineProps({ questions: Array, answers: Object, disabled: Boolean })
function selectMultiple(id, index, checked) {
  const values = props.answers[id] || []
  props.answers[id] = checked ? [...values, index] : values.filter(value => value !== index)
}
</script>

<template>
  <div class="stack">
    <fieldset v-for="(question, index) in questions" :key="question.id || question.key" class="answer-card" :disabled="disabled">
      <legend><span class="answer-number">{{ String(index + 1).padStart(2, '0') }}</span><span>{{ question.prompt || '未填写题干' }}</span></legend>
      <p class="answer-meta">{{ kinds[question.kind] }} <span v-if="question.required" class="required">必答</span></p>
      <textarea v-if="question.kind === 'text'" v-model="answers[question.id || question.key]" :aria-label="question.prompt" rows="4" maxlength="3000" placeholder="输入你的回答"></textarea>
      <div v-else class="answer-options">
        <label v-for="(option, optionIndex) in question.options" :key="optionIndex" class="answer-option"
          :class="{ picked: (answers[question.id || question.key] || []).includes(optionIndex) }">
          <input v-if="question.kind === 'single'" type="radio" :name="`question-${question.id || question.key}`" :checked="answers[question.id || question.key]?.[0] === optionIndex"
            @change="answers[question.id || question.key] = [optionIndex]">
          <input v-else type="checkbox" :checked="(answers[question.id || question.key] || []).includes(optionIndex)"
            @change="selectMultiple(question.id || question.key, optionIndex, $event.target.checked)">
          <span>{{ option || '未填写选项' }}</span>
        </label>
      </div>
    </fieldset>
  </div>
</template>
