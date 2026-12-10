<template>
  <div class="page-heading"><div><div class="eyebrow">COMING IN NEXT MILESTONES</div><h1>{{ title }}</h1><p>{{ description }}</p></div></div>
  <div class="empty-state content-card"><div class="empty-icon">⌁</div><h2>功能正在规划中</h2><p>当前阶段先完成基础工程。该模块将在后续开发阶段逐步开放。</p><el-button @click="$router.push('/')">返回工作台</el-button></div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
const route = useRoute()
const title = computed(() => String(route.meta.title || '功能模块'))
const description = computed(() => String(route.meta.description || ''))
</script>
