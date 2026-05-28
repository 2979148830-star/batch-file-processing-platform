<script setup>
import {
  BookOpen,
  Code2,
  Database,
  Globe2,
  Rocket,
  ShieldCheck,
  Star,
  Zap
} from 'lucide-vue-next'
import { useBatchWorkspaceContext } from '../context/batchWorkspace'

const { chinaApiDocs, buildApiCurlExample, scrollToSection } = useBatchWorkspaceContext()

const apiHeroHighlights = [
  { icon: ShieldCheck, title: '国产可用', desc: '稳定可靠' },
  { icon: Code2, title: '兼容 OpenAI', desc: '无缝迁移' },
  { icon: Zap, title: '快速接入', desc: '高效集成' }
]

const apiHeroFeatures = [
  { icon: Globe2, title: '多平台覆盖', desc: '主流国产模型一网打尽' },
  { icon: ShieldCheck, title: '官方文档直达', desc: '快速跳转，减少查找时间' },
  { icon: Database, title: '结构化整理', desc: '清晰对比，一目了然' },
  { icon: Star, title: '持续更新', desc: '紧跟官方，保持最新' }
]
</script>

<template>
  <section id="api-docs" class="api-docs-section">
    <article class="api-docs-panel">
      <div class="api-docs-hero">
        <div class="api-docs-hero-main">
          <div class="api-docs-copy">
            <span class="section-kicker api-docs-kicker">
              <BookOpen :size="18" />
              API 调用说明
            </span>
            <h2>
              <span>国产 AI 模型</span>
              <span>接入速查</span>
            </h2>
            <i class="api-docs-title-line" aria-hidden="true" />
            <p>
              本页整理常见中国 AI 服务的调用基地址、常用模型名、调用方式和官方原始文档地址。
              大多数服务支持 OpenAI 兼容的 Chat Completions，本项目也优先按这个格式提交批处理任务。
            </p>
            <div class="api-docs-highlights" aria-label="接入特点">
              <div v-for="item in apiHeroHighlights" :key="item.title" class="api-docs-highlight">
                <span>
                  <component :is="item.icon" :size="22" />
                </span>
                <div>
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.desc }}</small>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div class="api-docs-quick">
          <div class="api-docs-quick-title">
            <span>
              <Code2 :size="24" />
            </span>
            <strong>通用请求格式</strong>
          </div>
          <div class="api-docs-code-card">
            <span>Authorization: Bearer API_KEY</span>
            <span>POST /chat/completions</span>
            <span>model 填写官方模型 ID 或平台接入点 ID</span>
            <span>messages 符合 OpenAI 兼容格式</span>
            <span>stream 可选，是否流式返回</span>
            <em>更多参数请参考各平台官方文档。</em>
          </div>
          <button class="api-docs-back" type="button" @click="scrollToSection('ai-config')">
            <Rocket :size="20" />
            返回 AI 配置
          </button>
          <p>前往配置页面管理你的模型接入</p>
        </div>
        <div class="api-docs-feature-bar">
          <div v-for="item in apiHeroFeatures" :key="item.title" class="api-docs-feature">
            <span>
              <component :is="item.icon" :size="26" />
            </span>
            <div>
              <strong>{{ item.title }}</strong>
              <small>{{ item.desc }}</small>
            </div>
          </div>
        </div>
      </div>

      <div class="api-docs-notice">
        <ShieldCheck :size="18" />
        <p>
          模型列表会随供应商更新而变化；卡片中展示的是常用模型示例，正式接入前请点“官方模型列表”复制最新模型 ID。
        </p>
      </div>

      <div class="api-docs-grid">
        <article v-for="api in chinaApiDocs" :key="api.name" class="api-provider-card">
          <div class="api-provider-head">
            <div>
              <span>{{ api.shortName }}</span>
              <h3>{{ api.name }}</h3>
            </div>
            <strong>{{ api.style }}</strong>
          </div>

          <div class="api-link-row">
            <a :href="api.docUrl" target="_blank" rel="noreferrer">官方调用文档</a>
            <a :href="api.modelUrl" target="_blank" rel="noreferrer">官方模型列表</a>
          </div>

          <dl class="api-detail-list">
            <div>
              <dt>API URL</dt>
              <dd>{{ api.baseUrl }}</dd>
            </div>
            <div>
              <dt>调用路径</dt>
              <dd>{{ api.chatPath }}</dd>
            </div>
            <div>
              <dt>示例模型</dt>
              <dd>{{ api.sampleModel }}</dd>
            </div>
          </dl>

          <div class="api-model-block">
            <strong>常用模型</strong>
            <div class="api-model-chips">
              <span v-for="model in api.models" :key="`${api.name}-${model}`">{{ model }}</span>
            </div>
          </div>

          <p class="api-provider-note">{{ api.note }}</p>

          <pre class="api-code-block"><code>{{ buildApiCurlExample(api) }}</code></pre>
        </article>
      </div>
    </article>
  </section>
</template>
