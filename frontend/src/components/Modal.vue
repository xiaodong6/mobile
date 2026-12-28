<script setup>
import { onMounted, ref } from 'vue'
import { X } from 'lucide-vue-next'

defineProps({ title: String, wide: Boolean })
const emit = defineEmits(['close'])
const dialog = ref(null)
onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" :class="['dialog', { wide }]" :aria-label="title" @cancel.prevent="emit('close')">
    <header class="dialog-head"><h2>{{ title }}</h2><button class="icon-button" aria-label="关闭" type="button" @click="emit('close')"><X :size="20" /></button></header>
    <div class="dialog-body"><slot /></div>
    <footer v-if="$slots.footer" class="dialog-foot"><slot name="footer" /></footer>
  </dialog>
</template>
