<script setup>
import {
  AlertCircle,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  CloudUpload,
  Code2,
  Download,
  FileArchive,
  FileCheck2,
  FileJson2,
  FileText,
  MoreHorizontal,
  Plus,
  RefreshCw,
  X
} from 'lucide-vue-next'
import { useBatchWorkspaceContext } from '../context/batchWorkspace'

const {
  API_BASE,
  RULE_FILE_ACCEPT,
  fileInput,
  folderInput,
  ruleFileInput,
  selectedUploadType,
  selectedFiles,
  ruleFiles,
  currentTask,
  taskHistory,
  selectedTaskTab,
  isSubmitting,
  isLoadingTasks,
  isTestingAi,
  isTogglingPause,
  isDeletingTask,
  errorMessage,
  aiTestResult,
  sidebarCollapsed,
  currentPage,
  activeNavTarget,
  openTaskMenuId,
  operationMenuOpen,
  providerOptions,
  aiStyleOptions,
  operationOptions,
  operation,
  customInstruction,
  aiConfig,
  selectedOperationOption,
  navGroups,
  workflowSteps,
  uploadTypes,
  uploadModeHint,
  helpGuideSteps,
  helpTips,
  chinaApiDocs,
  buildApiCurlExample,
  selectedProviderMeta,
  taskResults,
  terminalTask,
  canPauseTask,
  canResumeTask,
  progressPercent,
  canTestAiConnection,
  modelFieldLabel,
  modelFieldPlaceholder,
  apiUrlPlaceholder,
  apiKeyPlaceholder,
  processingCount,
  estimatedProcessingTime,
  stats,
  allTrackedTasks,
  taskNameIndex,
  recentTasks,
  processingItems,
  resultStats,
  workEvents,
  aiThinkingEvents,
  aiExecutionEvents,
  currentAiFile,
  pendingFileCount,
  aiWorkFocus,
  operationLabel,
  selectOperation,
  statusText,
  statusTone,
  taskRuleLabel,
  resultScoreHeader,
  resultSummaryHeader,
  resultDisplayText,
  aiProcessPlaceholder,
  displayTaskName,
  eventPhaseLabel,
  displayThinkingTitle,
  displayThinkingDetail,
  displayEventDetail,
  splitFilePath,
  outputDisplayName,
  outputDisplayParent,
  selectUploadType,
  triggerUpload,
  triggerFolderUpload,
  handleFileChange,
  removeFile,
  clearFiles,
  triggerRuleFileUpload,
  handleRuleFileChange,
  handleRuleFileDrop,
  removeRuleFile,
  clearRuleFiles,
  formatFileSize,
  handleDrop,
  testAiConnection,
  submitTask,
  loadTask,
  loadTaskHistory,
  toggleTaskMenu,
  closeTaskMenu,
  viewTaskDetails,
  deleteTask,
  togglePauseTask,
  loadAppConfig,
  startPolling,
  downloadUrl,
  outputUrl,
  isResultActionPending,
  canReprocessResultItem,
  canClearResultItem,
  reprocessButtonText,
  reprocessResult,
  clearResult,
  formatEventTime,
  isNavItemActive,
  handleNavItem,
  showPage,
  showApiDocs,
  showHelpPage,
  showHomePage,
  scrollToSection
} = useBatchWorkspaceContext()
</script>

<template>
  <section id="overview" class="hero-row">
    <div>
      <h1>欢迎使用批处理文件平台</h1>
      <p>按班级或作业批量上传，逐份调用 AI 处理，并集中导出结果与报告。</p>
    </div>
  </section>

  <section v-if="errorMessage" class="alert-message">
    <AlertCircle :size="18" />
    <span>{{ errorMessage }}</span>
  </section>

  <section class="workflow-strip" aria-label="批处理流程">
    <button
      v-for="(step, index) in workflowSteps"
      :key="step.target"
      type="button"
      class="workflow-step"
      @click="scrollToSection(step.target)"
    >
      <span class="workflow-index">{{ index + 1 }}</span>
      <component :is="step.icon" :size="18" />
      <span>
        <strong>{{ step.label }}</strong>
        <small>{{ step.desc }}</small>
      </span>
    </button>
  </section>

  <section class="stats-grid" aria-label="数据概览">
    <article v-for="stat in stats" :key="stat.label" class="stat-card">
      <div class="stat-icon" :class="stat.tone">
        <component :is="stat.icon" :size="28" />
      </div>
      <div>
        <span>{{ stat.label }}</span>
        <strong>{{ stat.value }}</strong>
        <p>{{ stat.trend }}</p>
      </div>
    </article>
  </section>

  <section class="main-grid">
    <article id="upload" class="panel upload-panel" :class="{ 'has-selected-files': selectedFiles.length }">
      <div class="panel-head">
        <h2>上传文件</h2>
        <button v-if="selectedFiles.length" class="mini-button" type="button" @click="clearFiles">清空</button>
      </div>
      <input ref="fileInput" class="hidden-input" type="file" multiple @change="handleFileChange" />
      <input ref="folderInput" class="hidden-input" type="file" webkitdirectory directory multiple @change="handleFileChange" />
      <div class="type-tabs" aria-label="上传类型">
        <button
          v-for="type in uploadTypes"
          :key="type.key"
          type="button"
          :class="{ active: selectedUploadType === type.key }"
          :aria-pressed="selectedUploadType === type.key"
          @click="selectUploadType(type.key)"
        >
          <component :is="type.icon" :size="16" />
          {{ type.label }}
        </button>
      </div>
      <div class="drop-zone" @dragover.prevent @drop="handleDrop">
        <div class="upload-icon">
          <CloudUpload :size="46" />
        </div>
        <strong>拖拽文件或文件夹到此处上传</strong>
        <span class="upload-mode-hint">{{ uploadModeHint }}</span>
        <div class="drop-actions">
          <button type="button" @click="triggerUpload(selectedUploadType === 'folder' ? 'multiple' : selectedUploadType)">选择文件</button>
          <button class="secondary-action" type="button" @click="triggerFolderUpload">选择文件夹</button>
        </div>
      </div>
      <div class="selected-files" v-if="selectedFiles.length" aria-label="已选择文件列表">
        <div class="selected-files-list">
          <div v-for="(item, index) in selectedFiles" :key="`${item.path}-${item.size}`">
            <span :title="item.path">{{ item.path }}</span>
            <button type="button" title="移除文件" @click="removeFile(index)">
              <X :size="14" />
            </button>
          </div>
        </div>
      </div>
      <div class="panel-foot">
        <span>已选择：{{ selectedFiles.length }} 个文件</span>
        <a href="#">支持代码、文本、表格、文档、压缩包</a>
      </div>
    </article>

    <article id="rules" class="panel rules-panel">
      <div class="panel-head">
        <h2>处理规则</h2>
      </div>
      <div class="form-field operation-field">
        <span>批处理操作</span>
        <div class="operation-select" :class="{ open: operationMenuOpen }" @click.stop>
          <button
            class="operation-select-trigger"
            type="button"
            :aria-expanded="operationMenuOpen"
            aria-haspopup="listbox"
            @click="operationMenuOpen = !operationMenuOpen"
          >
            <span class="operation-choice-icon" :class="selectedOperationOption.tone">
              <component :is="selectedOperationOption.icon" :size="22" />
            </span>
            <span class="operation-choice-copy">
              <strong>{{ selectedOperationOption.label }}</strong>
              <small>{{ selectedOperationOption.description }}</small>
            </span>
            <ChevronDown class="operation-select-arrow" :size="18" />
          </button>
          <div v-if="operationMenuOpen" class="operation-choice-list" role="listbox" aria-label="批处理操作">
            <button
              v-for="item in operationOptions"
              :key="item.value"
              class="operation-choice"
              :class="{ active: operation === item.value }"
              type="button"
              role="option"
              :aria-selected="operation === item.value"
              @click="selectOperation(item.value)"
            >
              <span class="operation-choice-icon" :class="item.tone">
                <component :is="item.icon" :size="22" />
              </span>
              <span class="operation-choice-copy">
                <strong>{{ item.label }}</strong>
                <small>{{ item.description }}</small>
              </span>
            </button>
          </div>
        </div>
      </div>
      <label class="form-field rules-instruction-field">
        自定义批处理逻辑
        <textarea v-model="customInstruction" class="text-area rules-instruction-area" rows="9" />
      </label>
      <input
        ref="ruleFileInput"
        class="hidden-input"
        type="file"
        multiple
        :accept="RULE_FILE_ACCEPT"
        @change="handleRuleFileChange"
      />
      <div class="rule-file-uploader" :class="{ 'has-files': ruleFiles.length }" @dragover.prevent @drop="handleRuleFileDrop">
        <div class="rule-file-uploader-copy">
          <FileText :size="20" />
          <div>
            <strong>上传批处理逻辑文件</strong>
            <span>支持 PDF、Word、Markdown、TXT 等格式，可上传多个，会与上方文字说明一起发送给 AI。</span>
          </div>
        </div>
        <button type="button" @click="triggerRuleFileUpload">选择规则文件</button>
        <div v-if="ruleFiles.length" class="rule-file-selected-list">
          <div v-for="(file, index) in ruleFiles" :key="`${file.name}-${file.size}-${file.lastModified}`" class="rule-file-selected">
            <div>
              <strong :title="file.name">{{ file.name }}</strong>
              <span>{{ formatFileSize(file.size) }}</span>
            </div>
            <button
              class="rule-file-remove-button"
              type="button"
              title="移除规则文件"
              aria-label="移除规则文件"
              @click="removeRuleFile(index)"
            >
              <X :size="16" />
            </button>
          </div>
        </div>
      </div>
    </article>

    <article id="ai-config" class="panel ai-panel">
      <div class="panel-head">
        <h2>AI 配置</h2>
        <div class="panel-head-actions">
          <a href="#api-docs" @click.prevent="showApiDocs">API 文档</a>
          <span class="config-tag">运行时使用</span>
        </div>
      </div>

      <p class="ai-support-copy">默认使用 DeepSeek 提供商；可从预设供应商中快速切换，或选择自定义配置手动填写兼容接口。</p>

      <label class="form-field">
        API 提供商
        <div class="provider-chip-grid" role="radiogroup" aria-label="API 提供商">
          <button
            v-for="provider in providerOptions"
            :key="provider.value"
            class="provider-chip"
            :class="{ active: aiConfig.provider === provider.value }"
            type="button"
            role="radio"
            :aria-checked="aiConfig.provider === provider.value"
            @click="aiConfig.provider = provider.value"
          >
            {{ provider.label }}
          </button>
        </div>
        <small class="provider-config-note">自定义配置需手动填写所有必要字段</small>
      </label>

      <div class="ai-hint-card">
        <Bot :size="16" />
        <div>
          <strong>{{ selectedProviderMeta.label }}</strong>
          <span>{{ selectedProviderMeta.description }}</span>
        </div>
      </div>

      <div class="ai-field-grid">
        <label class="form-field">
          接口格式
          <select v-model="aiConfig.apiStyle" class="select-field">
            <option v-for="item in aiStyleOptions" :key="item.value" :value="item.value">
              {{ item.label }}
            </option>
          </select>
        </label>
        <label class="form-field">
          {{ modelFieldLabel }}
          <input v-model="aiConfig.model" class="input-field" :placeholder="modelFieldPlaceholder" />
        </label>
      </div>

      <label class="form-field">
        API URL
        <input v-model="aiConfig.apiUrl" class="input-field" :placeholder="apiUrlPlaceholder" />
      </label>

      <label class="form-field">
        API Key
        <input v-model="aiConfig.apiKey" class="input-field" type="password" :placeholder="apiKeyPlaceholder" />
      </label>

      <div class="ai-action-row">
        <button class="ghost-button ai-test-button" type="button" :disabled="!canTestAiConnection" @click="testAiConnection">
          <RefreshCw :size="16" :class="{ spinning: isTestingAi }" />
          {{ isTestingAi ? '测试中...' : '测试连通性' }}
        </button>
        <button class="primary-button ai-submit-button" type="button" :disabled="isSubmitting" @click="submitTask">
          <Plus :size="16" />
          {{ isSubmitting ? '提交中...' : '提交并开始处理' }}
        </button>
      </div>

      <div v-if="aiTestResult" class="ai-test-result" :class="aiTestResult.ok ? 'success' : 'error'">
        <div class="ai-test-head">
          <CheckCircle2 v-if="aiTestResult.ok" :size="16" />
          <AlertCircle v-else :size="16" />
          <strong>{{ aiTestResult.ok ? '连接成功' : '连接失败' }}</strong>
        </div>
        <p :title="aiTestResult.message">
          {{ aiTestResult.ok ? `${aiTestResult.model || aiConfig.model} 可用，${aiTestResult.latency_ms} ms` : aiTestResult.message }}
        </p>
      </div>

      <div class="connection-ok">
        <Check :size="14" />
        API Key 不会写入本地报告
      </div>
    </article>
  </section>

  <section id="tasks" class="content-grid">
    <article class="panel task-panel">
      <div class="tabs">
        <button :class="{ active: selectedTaskTab === 'recent' }" type="button" @click="selectedTaskTab = 'recent'">最近任务</button>
        <button :class="{ active: selectedTaskTab === 'all' }" type="button" @click="selectedTaskTab = 'all'">全部任务</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>任务名称</th>
              <th>文件数量</th>
              <th>处理规则</th>
              <th>状态</th>
              <th>创建时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="task in recentTasks" :key="task.id">
              <td :title="task.originalName">{{ task.name }}</td>
              <td>{{ task.files }}</td>
              <td>{{ task.rule }}</td>
              <td>
                <span class="status-pill" :class="task.tone">{{ task.status }}</span>
              </td>
              <td>{{ task.time }}</td>
              <td class="task-action-cell" @click.stop>
                <button
                  class="row-action"
                  type="button"
                  title="任务操作"
                  aria-label="任务操作"
                  :aria-expanded="openTaskMenuId === task.id"
                  @click="toggleTaskMenu(task.id)"
                >
                  <MoreHorizontal :size="18" />
                </button>
                <div v-if="openTaskMenuId === task.id" class="task-action-menu">
                  <button type="button" @click="viewTaskDetails(task.id)">查看详情</button>
                  <a :href="`${API_BASE}/api/tasks/${task.id}/report/json`">下载 JSON 报告</a>
                  <button class="danger" type="button" :disabled="isDeletingTask" @click="deleteTask(task)">删除任务</button>
                </div>
              </td>
            </tr>
            <tr v-if="!recentTasks.length">
              <td colspan="6">{{ isLoadingTasks ? '任务加载中...' : '暂无任务' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>

    <aside class="right-column">
      <article class="panel progress-panel">
        <div class="panel-head">
          <h2>处理中任务</h2>
        </div>
        <div class="progress-list">
          <div v-for="item in processingItems" :key="item.name" class="progress-item">
            <div class="progress-title">
              <span>{{ item.name }}</span>
              <small>{{ item.current }}/{{ item.total }}</small>
            </div>
            <div class="progress-line">
              <span :style="{ width: `${Math.round((item.current / item.total) * 100)}%` }" />
            </div>
            <strong>{{ Math.round((item.current / item.total) * 100) }}%</strong>
          </div>
        </div>
      </article>

      <article class="panel donut-panel">
        <h2>处理结果统计</h2>
        <div class="donut-content">
          <div class="donut" :style="{ background: `conic-gradient(#17bf73 0 ${progressPercent}%, #3f6df6 ${progressPercent}% 100%)` }">
            <div>
              <strong>{{ currentTask?.total_files || 0 }}</strong>
              <span>总文件</span>
            </div>
          </div>
          <div class="legend">
            <div v-for="item in resultStats" :key="item.label">
              <i :style="{ background: item.color }" />
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
        </div>
      </article>
    </aside>
  </section>

  <section id="ai-work" class="ai-work-section">
    <article class="panel ai-work-panel">
      <div class="panel-head">
        <h2>AI 详细工作</h2>
        <div class="ai-work-actions">
          <button
            v-if="canPauseTask"
            class="mini-button resume-button"
            type="button"
            :disabled="isTogglingPause"
            @click="togglePauseTask('pause')"
          >
            暂停处理
          </button>
          <button
            v-if="canResumeTask"
            class="mini-button resume-button"
            type="button"
            :disabled="isTogglingPause"
            @click="togglePauseTask('resume')"
          >
            继续处理
          </button>
        </div>
      </div>

      <div v-if="!currentTask" class="empty-state ai-work-empty">
        <Bot :size="28" />
        <span>提交任务后，这里会按时间顺序展示 AI 正在处理第几个文件、有没有回退、何时生成报告。</span>
      </div>

      <div v-else class="ai-work-content">
        <div class="ai-work-focus" :class="aiWorkFocus.tone">
          <span>当前处理进度</span>
          <strong>{{ aiWorkFocus.label }}</strong>
          <p>{{ aiWorkFocus.detail }}</p>
        </div>

        <div class="ai-work-layout">
          <div class="ai-work-summary">
            <div class="ai-work-stat">
              <span>当前文件</span>
              <strong>{{ currentAiFile || '等待下一个文件' }}</strong>
            </div>
            <div class="ai-work-stat">
              <span>已处理</span>
              <strong>{{ currentTask.processed_files + currentTask.failed_files }} / {{ currentTask.total_files }}</strong>
            </div>
            <div class="ai-work-stat">
              <span>剩余文件</span>
              <strong>{{ pendingFileCount }}</strong>
            </div>
            <div class="ai-work-stat">
              <span>当前状态</span>
              <strong>{{ currentTask.message || statusText(currentTask.status) }}</strong>
            </div>
          </div>

          <div class="ai-work-streams">
            <section class="ai-work-subpanel">
              <div class="ai-work-subhead">
                <strong>AI 真实处理过程</strong>
                <span>{{ aiThinkingEvents.length }}</span>
              </div>
              <div v-if="aiThinkingEvents.length" class="ai-work-stream compact ai-work-log-stream">
                <article
                  v-for="event in aiThinkingEvents"
                  :key="event.id"
                  class="ai-work-log-entry"
                  :class="event.status"
                >
                  <div class="ai-work-log-meta">
                    <strong>{{ displayThinkingTitle(event) }}</strong>
                    <span>{{ formatEventTime(event.created_at) }}</span>
                  </div>
                  <p v-if="event.file_path" class="ai-work-file">{{ event.file_path }}</p>
                  <pre class="ai-work-log-text">{{ displayThinkingDetail(event, currentTask) }}</pre>
                </article>
              </div>
              <p v-else class="ai-work-placeholder">{{ aiProcessPlaceholder(currentTask) }}</p>
            </section>

            <section class="ai-work-subpanel">
              <div class="ai-work-subhead">
                <strong>执行过程</strong>
                <span>{{ aiExecutionEvents.length }}</span>
              </div>
              <div class="ai-work-stream compact">
                <article
                  v-for="event in aiExecutionEvents"
                  :key="event.id"
                  class="ai-work-event"
                  :class="event.status"
                >
                  <div class="ai-work-event-head">
                    <strong>{{ event.title }}</strong>
                    <span>{{ formatEventTime(event.created_at) }}</span>
                  </div>
                  <span class="phase-pill">{{ eventPhaseLabel(event.phase) }}</span>
                  <p v-if="event.file_path" class="ai-work-file">{{ event.file_path }}</p>
                  <p class="ai-work-detail">{{ displayEventDetail(event) }}</p>
                </article>
              </div>
            </section>
          </div>
        </div>
      </div>
    </article>
  </section>

  <section class="result-grid">
    <article id="results" class="panel result-panel">
      <div class="panel-head result-panel-head">
        <div class="result-panel-title">
          <h2>文件处理结果</h2>
          <p class="result-panel-copy">
            {{ currentTask
              ? `共 ${taskResults.length} 个文件，已完成 ${currentTask.processed_files} 个，失败 ${currentTask.failed_files} 个。`
              : `提交任务后，这里会显示每个文件的状态、${resultScoreHeader()}、${resultSummaryHeader()}和输出结果。` }}
          </p>
        </div>
        <div class="panel-head-actions result-export-actions">
          <a class="result-export-link" :class="{ disabled: !currentTask }" :href="downloadUrl('zip')" title="下载修改后文件 ZIP">
            <FileArchive :size="16" />
            <span>ZIP</span>
          </a>
          <a class="result-export-link" :class="{ disabled: !currentTask }" :href="downloadUrl('json')" title="下载 JSON 报告">
            <FileJson2 :size="16" />
            <span>JSON</span>
          </a>
          <a class="result-export-link" :class="{ disabled: !currentTask }" :href="downloadUrl('html')" title="下载 HTML 报告">
            <Code2 :size="16" />
            <span>HTML</span>
          </a>
          <a class="result-export-link" :class="{ disabled: !currentTask }" :href="downloadUrl('pdf')" title="下载 PDF 报告">
            <FileText :size="16" />
            <span>PDF</span>
          </a>
          <a class="result-export-primary" :class="{ disabled: !currentTask }" :href="downloadUrl('zip')">
            <Download :size="16" />
            <span>下载全部结果</span>
          </a>
        </div>
      </div>
      <div class="empty-state result-empty-state" v-if="!taskResults.length">
        <div class="result-empty-icon">
          <FileCheck2 :size="28" />
        </div>
        <span>提交任务后，这里会显示每个文件的状态、{{ resultScoreHeader() }}、{{ resultSummaryHeader() }}和输出结果。</span>
      </div>
      <div v-else class="table-wrap result-table-wrap">
        <table>
          <thead>
            <tr>
              <th>文件名</th>
              <th>操作类型</th>
              <th>状态</th>
              <th>{{ resultScoreHeader(currentTask) }}</th>
              <th>{{ resultSummaryHeader(currentTask) }}</th>
              <th>输出</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in taskResults" :key="item.id">
              <td :title="item.relative_path">
                <div class="result-file-name">
                  <strong>{{ splitFilePath(item.relative_path).name }}</strong>
                  <small v-if="splitFilePath(item.relative_path).parent">{{ splitFilePath(item.relative_path).parent }}</small>
                </div>
              </td>
              <td>{{ taskRuleLabel(currentTask) }}</td>
              <td>
                <span class="status-pill" :class="statusTone(item.status)">{{ statusText(item.status) }}</span>
              </td>
              <td>{{ item.score ?? '-' }}</td>
              <td>{{ resultDisplayText(item, currentTask) }}</td>
              <td class="result-output-cell">
                <a v-if="item.output_path" class="result-output-link" :href="outputUrl(item)" :title="item.output_path">
                  <strong>{{ outputDisplayName(item) }}</strong>
                  <small v-if="outputDisplayParent(item)">{{ outputDisplayParent(item) }}</small>
                </a>
                <span v-else>-</span>
              </td>
              <td class="result-action-cell">
                <div class="result-row-actions">
                  <button
                    class="result-row-action"
                    type="button"
                    title="使用当前规则和 AI 配置重新处理该文件"
                    :disabled="!canReprocessResultItem(item) || isResultActionPending(item.id)"
                    @click="reprocessResult(item)"
                  >
                    <RefreshCw :size="13" :class="{ spinning: isResultActionPending(item.id) }" />
                    {{ reprocessButtonText(item) }}
                  </button>
                  <button
                    class="result-row-action danger"
                    type="button"
                    title="清空该文件的处理结果和输出文件"
                    :disabled="!canClearResultItem(item) || isResultActionPending(item.id)"
                    @click="clearResult(item)"
                  >
                    <X :size="13" />
                    删除结果
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>
  </section>
</template>
