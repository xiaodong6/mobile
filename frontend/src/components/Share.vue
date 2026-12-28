<script setup>
import { onMounted, ref } from 'vue'
import { Copy, ExternalLink } from 'lucide-vue-next'
import { api } from '../api'
import Modal from './Modal.vue'

const props = defineProps({ kind: String, code: String })
defineEmits(['close'])
const share = ref(null)
const error = ref('')
const feedback = ref('')
const field = ref(null)

onMounted(async () => {
  try {
    share.value = await api.get(`/admin/share/${props.kind}/${props.code}`)
  } catch (failure) {
    error.value = failure.message
  }
})

async function copy() {
  try {
    if (navigator.clipboard) await navigator.clipboard.writeText(share.value.url)
    else {
      field.value.select()
      if (!document.execCommand('copy')) throw new Error()
    }
    feedback.value = '链接已复制'
  } catch {
    field.value.select()
    feedback.value = '已选中链接，可手动复制'
  }
}
</script>

<template>
  <Modal :title="kind === 'poll' ? '分享投票活动' : '分享问卷'" @close="$emit('close')">
    <div v-if="error" class="alert error" role="alert">{{ error }}</div>
    <div v-else-if="share" class="share-body">
      <img :src="share.qr" width="208" height="208" alt="手机扫描进入">
      <p class="muted">手机和电脑连接同一局域网后扫码进入。</p>
      <div class="row"><input ref="field" :value="share.url" readonly aria-label="分享链接"><button class="button secondary" type="button" @click="copy"><Copy :size="16" /> 复制</button></div>
      <p v-if="feedback" class="feedback" role="status">{{ feedback }}</p>
      <a class="text-link" :href="share.url" target="_blank" rel="noopener">打开参与页面 <ExternalLink :size="14" /></a>
    </div>
    <p v-else class="muted">正在生成链接…</p>
  </Modal>
</template>
