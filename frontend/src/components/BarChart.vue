<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { init, use } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([BarChart, GridComponent, TooltipComponent, CanvasRenderer])
const props = defineProps({ data: { type: Array, default: () => [] }, label: String })
const container = ref(null)
let chart
let observer

function update() {
  chart?.setOption({
    animationDurationUpdate: 420,
    grid: { left: 4, right: 35, top: 7, bottom: 20, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'value', minInterval: 1, min: 0, max: value => Math.max(1, Math.ceil(value.max * 1.16)),
      axisLabel: { color: '#697570' }, splitLine: { lineStyle: { color: '#e8ede7' } },
    },
    yAxis: {
      type: 'category', inverse: true, data: props.data.map(item => item.label),
      axisTick: { show: false }, axisLine: { show: false },
      axisLabel: { color: '#283c36', width: 155, overflow: 'truncate' },
    },
    series: [{
      name: '人数', type: 'bar', data: props.data.map(item => item.count), barMaxWidth: 20,
      itemStyle: { color: '#347768', borderRadius: [0, 5, 5, 0] },
      label: { show: true, position: 'right', color: '#283c36' },
    }],
  })
}

onMounted(() => {
  chart = init(container.value)
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(container.value)
  update()
})
watch(() => props.data, update, { deep: true })
onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template><div ref="container" class="chart" :aria-label="label || '人数柱状图'" role="img" :style="{ height: Math.max(130, data.length * 38 + 38) + 'px' }"></div></template>
