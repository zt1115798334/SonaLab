<template>
  <el-container class="app-shell">
    <el-aside class="sidebar" width="232px">
      <div class="brand">
        <div class="brand-mark">S</div>
        <div>
          <div class="brand-name">SonaLab</div>
          <div class="brand-subtitle">声音实验室</div>
        </div>
      </div>
      <div class="nav-caption">工作空间</div>
      <el-menu :default-active="$route.path" router class="side-menu">
        <el-menu-item index="/">
          <el-icon><DataBoard /></el-icon><span>工作台</span>
        </el-menu-item>
        <el-menu-item index="/projects">
          <el-icon><Folder /></el-icon><span>项目管理</span>
        </el-menu-item>
        <el-menu-item index="/audio">
          <el-icon><Headset /></el-icon><span>音频文件</span>
        </el-menu-item>
        <el-menu-item index="/annotation">
          <el-icon><EditPen /></el-icon><span>标注工作台</span>
        </el-menu-item>
        <el-menu-item index="/labels">
          <el-icon><PriceTag /></el-icon><span>标签体系</span>
        </el-menu-item>
        <el-menu-item index="/datasets">
          <el-icon><Files /></el-icon><span>数据集</span>
        </el-menu-item>
      </el-menu>
      <div class="sidebar-bottom">
        <div class="local-status"><span class="status-dot"></span>本地工作空间</div>
        <div class="version">SonaLab · v0.1.0</div>
      </div>
    </el-aside>
    <el-container class="main-container">
      <el-header class="topbar">
        <div class="breadcrumb">{{ pageTitle }}</div>
        <div class="topbar-right"><span class="environment-pill">LOCAL</span><el-avatar :size="30">S</el-avatar></div>
      </el-header>
      <el-main class="page-content"><router-view /></el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { DataBoard, Folder, Headset, EditPen, PriceTag, Files } from '@element-plus/icons-vue'

const route = useRoute()
const pageTitle = computed(() => String(route.meta.title || '工作台'))
</script>
