import { createRouter, createWebHistory } from 'vue-router'
import DeploymentListView from '../views/DeploymentListView.vue'
import SelectionView from '../views/SelectionView.vue'
import FinetuneView from '../views/FinetuneView.vue'
import ExportView from '../views/ExportView.vue'

const router = createRouter({
  history: createWebHistory('/composer'),
  routes: [
    { path: '/', component: DeploymentListView },
    { path: '/new', component: SelectionView },
    { path: '/:name/add', component: SelectionView },
    { path: '/:name/finetune', component: FinetuneView },
    { path: '/:name/export', component: ExportView },
  ],
})

export default router
