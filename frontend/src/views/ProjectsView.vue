<template>
  <div class="page-heading">
    <div><div class="eyebrow">WORKSPACE</div><h1>项目管理</h1><p>按项目组织音频、标注任务和数据集。</p></div>
    <el-button type="primary" @click="dialogVisible = true">新建项目</el-button>
  </div>
  <div class="content-card">
    <div class="table-toolbar"><div class="card-title">所有项目 <el-tag>{{ projects.length }}</el-tag></div><el-button text @click="loadProjects">刷新</el-button></div>
    <el-table v-loading="loading" :data="projects" empty-text="还没有项目，创建第一个音频标注项目吧。">
      <el-table-column prop="name" label="项目名称" min-width="180" />
      <el-table-column prop="description" label="项目描述" min-width="260">
        <template #default="{ row }">{{ row.description || '—' }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="190">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110"><el-tag type="info">准备中</el-tag></el-table-column>
    </el-table>
  </div>
  <el-dialog v-model="dialogVisible" title="创建项目" width="480px">
    <el-form label-position="top">
      <el-form-item label="项目名称" required><el-input v-model="form.name" maxlength="160" placeholder="例如：家庭环境声音采集" /></el-form-item>
      <el-form-item label="项目描述"><el-input v-model="form.description" type="textarea" :rows="3" placeholder="简单描述项目目标（可选）" /></el-form-item>
    </el-form>
    <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" :loading="saving" @click="submit">创建项目</el-button></template>
  </el-dialog>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { createProject, getProjects, type Project } from '../api/client'

const projects = ref<Project[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const form = reactive({ name: '', description: '' })

async function loadProjects() {
  loading.value = true
  try { projects.value = await getProjects() }
  catch (error) { ElMessage.error(error instanceof Error ? error.message : '加载项目失败') }
  finally { loading.value = false }
}

async function submit() {
  if (!form.name.trim()) { ElMessage.warning('请填写项目名称'); return }
  saving.value = true
  try {
    await createProject({ name: form.name.trim(), description: form.description.trim() || undefined })
    ElMessage.success('项目创建成功')
    dialogVisible.value = false
    form.name = ''
    form.description = ''
    await loadProjects()
  } catch (error) { ElMessage.error(error instanceof Error ? error.message : '创建项目失败') }
  finally { saving.value = false }
}

onMounted(loadProjects)
</script>
