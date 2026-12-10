import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'
import ProjectsView from '../views/ProjectsView.vue'
import AudioFilesView from '../views/AudioFilesView.vue'
import PlaceholderView from '../views/PlaceholderView.vue'
import AnnotationWorkspaceView from '../views/AnnotationWorkspaceView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: DashboardView, meta: { title: '工作台' } },
    { path: '/projects', component: ProjectsView, meta: { title: '项目管理' } },
    { path: '/audio', component: AudioFilesView, meta: { title: '音频文件' } },
    { path: '/annotation', component: AnnotationWorkspaceView, meta: { title: '标注工作台' } },
    { path: '/labels', component: PlaceholderView, meta: { title: '标签体系', description: '自定义标签、颜色和层级管理将在后续阶段实现。' } },
    { path: '/datasets', component: PlaceholderView, meta: { title: '数据集', description: '数据集构建、划分和版本管理将在后续阶段实现。' } },
  ],
})

export default router
