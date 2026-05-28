<script setup>
import { Bot, CheckCircle2, CloudUpload, Sparkles } from 'lucide-vue-next'
import { useBatchWorkspaceContext } from '../context/batchWorkspace'

const { helpGuideSteps, helpTips, scrollToSection } = useBatchWorkspaceContext()
</script>

<template>
  <section id="help-guide" class="help-page">
    <article class="help-hero-panel">
      <div class="help-hero-copy">
        <span class="section-kicker help-hero-kicker">
          <Sparkles :size="13" />
          平台操作指南
        </span>
        <h2>跟着小助手完成一次批处理</h2>
        <p>
          从上传文件到导出报告，只需要按顺序完成四个动作。下面用图文把每一步拆开，适合第一次使用时对照操作。
        </p>
        <div class="help-hero-actions">
          <button class="primary-button" type="button" @click="scrollToSection('upload')">
            <CloudUpload :size="16" />
            开始上传
          </button>
          <button class="ghost-help-button" type="button" @click="scrollToSection('ai-config')">
            <Bot :size="16" />
            去配置 AI
          </button>
        </div>
      </div>

      <img
        class="help-hero-image"
        :src="'/assets/help-hero-banner.png'"
        alt=""
        aria-hidden="true"
        @error="$event.target.style.display = 'none'"
      />
    </article>

    <section class="help-step-grid" aria-label="平台操作步骤">
      <article v-for="step in helpGuideSteps" :key="step.title" class="help-step-card" :class="step.tone">
        <div class="help-step-visual">
          <img :src="step.image" :alt="step.imageAlt" />
        </div>

        <div class="help-step-content">
          <div class="help-step-title">
            <span>{{ step.label }}</span>
            <component :is="step.icon" :size="22" />
          </div>
          <h3>{{ step.title }}</h3>
          <p>{{ step.detail }}</p>
        </div>
      </article>
    </section>

    <section class="help-tips-panel">
      <div class="help-tips-copy">
        <img
          class="help-tips-image"
          :src="'/assets/help-tips-banner.png'"
          alt=""
          aria-hidden="true"
          @error="$event.target.style.display = 'none'"
        />
        <span class="section-kicker help-tips-kicker">
          <Sparkles :size="13" />
          新手小贴士
        </span>
        <h2>让批处理更稳的几个习惯</h2>
      </div>
      <div class="help-tips-list">
        <div v-for="(tip, index) in helpTips" :key="tip" class="help-tip-card" :class="`tip-${index}`">
          <span class="help-tip-icon">
            <CheckCircle2 :size="20" />
          </span>
          <span>{{ tip }}</span>
        </div>
      </div>
    </section>
  </section>
</template>
