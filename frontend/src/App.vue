<script setup>
import { provide } from 'vue'
import { Files, HelpCircle, Menu } from 'lucide-vue-next'
import HomePage from './pages/HomePage.vue'
import ApiDocsPage from './pages/ApiDocsPage.vue'
import HelpPage from './pages/HelpPage.vue'
import { batchWorkspaceKey } from './context/batchWorkspace'
import { useBatchWorkspace } from './composables/useBatchWorkspace'

const workspace = useBatchWorkspace()
provide(batchWorkspaceKey, workspace)

const {
  currentPage,
  sidebarCollapsed,
  navGroups,
  isNavItemActive,
  handleNavItem,
  showHomePage,
  showApiDocs,
  showHelpPage
} = workspace
</script>

<template>
  <div class="app-shell" :class="{ 'is-sidebar-collapsed': sidebarCollapsed }">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <Files :size="24" />
        </div>
        <div>
          <strong>批处理文件平台</strong>
          <span>Batch File Processing</span>
        </div>
      </div>

      <nav class="nav-list" aria-label="主导航">
        <div v-for="group in navGroups" :key="group.title" class="nav-group">
          <span class="nav-group-title">{{ group.title }}</span>
          <button
            v-for="item in group.items"
            :key="item.target"
            class="nav-item"
            :class="{ active: isNavItemActive(item) }"
            type="button"
            @click="handleNavItem(item)"
          >
            <component :is="item.icon" :size="18" />
            <span class="nav-item-text">
              <strong>{{ item.label }}</strong>
              <small>{{ item.desc }}</small>
            </span>
          </button>
        </div>
      </nav>

      <a
        class="author-card"
        href="https://space.bilibili.com/675307549"
        target="_blank"
        rel="noreferrer"
        aria-label="联系作者，希望-之火"
      >
        <strong>联系作者，欢迎定制</strong>
        <span>@希望-之火</span>
      </a>
    </aside>

    <main class="workspace">
      <header class="topbar">
        <button
          class="icon-button"
          type="button"
          title="折叠菜单"
          aria-label="折叠菜单"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <Menu :size="22" />
        </button>
        <nav class="top-nav" aria-label="页面导航">
          <button
            type="button"
            :class="{ active: currentPage === 'workspace' }"
            @click="showHomePage"
          >
            首页
          </button>
          <button
            type="button"
            :class="{ active: currentPage === 'api-docs' }"
            @click="showApiDocs"
          >
            API 文档
          </button>
          <button
            type="button"
            :class="{ active: currentPage === 'help' }"
            @click="showHelpPage"
          >
            帮助
          </button>
        </nav>
      </header>

      <HomePage v-if="currentPage === 'workspace'" />
      <ApiDocsPage v-else-if="currentPage === 'api-docs'" />
      <HelpPage v-else-if="currentPage === 'help'" />
    </main>

    <button class="help-button" type="button" title="帮助" aria-label="帮助" @click="showHelpPage">
      <HelpCircle :size="24" />
      <span>帮助</span>
    </button>
  </div>
</template>
