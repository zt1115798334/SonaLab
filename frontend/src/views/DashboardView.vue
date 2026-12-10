<template>
  <div class="page-heading">
    <div><div class="eyebrow">OVERVIEW</div><h1>工作台</h1><p>管理音频项目，构建高质量声音数据集。</p></div>
    <el-button type="primary" @click="$router.push('/projects')">进入项目管理 <el-icon class="el-icon--right"><ArrowRight /></el-icon></el-button>
  </div>
  <div class="welcome-panel">
    <div class="welcome-copy"><div class="welcome-kicker">WELCOME TO SONALAB</div><h2>让每一段声音，都成为可用的数据。</h2><p>从音频采集、事件标注到数据集管理，建立完整的声音数据工作流。</p></div>
    <div class="sound-visual" aria-hidden="true"><span v-for="(height, index) in bars" :key="index" :style="{ height: height + 'px' }"></span></div>
  </div>
  <div class="section-heading"><h2>工作空间概览</h2><span>第一阶段基础版本</span></div>
  <div class="stats-grid">
    <div class="stat-card"><div class="stat-label">项目数量</div><div class="stat-value">{{ projectCount }}</div><div class="stat-foot">已创建的标注项目</div></div>
    <div class="stat-card"><div class="stat-label">音频文件</div><div class="stat-value">—</div><div class="stat-foot">将在阶段 02 开放</div></div>
    <div class="stat-card"><div class="stat-label">标注事件</div><div class="stat-value">—</div><div class="stat-foot">支持事件时间重叠</div></div>
    <div class="stat-card"><div class="stat-label">数据集</div><div class="stat-value">—</div><div class="stat-foot">将在后续阶段开放</div></div>
  </div>
  <div class="bottom-grid">
    <div class="content-card"><div class="card-title">开发进度</div><div class="progress-row"><span>阶段 01 · 项目基础设施</span><el-tag type="success">当前阶段</el-tag></div><el-progress :percentage="100" :show-text="false" status="success" /><div class="muted-note">前后端工程、数据库和双部署模式正在建立。</div></div>
    <div class="content-card"><div class="card-title">核心设计原则</div><div class="principle"><span class="principle-icon">◫</span><div><b>多事件重叠</b><p>不同声音事件可在同一时间段并行存在。</p></div></div><div class="principle"><span class="principle-icon">⌂</span><div><b>本地优先</b><p>数据保存在自己的设备，无需云端账号。</p></div></div></div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ArrowRight } from '@element-plus/icons-vue'
import { getProjects } from '../api/client'

const projectCount = ref('—')
const bars = [18, 32, 24, 48, 62, 38, 22, 44, 70, 52, 30, 46, 60, 34, 20, 42, 56, 28, 16, 38, 50, 26, 44, 64, 36, 22, 48, 30, 18, 40]
onMounted(async () => {
  try { projectCount.value = String((await getProjects()).length) } catch { projectCount.value = '0' }
})
</script>
