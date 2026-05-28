import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import {
  AlertCircle,
  BarChart3,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Clock3,
  CloudUpload,
  Code2,
  Download,
  FileArchive,
  FileCheck2,
  FileSearch,
  FileText,
  Files,
  FolderOpen,
  Home,
  SlidersHorizontal,
  Sparkles,
  Tags
} from 'lucide-vue-next'

export function useBatchWorkspace() {
  const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
  const RULE_FILE_ACCEPT = '.pdf,.doc,.docx,.md,.markdown,.txt,.rtf,.csv,.json,.yaml,.yml'
  const CUSTOM_PROVIDER_VALUE = 'Custom Provider'
  const DEFAULT_CUSTOM_INSTRUCTION = '先识别文件类型，再按所选批处理操作逐份处理，输出结果值、简要说明和可下载的处理结果。支持文字或文件描述，文件可上传多个。'

  function providerOption({
    value,
    label = value,
    apiUrl = '',
    apiStyle = 'openai',
    apiVersion = '',
    model = '',
    description = '',
    apiUrlPlaceholder = '',
    modelPlaceholder = '',
    apiKeyPlaceholder = '按该提供商要求填写 API Key',
    extraHeaders = {}
  }) {
    const resolvedApiUrl = apiUrl || (value === CUSTOM_PROVIDER_VALUE ? '' : (apiUrlPlaceholder || 'https://your-provider.example.com/v1'))
    return {
      value,
      label,
      apiUrl: resolvedApiUrl,
      apiStyle,
      apiVersion,
      model,
      description: description || `${label} 提供商预设，可按实际账号信息调整 API URL、模型和请求格式。`,
      apiUrlPlaceholder: apiUrlPlaceholder || resolvedApiUrl || 'https://your-provider.example.com/v1',
      modelPlaceholder: modelPlaceholder || model || 'your-model-name',
      apiKeyPlaceholder,
      extraHeaders
    }
  }

  const DEFAULT_PROVIDER_OPTIONS = [
    providerOption({
      value: 'DeepSeek',
      apiUrl: 'https://api.deepseek.com',
      model: 'deepseek-v4-pro',
      description: 'DeepSeek 官方 OpenAI 兼容接口，作为默认提供商使用。',
      apiUrlPlaceholder: 'https://api.deepseek.com',
      modelPlaceholder: 'deepseek-v4-pro',
      apiKeyPlaceholder: 'sk-...'
    }),
    providerOption({
      value: CUSTOM_PROVIDER_VALUE,
      label: '自定义配置',
      description: '自定义配置需手动填写所有必要字段，适合未列出的兼容接口。',
      apiKeyPlaceholder: '按你的服务要求填写'
    }),
    providerOption({
      value: 'Claude Official',
      apiUrl: 'https://api.anthropic.com',
      apiStyle: 'anthropic',
      model: 'claude-3-5-sonnet-latest',
      description: 'Claude Official 官方 Anthropic Messages 接口。',
      apiUrlPlaceholder: 'https://api.anthropic.com',
      modelPlaceholder: 'claude-3-5-sonnet-latest',
      apiKeyPlaceholder: 'sk-ant-...'
    }),
    providerOption({
      value: 'Tongyi Qianwen',
      label: '千问',
      apiUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      model: 'qwen3.6-plus',
      description: '阿里云百炼通义千问 OpenAI 兼容接口，可按需要切换其他 qwen 模型。',
      apiUrlPlaceholder: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      modelPlaceholder: 'qwen3.6-plus',
      apiKeyPlaceholder: '填写阿里云百炼 API Key'
    }),
    providerOption({ value: '胜算云' }),
    providerOption({ value: 'ModelScope', apiUrlPlaceholder: 'https://api-inference.modelscope.cn/v1' }),
    providerOption({ value: 'AiHubMix', apiUrlPlaceholder: 'https://aihubmix.com/v1' }),
    providerOption({ value: 'SiliconFlow', apiUrlPlaceholder: 'https://api.siliconflow.cn/v1' }),
    providerOption({ value: 'SiliconFlow en', apiUrlPlaceholder: 'https://api.siliconflow.cn/v1' }),
    providerOption({ value: 'DMXAPI', apiUrlPlaceholder: 'https://www.dmxapi.com/v1' }),
    providerOption({ value: '优云智算' }),
    providerOption({
      value: 'OpenRouter',
      apiUrl: 'https://openrouter.ai/api/v1',
      model: 'openai/gpt-4o-mini',
      description: 'OpenRouter 模型聚合路由，按 OpenAI 兼容格式调用。',
      apiUrlPlaceholder: 'https://openrouter.ai/api/v1',
      modelPlaceholder: 'openai/gpt-4o-mini',
      apiKeyPlaceholder: 'sk-or-...'
    }),
    providerOption({ value: 'TheRouter', apiUrlPlaceholder: 'https://api.therouter.ai/v1' }),
    providerOption({ value: 'Novita AI', apiUrlPlaceholder: 'https://api.novita.ai/v3/openai' }),
    providerOption({ value: 'Nvidia', apiUrlPlaceholder: 'https://integrate.api.nvidia.com/v1' }),
    providerOption({ value: 'PIPELLM' }),
    providerOption({ value: 'Gemini Native', apiUrlPlaceholder: 'https://generativelanguage.googleapis.com/v1beta/openai' }),
    providerOption({ value: 'PackyCode' }),
    providerOption({ value: 'Cubence' }),
    providerOption({ value: 'AIGoCode' }),
    providerOption({ value: 'RightCode' }),
    providerOption({ value: 'AICodeMirror' }),
    providerOption({ value: 'AICoding' }),
    providerOption({ value: 'CrazyRouter' }),
    providerOption({ value: 'SSSAiCode' }),
    providerOption({ value: 'Micu' }),
    providerOption({ value: 'CTok.ai' }),
    providerOption({ value: 'DDSHub' }),
    providerOption({ value: 'E-FlowCode' }),
    providerOption({ value: 'LionCCAPI' }),
    providerOption({ value: 'GitHub Copilot' }),
    providerOption({ value: 'Codex' }),
    providerOption({ value: 'LemonData' }),
    providerOption({
      value: 'Zhipu GLM',
      apiUrlPlaceholder: 'https://open.bigmodel.cn/api/paas/v4',
      modelPlaceholder: 'glm-4-plus',
      apiKeyPlaceholder: '填写智谱 API Key'
    }),
    providerOption({
      value: 'Zhipu GLM en',
      apiUrlPlaceholder: 'https://open.bigmodel.cn/api/paas/v4',
      modelPlaceholder: 'glm-4-plus',
      apiKeyPlaceholder: '填写智谱 API Key'
    }),
    providerOption({ value: 'Bailian', apiUrlPlaceholder: 'https://dashscope.aliyuncs.com/compatible-mode/v1' }),
    providerOption({ value: 'Bailian For Coding', apiUrlPlaceholder: 'https://dashscope.aliyuncs.com/compatible-mode/v1' }),
    providerOption({ value: 'Kimi', apiUrlPlaceholder: 'https://api.moonshot.cn/v1' }),
    providerOption({ value: 'Kimi For Coding', apiUrlPlaceholder: 'https://api.moonshot.cn/v1' }),
    providerOption({ value: 'StepFun', apiUrlPlaceholder: 'https://api.stepfun.com/v1' }),
    providerOption({ value: 'StepFun en', apiUrlPlaceholder: 'https://api.stepfun.com/v1' }),
    providerOption({ value: 'KAT-Coder' }),
    providerOption({ value: 'Longcat' }),
    providerOption({ value: 'MiniMax', apiUrlPlaceholder: 'https://api.minimax.chat/v1' }),
    providerOption({ value: 'MiniMax en', apiUrlPlaceholder: 'https://api.minimax.chat/v1' }),
    providerOption({ value: 'DouBaoSeed', apiUrlPlaceholder: 'https://ark.cn-beijing.volces.com/api/v3' }),
    providerOption({ value: 'BaiLing' }),
    providerOption({ value: 'Xiaomi MiMo' }),
    providerOption({
      value: 'AWS Bedrock (AKSK)',
      description: 'AWS Bedrock AKSK 预设仅展示供应商；当前后端不实现 AWS 签名协议，请接入兼容网关后填写 URL。'
    }),
    providerOption({
      value: 'AWS Bedrock (API Key)',
      description: 'AWS Bedrock API Key 预设仅展示供应商；当前后端不实现 AWS 原生协议，请接入兼容网关后填写 URL。'
    })
  ]

  const DEFAULT_AI_STYLE_OPTIONS = [
    { value: 'openai', label: 'OpenAI / Chat Completions' },
    { value: 'anthropic', label: 'Anthropic / Messages' },
    { value: 'azure-openai', label: 'Azure OpenAI' }
  ]

  const OPERATION_DETAILS = {
    text_analysis: {
      label: '文本分析',
      description: '分析文本情感、关键词、主题等',
      icon: FileText,
      tone: 'blue'
    },
    content_extraction: {
      label: '内容提取',
      description: '从文本中提取关键信息',
      icon: FileSearch,
      tone: 'purple'
    },
    code_review: {
      label: '代码批改',
      description: '检查代码质量、问题和改进点',
      icon: Code2,
      tone: 'green'
    },
    format_check: {
      label: '格式检查',
      description: '核对格式规范、字段和异常内容',
      icon: ClipboardCheck,
      tone: 'amber'
    },
    category_tagging: {
      label: '分类标签',
      description: '对文本进行分类并打标签',
      icon: Tags,
      tone: 'orange'
    },
    custom: {
      label: '自定义操作',
      description: '按自定义规则处理文件内容',
      icon: Sparkles,
      tone: 'rose'
    }
  }

  function operationOption(value, label = OPERATION_DETAILS[value]?.label || value) {
    const meta = OPERATION_DETAILS[value] || OPERATION_DETAILS.custom
    return {
      value,
      label,
      description: meta.description,
      icon: meta.icon,
      tone: meta.tone
    }
  }

  const DEFAULT_OPERATION_OPTIONS = [
    operationOption('code_review'),
    operationOption('text_analysis'),
    operationOption('content_extraction'),
    operationOption('format_check'),
    operationOption('category_tagging'),
    operationOption('custom')
  ]

  const OPERATION_DISPLAY_META = {
    code_review: {
      scoreLabel: '分数',
      resultLabel: '评语 / 批改结果',
      resultFallback: '暂无批改结果',
      processPlaceholder: 'AI 完成代码批改并写入输出文件后，会在这里展示批改复盘：如何评分、问题点、修改建议和文件改动。',
      scoreLineLabel: '评分结果',
      basisLabel: '给分依据',
      issueLabel: '扣分原因',
      outputLabel: '文件改动',
      processRecordLabel: '批改复盘'
    },
    text_analysis: {
      scoreLabel: '分析质量',
      resultLabel: '摘要 / 分析结果',
      resultFallback: '暂无分析结果',
      processPlaceholder: 'AI 完成文本分析后，会在这里展示分析复盘：主题识别、关键内容、主要结论和输出说明。',
      scoreLineLabel: '分析完成度',
      basisLabel: '分析依据',
      issueLabel: '发现的问题',
      outputLabel: '输出说明',
      processRecordLabel: '分析复盘'
    },
    content_extraction: {
      scoreLabel: '提取完整度',
      resultLabel: '提取结果',
      resultFallback: '暂无提取结果',
      processPlaceholder: 'AI 完成内容提取后，会在这里展示提取复盘：提取范围、关键字段、遗漏风险和输出说明。',
      scoreLineLabel: '提取完整度',
      basisLabel: '提取依据',
      issueLabel: '遗漏风险',
      outputLabel: '输出说明',
      processRecordLabel: '提取复盘'
    },
    format_check: {
      scoreLabel: '规范度',
      resultLabel: '检查结果',
      resultFallback: '暂无检查结果',
      processPlaceholder: 'AI 完成格式检查后，会在这里展示检查复盘：命中规则、异常项、规范性结论和输出说明。',
      scoreLineLabel: '格式规范度',
      basisLabel: '检查依据',
      issueLabel: '异常项',
      outputLabel: '输出说明',
      processRecordLabel: '检查复盘'
    },
    category_tagging: {
      scoreLabel: '置信度',
      resultLabel: '分类 / 标签',
      resultFallback: '暂无分类结果',
      processPlaceholder: 'AI 完成分类标签后，会在这里展示分类复盘：分类依据、标签结果、置信度和输出说明。',
      scoreLineLabel: '分类置信度',
      basisLabel: '分类依据',
      issueLabel: '不确定因素',
      outputLabel: '输出说明',
      processRecordLabel: '分类复盘'
    },
    custom: {
      scoreLabel: '完成度',
      resultLabel: '处理结果',
      resultFallback: '暂无处理结果',
      processPlaceholder: 'AI 完成自定义处理后，会在这里展示处理复盘：规则命中、主要证据、处理结论和输出说明。',
      scoreLineLabel: '完成度',
      basisLabel: '处理依据',
      issueLabel: '注意事项',
      outputLabel: '输出说明',
      processRecordLabel: '处理复盘'
    }
  }

  const LEGACY_PROCESS_REPLACEMENTS = {
    text_analysis: [
      ['评分结果', '分析完成度'],
      ['最终分数', '分析完成度'],
      ['给分依据', '分析依据'],
      ['扣分原因', '文本不足'],
      ['操作复盘', '主要发现'],
      ['文件改动', '输出说明'],
      ['批改复盘', '分析复盘'],
      ['批改结果', '分析结果'],
      ['AI 给出的分析完成度为', 'AI 给出的分析完成度为'],
      ['无扣分', '未发现明显文本不足'],
      ['具体代码或标记变化', '具体输出内容']
    ],
    content_extraction: [
      ['评分结果', '提取完整度'],
      ['最终分数', '提取完整度'],
      ['给分依据', '提取依据'],
      ['扣分原因', '遗漏风险'],
      ['操作复盘', '字段与事实提取'],
      ['文件改动', '输出说明'],
      ['批改复盘', '提取复盘'],
      ['批改结果', '提取结果'],
      ['无扣分', '未发现明显遗漏风险'],
      ['具体代码或标记变化', '具体输出内容']
    ],
    format_check: [
      ['评分结果', '格式规范度'],
      ['最终分数', '格式规范度'],
      ['给分依据', '检查依据'],
      ['扣分原因', '异常项'],
      ['操作复盘', '命中规则与检查结论'],
      ['文件改动', '修正建议 / 输出说明'],
      ['批改复盘', '检查复盘'],
      ['批改结果', '检查结果'],
      ['无扣分', '未发现明显格式异常'],
      ['具体代码或标记变化', '具体输出内容']
    ],
    category_tagging: [
      ['评分结果', '分类置信度'],
      ['最终分数', '分类置信度'],
      ['给分依据', '分类依据'],
      ['扣分原因', '不确定因素'],
      ['操作复盘', '分类与标签结果'],
      ['文件改动', '输出说明'],
      ['批改复盘', '分类复盘'],
      ['批改结果', '分类结果'],
      ['无扣分', '未发现明显不确定因素'],
      ['具体代码或标记变化', '具体输出内容']
    ],
    custom: [
      ['评分结果', '完成度'],
      ['最终分数', '完成度'],
      ['给分依据', '处理依据'],
      ['扣分原因', '注意事项'],
      ['操作复盘', '处理结论'],
      ['文件改动', '输出说明'],
      ['批改复盘', '处理复盘'],
      ['批改结果', '处理结果'],
      ['无扣分', '未发现明显注意事项'],
      ['具体代码或标记变化', '具体输出内容']
    ]
  }

  const RESULT_PROCESS_PROFILES = {
    text_analysis: {
      scopeLabel: '分析范围',
      resultLabel: '主题与主要发现',
      issueLabel: '文本不足',
      outputLabel: '输出说明',
      valueName: '分析完成度'
    },
    content_extraction: {
      scopeLabel: '提取范围',
      resultLabel: '字段与事实提取',
      issueLabel: '遗漏风险',
      outputLabel: '输出说明',
      valueName: '提取完整度'
    },
    format_check: {
      scopeLabel: '检查范围',
      resultLabel: '命中规则与检查结论',
      issueLabel: '异常项',
      outputLabel: '修正建议 / 输出说明',
      valueName: '格式规范度'
    },
    category_tagging: {
      scopeLabel: '分类范围',
      resultLabel: '分类与标签结果',
      issueLabel: '不确定因素',
      outputLabel: '输出说明',
      valueName: '分类置信度'
    },
    custom: {
      scopeLabel: '处理范围',
      resultLabel: '处理结论',
      issueLabel: '注意事项',
      outputLabel: '输出说明',
      valueName: '完成度'
    }
  }

  const DEFAULT_AI_CONFIG = {
    provider: 'DeepSeek',
    apiUrl: 'https://api.deepseek.com',
    apiKey: '',
    model: 'deepseek-v4-pro',
    apiStyle: 'openai',
    apiVersion: '',
    extraHeadersText: ''
  }

  const fileInput = ref(null)
  const folderInput = ref(null)
  const ruleFileInput = ref(null)
  const selectedUploadType = ref('multiple')
  const selectedFiles = ref([])
  const ruleFiles = ref([])
  const currentTask = ref(null)
  const taskHistory = ref([])
  const selectedTaskTab = ref('recent')
  const isSubmitting = ref(false)
  const isLoadingTasks = ref(false)
  const isTestingAi = ref(false)
  const isTogglingPause = ref(false)
  const isDeletingTask = ref(false)
  const errorMessage = ref('')
  const aiTestResult = ref(null)
  const pollTimer = ref(null)
  const sidebarCollapsed = ref(false)
  const currentPage = ref('workspace')
  const activeNavTarget = ref('overview')
  const openTaskMenuId = ref('')
  const operationMenuOpen = ref(false)
  const resultActionState = reactive({})

  const providerOptions = ref([...DEFAULT_PROVIDER_OPTIONS])
  const aiStyleOptions = ref([...DEFAULT_AI_STYLE_OPTIONS])
  const operationOptions = ref([...DEFAULT_OPERATION_OPTIONS])

  const operation = ref('code_review')
  const customInstruction = ref(DEFAULT_CUSTOM_INSTRUCTION)
  const aiConfig = reactive({ ...DEFAULT_AI_CONFIG })

  const selectedOperationOption = computed(() => {
    return operationOptions.value.find((item) => item.value === operation.value) || operationOptions.value[0] || DEFAULT_OPERATION_OPTIONS[0]
  })

  const navGroups = [
    {
      title: '处理流程',
      items: [
        { label: '工作台总览', desc: '数据与入口', icon: Home, target: 'overview' },
        { label: '上传作业', desc: '文件 / 文件夹', icon: CloudUpload, target: 'upload' },
        { label: '处理规则', desc: '处理逻辑', icon: SlidersHorizontal, target: 'rules' },
        { label: 'AI 接口', desc: '模型与密钥', icon: Bot, target: 'ai-config' }
      ]
    },
    {
      title: '任务跟踪',
      items: [
        { label: '任务队列', desc: '历史与进度', icon: ClipboardCheck, target: 'tasks' },
        { label: 'AI 工作流', desc: '逐份处理', icon: Sparkles, target: 'ai-work' },
        { label: '处理结果', desc: '结果与输出', icon: FileCheck2, target: 'results' },
        { label: '报告导出', desc: 'ZIP / PDF', icon: Download, target: 'results' }
      ]
    }
  ]

  const workflowSteps = [
    { label: '上传作业', desc: '批量导入学生文件', icon: CloudUpload, target: 'upload' },
    { label: '填写规则', desc: '指定处理逻辑', icon: SlidersHorizontal, target: 'rules' },
    { label: '配置 AI', desc: '选择接口并测试', icon: Bot, target: 'ai-config' },
    { label: '查看结果', desc: '跟踪处理与导出', icon: FileCheck2, target: 'ai-work' }
  ]

  const uploadTypes = [
    { key: 'single', label: '单个文件', icon: FileText },
    { key: 'multiple', label: '多文件', icon: Files },
    { key: 'zip', label: 'ZIP 压缩包', icon: FileArchive },
    { key: 'folder', label: '文件夹', icon: FolderOpen }
  ]

  const uploadModeHint = computed(() => {
    if (selectedUploadType.value === 'folder') {
      return '选择文件夹时只能确认文件夹，系统会自动导入其中的文件并保留目录结构。'
    }
    if (selectedUploadType.value === 'zip') {
      return 'ZIP 模式会优先显示压缩包；如需上传其他文档或代码，请切换到单个文件或多文件。'
    }
    if (selectedUploadType.value === 'single') {
      return '支持代码、文本、表格、文档等常见文件类型。'
    }
    return '支持代码、文本、表格、文档、压缩包等常见文件类型。'
  })

  const helpGuideSteps = [
    {
      label: '第一步',
      title: '上传要处理的文件',
      detail: '把单个文件、多文件、文件夹或 ZIP 拖到上传区，也可以点击选择文件。系统会保留文件夹结构，适合按班级或作业批量导入。',
      icon: CloudUpload,
      tone: 'sky',
      image: '/assets/help-step-1.png',
      imageAlt: '第一步 上传文件'
    },
    {
      label: '第二步',
      title: '填写批处理规则',
      detail: '选择文本分析、代码批改、格式检查或自定义操作，再写清评分标准、输出要求和特殊限制；规则文件也可以一起上传。',
      icon: SlidersHorizontal,
      tone: 'rose',
      image: '/assets/help-step-2.png',
      imageAlt: '第二步 填写处理规则'
    },
    {
      label: '第三步',
      title: '配置 AI 接口',
      detail: '选择 DeepSeek、千问、Kimi、智谱等提供商，填入 API URL、模型和 API Key，先点测试连通性，再提交任务。',
      icon: Bot,
      tone: 'mint',
      image: '/assets/help-step-3.png',
      imageAlt: '第三步 配置 AI'
    },
    {
      label: '第四步',
      title: '查看结果并导出',
      detail: '任务运行后可以看进度、暂停或继续；完成后按操作类型检查每个文件的结果值、说明和输出文件，再下载 ZIP、JSON、HTML 或 PDF 报告。',
      icon: Download,
      tone: 'amber',
      image: '/assets/help-step-4.png',
      imageAlt: '第四步 查看结果并导出'
    }
  ]

  const helpTips = [
    'API Key 只在本次任务运行时使用，不会写进本地报告。',
    '处理规则越具体，AI 输出越稳定；代码批改可写评分维度，其他任务可写输出字段和判断标准。',
    '批量任务运行中可以先观察 AI 工作流，发现规则不合适时暂停后调整。',
    '下载全部结果会把处理后的文件和报告打包成 ZIP。'
  ]

  const chinaApiDocs = [
    {
      name: 'DeepSeek',
      shortName: 'DeepSeek',
      style: 'OpenAI 兼容',
      baseUrl: 'https://api.deepseek.com',
      chatPath: '/chat/completions',
      envVar: '$DEEPSEEK_API_KEY',
      sampleModel: 'deepseek-v4-pro',
      models: ['deepseek-v4-pro', 'deepseek-chat', 'deepseek-reasoner'],
      note: '官方兼容 Chat Completions；需要推理能力时把 model 换成 deepseek-reasoner。',
      docUrl: 'https://api-docs.deepseek.com/',
      modelUrl: 'https://api-docs.deepseek.com/api/list-models'
    },
    {
      name: '阿里云百炼 / 通义千问',
      shortName: '百炼',
      style: 'OpenAI 兼容',
      baseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      chatPath: '/chat/completions',
      envVar: '$DASHSCOPE_API_KEY',
      sampleModel: 'qwen-plus',
      models: ['qwen-plus', 'qwen-turbo', 'qwen-max', 'qwen-long', 'qwen3-coder-plus', 'qwq-plus'],
      note: '百炼兼容 OpenAI SDK；模型很多，建议在官方模型列表复制最新模型 ID。',
      docUrl: 'https://help.aliyun.com/zh/model-studio/compatibility-of-openai-with-dashscope',
      modelUrl: 'https://help.aliyun.com/zh/model-studio/models'
    },
    {
      name: '智谱 AI / GLM',
      shortName: '智谱',
      style: 'OpenAI 兼容',
      baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
      chatPath: '/chat/completions',
      envVar: '$ZHIPU_API_KEY',
      sampleModel: 'glm-4.5',
      models: ['glm-5.1', 'glm-5.1-air', 'glm-4.5', 'glm-4.5-air', 'glm-z1-air'],
      note: '智谱开放平台提供 v4 兼容路径；新模型发布较快，生产环境以模型文档为准。',
      docUrl: 'https://docs.bigmodel.cn/',
      modelUrl: 'https://docs.bigmodel.cn/cn/guide/models'
    },
    {
      name: 'Moonshot AI / Kimi',
      shortName: 'Kimi',
      style: 'OpenAI 兼容',
      baseUrl: 'https://api.moonshot.cn/v1',
      chatPath: '/chat/completions',
      envVar: '$MOONSHOT_API_KEY',
      sampleModel: 'kimi-latest',
      models: ['kimi-latest', 'kimi-k2-0711-preview', 'moonshot-v1-8k', 'moonshot-v1-32k', 'moonshot-v1-128k'],
      note: 'Kimi 支持 OpenAI 风格调用；长上下文可选 moonshot-v1-128k 或官方推荐的新模型。',
      docUrl: 'https://platform.kimi.ai/docs/api/chat',
      modelUrl: 'https://platform.kimi.ai/docs/models'
    },
    {
      name: '阶跃星辰 / StepFun',
      shortName: 'StepFun',
      style: 'OpenAI 兼容',
      baseUrl: 'https://api.stepfun.com/v1',
      chatPath: '/chat/completions',
      envVar: '$STEPFUN_API_KEY',
      sampleModel: 'step-2-mini',
      models: ['step-2-mini', 'step-2-16k', 'step-1-8k', 'step-1-32k', 'step-1-128k'],
      note: '多数文本对话模型走 Chat Completions；如账号文档给出 stepfun.ai 新域名，可把 API URL 对应替换。',
      docUrl: 'https://platform.stepfun.com/docs',
      modelUrl: 'https://platform.stepfun.com/docs/llm/text'
    },
    {
      name: 'MiniMax',
      shortName: 'MiniMax',
      style: 'OpenAI 兼容',
      baseUrl: 'https://api.minimax.chat/v1',
      chatPath: '/chat/completions',
      envVar: '$MINIMAX_API_KEY',
      sampleModel: 'MiniMax-Text-01',
      models: ['MiniMax-M1', 'MiniMax-Text-01', 'MiniMax-VL-01', 'abab6.5s-chat', 'abab6.5g-chat'],
      note: 'MiniMax 官方接口与 OpenAI 兼容网关并存；若使用本项目的 OpenAI 格式，优先确认账号后台给出的兼容路径。',
      docUrl: 'https://platform.minimaxi.com/document',
      modelUrl: 'https://platform.minimaxi.com/document/Models'
    },
    {
      name: '火山方舟 / 豆包',
      shortName: '豆包',
      style: 'OpenAI 兼容',
      baseUrl: 'https://ark.cn-beijing.volces.com/api/v3',
      chatPath: '/chat/completions',
      envVar: '$ARK_API_KEY',
      sampleModel: 'doubao-seed-1-6',
      models: ['doubao-seed-1-6', 'doubao-seed-1-6-thinking', 'doubao-1-5-pro-32k', 'doubao-1-5-lite-32k', 'ep-xxxxxxxx'],
      note: '火山方舟可填模型 ID，也常填你创建的接入点 ID，例如 ep- 开头的 ID。',
      docUrl: 'https://www.volcengine.com/docs/82379/1298459',
      modelUrl: 'https://www.volcengine.com/product/doubao'
    },
    {
      name: '百度智能云千帆 / 文心',
      shortName: '千帆',
      style: 'OpenAI 兼容',
      baseUrl: 'https://qianfan.baidubce.com/v2',
      chatPath: '/chat/completions',
      envVar: '$QIANFAN_API_KEY',
      sampleModel: 'ernie-4.5-turbo-128k',
      models: ['ernie-4.5-turbo-128k', 'ernie-x1-turbo-32k', 'ernie-4.5-turbo-vl', 'deepseek-v3', 'deepseek-r1'],
      note: '千帆 v2 提供 OpenAI 兼容入口；不同模型可能需要先在控制台开通服务。',
      docUrl: 'https://cloud.baidu.com/doc/qianfan-api/s/3m7of64lb',
      modelUrl: 'https://cloud.baidu.com/doc/WENXINWORKSHOP/index.html'
    },
    {
      name: '腾讯云混元',
      shortName: '混元',
      style: 'OpenAI 兼容',
      baseUrl: 'https://api.hunyuan.cloud.tencent.com/v1',
      chatPath: '/chat/completions',
      envVar: '$HUNYUAN_API_KEY',
      sampleModel: 'hunyuan-turbo-latest',
      models: ['hunyuan-turbo-latest', 'hunyuan-t1-latest', 'hunyuan-large', 'hunyuan-standard', 'hunyuan-lite'],
      note: '混元兼容 OpenAI Chat Completions；调用前确认腾讯云控制台已开通对应模型。',
      docUrl: 'https://cloud.tencent.com/document/product/1729/111007',
      modelUrl: 'https://cloud.tencent.com/document/product/1729/97731'
    },
    {
      name: '硅基流动 / SiliconFlow',
      shortName: '硅基流动',
      style: 'OpenAI 兼容聚合',
      baseUrl: 'https://api.siliconflow.cn/v1',
      chatPath: '/chat/completions',
      envVar: '$SILICONFLOW_API_KEY',
      sampleModel: 'deepseek-ai/DeepSeek-V3.1',
      models: ['deepseek-ai/DeepSeek-V3.1', 'deepseek-ai/DeepSeek-R1', 'Qwen/Qwen3-Coder-480B-A35B-Instruct', 'zai-org/GLM-4.5', 'moonshotai/Kimi-K2-Instruct'],
      note: '这是聚合平台，模型名一般带组织前缀；适合统一调用多家国产开源/商业模型。',
      docUrl: 'https://docs.siliconflow.cn/cn/api-reference/chat-completions/chat-completions',
      modelUrl: 'https://siliconflow.cn/zh-cn/models'
    }
  ]

  function buildApiCurlExample(api) {
    return `curl ${api.baseUrl}${api.chatPath} \\
    -H "Authorization: Bearer ${api.envVar}" \\
    -H "Content-Type: application/json" \\
    -d '{
      "model": "${api.sampleModel}",
      "messages": [
        {
          "role": "user",
          "content": "请用三句话说明这个 API 的调用方式"
        }
      ]
    }'`
  }

  const selectedProviderMeta = computed(() => {
    return providerOptions.value.find((item) => item.value === aiConfig.provider) || providerOptions.value[0]
  })

  const taskResults = computed(() => currentTask.value?.results || [])
  const terminalTask = computed(() => ['completed', 'failed'].includes(currentTask.value?.status))
  const canPauseTask = computed(() => {
    return Boolean(currentTask.value && ['queued', 'processing'].includes(currentTask.value.status) && !currentTask.value.pause_requested)
  })
  const canResumeTask = computed(() => {
    return Boolean(currentTask.value && (currentTask.value.status === 'paused' || currentTask.value.pause_requested))
  })
  const progressPercent = computed(() => currentTask.value?.progress_percent || 0)
  const canTestAiConnection = computed(() => {
    return Boolean(
      !isTestingAi.value &&
      aiConfig.apiUrl.trim() &&
      aiConfig.model.trim() &&
      aiConfig.apiKey.trim()
    )
  })
  const modelFieldLabel = computed(() => aiConfig.apiStyle === 'azure-openai' ? '部署名称' : '模型')
  const modelFieldPlaceholder = computed(() => {
    return selectedProviderMeta.value?.modelPlaceholder || (aiConfig.apiStyle === 'azure-openai' ? 'your-deployment-name' : 'gpt-4o')
  })
  const apiUrlPlaceholder = computed(() => selectedProviderMeta.value?.apiUrlPlaceholder || 'https://api.openai.com/v1')
  const apiKeyPlaceholder = computed(() => {
    return selectedProviderMeta.value?.apiKeyPlaceholder || '请填写 API Key，否则任务会计为失败'
  })

  const processingCount = computed(() => {
    const task = currentTask.value
    if (!task) return 0
    return Math.max(0, task.total_files - task.processed_files - task.failed_files)
  })

  const estimatedProcessingTime = computed(() => calculateEstimatedProcessingTime(currentTask.value))

  const stats = computed(() => {
    const task = currentTask.value
    const failedTrend = task?.failed_files
      ? `${task.failed_files}/${task.total_files || task.failed_files} 个失败`
      : (task?.message || '暂无失败')
    const estimate = estimatedProcessingTime.value
    const estimateValue = task
      ? (estimate ? formatDuration(estimate.totalMs) : '正在计算中')
      : '--'
    const estimateTrend = task
      ? (estimate
          ? `${terminalTask.value && task.completed_at ? '实际' : '预计'} ${formatEstimatedCompletionTime(estimate.finishAt)} 完成`
          : '完成首个文件后更新')
      : '等待任务'
    return [
      { label: '文件总数', value: String(task?.total_files || selectedFiles.value.length || 0), trend: '当前任务', icon: Files, tone: 'blue' },
      { label: '任务总数', value: String(taskHistory.value.length), trend: task ? displayTaskName(task) : '等待创建', icon: ClipboardCheck, tone: 'green' },
      { label: '已完成', value: String(task?.processed_files || 0), trend: `${progressPercent.value}%`, icon: CheckCircle2, tone: 'purple' },
      { label: '处理中', value: String(processingCount.value), trend: statusText(task?.status), icon: Clock3, tone: 'amber' },
      { label: '预计处理时间', value: estimateValue, trend: estimateTrend, icon: BarChart3, tone: 'teal' },
      { label: '失败任务', value: String(task?.failed_files || 0), trend: failedTrend, icon: AlertCircle, tone: 'red' }
    ]
  })

  const allTrackedTasks = computed(() => {
    const tasks = new Map(taskHistory.value.map((task) => [task.task_id, task]))
    if (currentTask.value) {
      tasks.set(currentTask.value.task_id, currentTask.value)
    }
    return [...tasks.values()]
  })

  const taskNameIndex = computed(() => {
    const counters = {}
    const index = {}
    const tasks = [...allTrackedTasks.value]
      .filter(shouldCountTaskForName)
      .sort((a, b) => {
        const timeDiff = new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
        if (timeDiff) return timeDiff
        return String(a.task_id).localeCompare(String(b.task_id))
      })

    tasks.forEach((task) => {
      const label = taskRuleLabel(task)
      counters[label] = (counters[label] || 0) + 1
      index[task.task_id] = counters[label]
    })

    return index
  })

  const recentTasks = computed(() => {
    const tasks = [...taskHistory.value]
    if (currentTask.value && !tasks.some((task) => task.task_id === currentTask.value.task_id)) {
      tasks.unshift(currentTask.value)
    }
    const visible = selectedTaskTab.value === 'recent' ? tasks.slice(0, 5) : tasks
    return visible.map((task) => ({
      id: task.task_id,
      name: friendlyTaskName(task, taskNameIndex.value),
      originalName: task.task_id,
      files: task.total_files,
      rule: taskRuleLabel(task),
      status: statusText(task.status),
      time: new Date(task.created_at).toLocaleString(),
      tone: statusTone(task.status)
    }))
  })

  const processingItems = computed(() => {
    if (!currentTask.value) {
      return [
        { name: '等待新任务', current: 0, total: 1 },
        { name: '文件解析', current: 0, total: 1 },
        { name: '报告生成', current: 0, total: 1 }
      ]
    }
    return [
      {
        name: displayTaskName(currentTask.value),
        current: currentTask.value.processed_files + currentTask.value.failed_files,
        total: Math.max(1, currentTask.value.total_files)
      },
      {
        name: '处理成功文件',
        current: currentTask.value.processed_files,
        total: Math.max(1, currentTask.value.total_files)
      },
      {
        name: '失败文件',
        current: currentTask.value.failed_files,
        total: Math.max(1, currentTask.value.total_files)
      }
    ]
  })

  const resultStats = computed(() => {
    const task = currentTask.value
    const total = Math.max(1, task?.total_files || 0)
    const completed = task?.processed_files || 0
    const failed = task?.failed_files || 0
    const processing = processingCount.value
    const waiting = Math.max(0, total - completed - failed - processing)
    return [
      { label: '已完成', value: `${completed} (${Math.round(completed / total * 100)}%)`, color: '#17bf73' },
      { label: '处理中', value: `${processing} (${Math.round(processing / total * 100)}%)`, color: '#3f6df6' },
      { label: '失败', value: `${failed} (${Math.round(failed / total * 100)}%)`, color: '#f97316' },
      { label: '未开始', value: `${waiting} (${Math.round(waiting / total * 100)}%)`, color: '#94a3b8' }
    ]
  })

  function eventTime(event) {
    const timestamp = new Date(event?.created_at || '').getTime()
    return Number.isFinite(timestamp) ? timestamp : null
  }

  function normalizeEventPath(filePath) {
    return String(filePath || '').replace(/\\/g, '/')
  }

  function isFileStartEvent(event) {
    return Boolean(
      event?.file_path &&
      event.phase === 'execution' &&
      event.status === 'running' &&
      String(event.title || '').startsWith('开始处理第')
    )
  }

  function isFileFinishedEvent(event) {
    const title = String(event?.title || '')
    return Boolean(
      event?.file_path &&
      event.phase === 'execution' &&
      ['completed', 'failed'].includes(event.status) &&
      ['文件处理完成', '文件处理失败'].includes(title)
    )
  }

  function calculateEstimatedProcessingTime(task) {
    if (!task?.total_files) return null

    const events = Array.isArray(task.work_events) ? task.work_events : []
    const startsByPath = new Map()
    const durations = []
    let firstStartAt = null
    let latestFinishedAt = null

    events.forEach((event) => {
      const timestamp = eventTime(event)
      if (timestamp == null || !event?.file_path) return

      const filePath = normalizeEventPath(event.file_path)
      if (isFileStartEvent(event)) {
        startsByPath.set(filePath, timestamp)
        firstStartAt = firstStartAt == null ? timestamp : Math.min(firstStartAt, timestamp)
        return
      }

      if (!isFileFinishedEvent(event)) return

      latestFinishedAt = latestFinishedAt == null ? timestamp : Math.max(latestFinishedAt, timestamp)
      const startedAt = startsByPath.get(filePath)
      if (startedAt != null && timestamp >= startedAt) {
        durations.push(timestamp - startedAt)
      }
    })

    const finishedCount = (task.processed_files || 0) + (task.failed_files || 0)
    let averageMs = durations.length
      ? durations.reduce((sum, duration) => sum + duration, 0) / durations.length
      : null
    let estimateStartAt = firstStartAt

    if ((averageMs == null || averageMs <= 0) && latestFinishedAt != null && finishedCount > 0) {
      const createdAt = new Date(task.created_at || '').getTime()
      const fallbackStartAt = Number.isFinite(createdAt) ? createdAt : latestFinishedAt
      averageMs = Math.max(0, latestFinishedAt - fallbackStartAt) / finishedCount
      estimateStartAt = fallbackStartAt
    }

    if ((averageMs == null || averageMs <= 0) && task.completed_at && finishedCount > 0) {
      const createdAt = new Date(task.created_at || '').getTime()
      const completedAt = new Date(task.completed_at || '').getTime()
      if (Number.isFinite(createdAt) && Number.isFinite(completedAt) && completedAt >= createdAt) {
        averageMs = (completedAt - createdAt) / finishedCount
        estimateStartAt = createdAt
      }
    }

    if (averageMs == null || averageMs <= 0 || estimateStartAt == null) return null

    const totalMs = averageMs * task.total_files
    return {
      totalMs,
      finishAt: estimateStartAt + totalMs
    }
  }

  function formatDuration(milliseconds) {
    if (!Number.isFinite(milliseconds) || milliseconds <= 0) return '正在计算中'

    let remainingSeconds = Math.max(1, Math.round(milliseconds / 1000))
    const days = Math.floor(remainingSeconds / 86400)
    remainingSeconds %= 86400
    const hours = Math.floor(remainingSeconds / 3600)
    remainingSeconds %= 3600
    const minutes = Math.floor(remainingSeconds / 60)
    const seconds = remainingSeconds % 60
    const parts = []

    if (days) parts.push(`${days}天`)
    if (hours) parts.push(`${hours}小时`)
    if (minutes) parts.push(`${minutes}分钟`)
    if (!parts.length && seconds) parts.push(`${seconds}秒`)

    return `约 ${parts.slice(0, 2).join('') || '1秒'}`
  }

  function formatEstimatedCompletionTime(timestamp) {
    const date = new Date(timestamp)
    if (!Number.isFinite(date.getTime())) return '--'

    const now = new Date()
    const options = date.toDateString() === now.toDateString()
      ? { hour: '2-digit', minute: '2-digit' }
      : { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }
    return date.toLocaleString([], options)
  }

  const workEvents = computed(() => {
    const items = currentTask.value?.work_events || []
    return items.slice(-24)
  })
  const aiThinkingEvents = computed(() => {
    const records = preferDetailedThinkingEvents(workEvents.value.filter(isCompletedProcessRecord), currentTask.value)
    if (records.length) return records
    return buildResultProcessEvents(currentTask.value)
  })
  const aiExecutionEvents = computed(() => workEvents.value.filter((event) => !isCompletedProcessRecord(event)))

  const currentAiFile = computed(() => currentTask.value?.current_file || '')
  const pendingFileCount = computed(() => {
    const task = currentTask.value
    if (!task) return 0
    return Math.max(0, (task.total_files || 0) - (task.processed_files || 0) - (task.failed_files || 0))
  })
  const aiWorkFocus = computed(() => {
    const task = currentTask.value
    if (!task) {
      return {
        tone: 'idle',
        label: '等待任务',
        detail: '提交任务后会显示当前正在处理的份数。'
      }
    }

    const total = task.total_files || task.results?.length || 0
    const finished = (task.processed_files || 0) + (task.failed_files || 0)
    const currentFile = task.current_file

    if (!total) {
      return {
        tone: 'idle',
        label: '等待文件',
        detail: task.message || statusText(task.status)
      }
    }

    if (currentFile) {
      const currentIndex = task.results?.findIndex((item) => item.relative_path === currentFile) ?? -1
      const currentNumber = currentIndex >= 0 ? currentIndex + 1 : Math.min(finished + 1, total)
      return {
        tone: task.pause_requested || task.status === 'paused' ? 'paused' : 'running',
        label: task.pause_requested || task.status === 'paused'
          ? `已请求暂停，第 ${currentNumber} 份 / 共 ${total} 份`
          : `正在处理第 ${currentNumber} 份 / 共 ${total} 份`,
        detail: currentFile
      }
    }

    if (task.status === 'paused' || task.pause_requested) {
      return {
        tone: 'paused',
        label: `已暂停，已处理 ${finished} 份 / 共 ${total} 份`,
        detail: task.message || '点击继续处理后会从暂停点接着执行。'
      }
    }

    if (['completed', 'failed'].includes(task.status)) {
      return {
        tone: task.failed_files ? 'failed' : 'completed',
        label: `已处理 ${finished} 份 / 共 ${total} 份`,
        detail: task.message || statusText(task.status)
      }
    }

    return {
      tone: 'queued',
      label: `准备处理第 ${Math.min(finished + 1, total)} 份 / 共 ${total} 份`,
      detail: task.message || statusText(task.status)
    }
  })

  watch(
    () => aiConfig.provider,
    (provider) => {
      applyProviderDefaults(provider)
    }
  )

  watch(
    () => [
      aiConfig.provider,
      aiConfig.apiUrl,
      aiConfig.apiKey,
      aiConfig.model,
      aiConfig.apiStyle,
      aiConfig.apiVersion,
      aiConfig.extraHeadersText
    ].join('||'),
    () => {
      aiTestResult.value = null
    }
  )

  function operationLabel(value) {
    return operationOptions.value.find((item) => item.value === value)?.label || '自定义操作'
  }

  function normalizeOperationOption(item) {
    return operationOption(item?.value || 'custom', item?.label || undefined)
  }

  function mergeOperationOptions(remoteOptions) {
    const normalizedRemote = remoteOptions.map(normalizeOperationOption)
    const remoteByValue = new Map(normalizedRemote.map((item) => [item.value, item]))
    const defaultByValue = new Set(DEFAULT_OPERATION_OPTIONS.map((item) => item.value))
    const merged = DEFAULT_OPERATION_OPTIONS.map((item) => remoteByValue.get(item.value) || item)
    const remoteOnly = normalizedRemote.filter((item) => !defaultByValue.has(item.value))
    return [...merged, ...remoteOnly]
  }

  function selectOperation(value) {
    operation.value = value
    operationMenuOpen.value = false
  }

  function statusText(status) {
    return {
      queued: '已排队',
      processing: '处理中',
      paused: '已暂停',
      completed: '已完成',
      failed: '失败'
    }[status] || '未开始'
  }

  function statusTone(status) {
    return {
      queued: 'processing',
      processing: 'processing',
      paused: 'paused',
      completed: 'success',
      failed: 'danger'
    }[status] || 'processing'
  }

  function taskRuleLabel(task) {
    return task?.operation_label || operationLabel(task?.operation)
  }

  function operationDisplayMeta(value) {
    return OPERATION_DISPLAY_META[value] || OPERATION_DISPLAY_META.custom
  }

  function taskOperationValue(task = currentTask.value) {
    return task?.operation || operation.value
  }

  function resultScoreHeader(task = currentTask.value) {
    return operationDisplayMeta(taskOperationValue(task)).scoreLabel
  }

  function resultSummaryHeader(task = currentTask.value) {
    return operationDisplayMeta(taskOperationValue(task)).resultLabel
  }

  function resultDisplayText(item, task = currentTask.value) {
    const meta = operationDisplayMeta(taskOperationValue(task))
    if (item?.error) return item.error
    if (taskOperationValue(task) === 'code_review') {
      return item?.comment || item?.operation_result || meta.resultFallback
    }
    return item?.operation_result || item?.comment || meta.resultFallback
  }

  function aiProcessPlaceholder(task = currentTask.value) {
    return operationDisplayMeta(taskOperationValue(task)).processPlaceholder
  }

  function displayTaskName(task) {
    return task ? friendlyTaskName(task, taskNameIndex.value) : '等待创建'
  }

  function shouldCountTaskForName(task) {
    return task?.status !== 'completed' || Boolean(task?.completed_at)
  }

  function friendlyTaskName(task, index) {
    const label = taskRuleLabel(task)
    return `${label}-${index[task.task_id] || '历史'}`
  }

  function eventPhaseLabel(phase) {
    return {
      thinking: '处理记录',
      execution: '执行过程',
      system: '系统状态'
    }[phase] || '执行过程'
  }

  function isThinkingEvent(event) {
    const title = String(event?.title || '')
    return event?.phase === 'thinking' || title.includes('处理记录') || title.includes('处理过程') || title.includes('复盘')
  }

  function isCompletedProcessRecord(event) {
    if (!isThinkingEvent(event)) return false

    const detail = sanitizeProcessText(event?.detail || '')
    if (isPreAiPreparationDetail(detail)) return false

    return detail.includes('评分结果')
      || detail.includes('给分依据')
      || detail.includes('扣分原因')
      || detail.includes('分析完成度')
      || detail.includes('分析依据')
      || detail.includes('主要发现')
      || detail.includes('提取完整度')
      || detail.includes('提取依据')
      || detail.includes('格式规范度')
      || detail.includes('检查依据')
      || detail.includes('异常项')
      || detail.includes('分类置信度')
      || detail.includes('分类依据')
      || detail.includes('标签结果')
      || detail.includes('文件改动')
      || detail.includes('输出说明')
      || detail.includes('如何做出评分')
      || detail.includes('输出记录')
  }

  function isDetailedThinkingEvent(event) {
    const title = String(event?.title || '')
    const detail = sanitizeProcessText(event?.detail || '')
    const looksLikeExecutionSummary = detail.includes('提取分数、评语、操作结果和可下载内容')
      && detail.includes('写入文件级结果')

    if (looksLikeExecutionSummary || isPreAiPreparationDetail(detail)) {
      return false
    }

    return title.includes('详细处理过程')
      || /(?:^|\n)\d+\.\s/.test(detail)
      || detail.includes('判分依据')
      || detail.includes('给分依据')
      || detail.includes('扣分原因')
      || detail.includes('分析依据')
      || detail.includes('提取依据')
      || detail.includes('检查依据')
      || detail.includes('分类依据')
      || detail.includes('主要发现')
      || detail.includes('异常项')
      || detail.includes('标签结果')
      || detail.includes('文件改动')
      || detail.includes('输出说明')
      || detail.includes('主要证据')
      || (detail.length >= 180 && (detail.includes('识别') || detail.includes('检查') || detail.includes('结论')))
  }

  function preferDetailedThinkingEvents(events, task) {
    const order = []
    const preferredByKey = new Map()

    for (const event of events) {
      const key = event.file_path || event.id
      const current = preferredByKey.get(key)

      if (!current) {
        order.push(key)
        preferredByKey.set(key, event)
        continue
      }

      const currentDetailed = isDetailedThinkingEvent(current)
      const nextDetailed = isDetailedThinkingEvent(event)

      if (nextDetailed && !currentDetailed) {
        preferredByKey.set(key, event)
        continue
      }

      if (currentDetailed === nextDetailed) {
        preferredByKey.set(key, event)
      }
    }

    return order
      .map((key) => preferredByKey.get(key))
      .filter(Boolean)
      .map((event) => normalizeThinkingEvent(event, task))
  }

  function normalizeThinkingEvent(event, task) {
    if (!event?.file_path || isDetailedThinkingEvent(event)) {
      const detail = sanitizeProcessText(event?.detail || '')
      return {
        ...event,
        detail: operationSpecificProcessDetail(detail, task)
      }
    }

    return {
      ...event,
      title: 'AI 真实处理过程',
      detail: buildThinkingSummary(event.file_path, task)
    }
  }

  function displayThinkingTitle() {
    return 'AI 真实处理过程'
  }

  function displayThinkingDetail(event, task) {
    const detail = sanitizeProcessText(event?.detail || '').trim()
    if (isDetailedThinkingEvent(event) && detail) {
      return operationSpecificProcessDetail(detail, task)
    }
    if (event?.file_path) {
      return buildThinkingSummary(event.file_path, task)
    }
    return detail || 'AI 已完成该文件的处理，但暂未返回可展示的处理复盘记录。'
  }

  function operationSpecificProcessDetail(detail, task) {
    const operationValue = taskOperationValue(task)
    if (operationValue === 'code_review' || !looksLikeLegacyCodeReviewDetail(detail)) {
      return detail
    }

    const replacements = LEGACY_PROCESS_REPLACEMENTS[operationValue] || LEGACY_PROCESS_REPLACEMENTS.custom
    return replacements.reduce((text, [from, to]) => text.replaceAll(from, to), detail)
  }

  function looksLikeLegacyCodeReviewDetail(detail) {
    const text = String(detail || '')
    return text.includes('给分依据')
      || text.includes('扣分原因')
      || text.includes('文件改动')
      || text.includes('批改复盘')
      || text.includes('批改结果')
  }

  function displayEventDetail(event) {
    return sanitizeProcessText(event?.detail || '')
  }

  function splitFilePath(path) {
    const normalized = String(path || '').replace(/\\/g, '/')
    const parts = normalized.split('/').filter(Boolean)
    if (!parts.length) {
      return { name: '-', parent: '' }
    }
    return {
      name: parts.at(-1),
      parent: parts.slice(0, -1).join('/')
    }
  }

  function buildFallbackThinkingEvents(events, task) {
    const startEvents = events.filter((event) => event.file_path && event.title?.startsWith('开始处理第'))
    const sourceEvents = startEvents.length
      ? startEvents
      : (task?.current_file
        ? [{
            id: `current-${task.current_file}`,
            file_path: task.current_file,
            created_at: new Date().toISOString()
          }]
        : [])

    return sourceEvents.slice(-12).map((event) => ({
      id: `thinking-${event.id}`,
      title: 'AI 真实处理过程',
      detail: buildThinkingSummary(event.file_path, task),
      status: 'info',
      phase: 'thinking',
      file_path: event.file_path,
      created_at: event.created_at
    }))
  }

  function buildResultProcessEvents(task) {
    const completedResults = (task?.results || []).filter((item) => item.status === 'completed')
    return completedResults.slice(-12).map((item) => ({
      id: `result-process-${item.id}`,
      title: 'AI 真实处理过程',
      detail: buildResultProcessDetail(item, task),
      status: 'info',
      phase: 'thinking',
      file_path: item.relative_path,
      created_at: task?.completed_at || task?.updated_at || new Date().toISOString()
    }))
  }

  function buildResultProcessDetail(item, task) {
    const scoreText = item.score ?? '未给出'
    const operationValue = taskOperationValue(task)
    const meta = operationDisplayMeta(operationValue)
    const resultText = resultDisplayText(item, task)
    const basis = item.comment || item.operation_result || item.error || `该文件已完成处理，但历史记录里没有保留更详细的${meta.basisLabel}。`
    const issueText = item.score === 100
      ? defaultNoIssueText(operationValue)
      : (item.comment || item.error || `历史记录里没有保留单独的${meta.issueLabel}，请以处理结果和输出文件为准。`)
    const output = item.output_path || '未生成输出文件'

    if (operationValue !== 'code_review') {
      const profile = RESULT_PROCESS_PROFILES[operationValue] || RESULT_PROCESS_PROFILES.custom
      return [
        `1. 文件识别: 当前处理对象为 ${item.relative_path}，按「${taskRuleLabel(task)}」任务处理。`,
        `2. ${profile.scopeLabel}: 已读取文件内容，并按当前操作类型整理可展示的处理结论。`,
        `3. ${meta.scoreLineLabel}: AI 给出的${profile.valueName}为 ${scoreText}。`,
        `4. ${meta.basisLabel}: ${basis}`,
        `5. ${profile.resultLabel}: ${resultText}`,
        `6. ${profile.issueLabel}: ${issueText}`,
        `7. ${profile.outputLabel}: 已生成处理后的输出文件 ${output}，具体内容以输出文件为准。`,
        `8. 输出记录: 结果已同步到文件处理结果和下载内容。`
      ].join('\n')
    }

    return [
      `1. 文件识别: 当前处理对象为 ${item.relative_path}，按「${taskRuleLabel(task)}」任务处理。`,
      `2. ${meta.scoreLineLabel}: AI 给出的结果值为 ${scoreText}。`,
      `3. ${meta.basisLabel}: ${basis}`,
      `4. ${meta.issueLabel}: ${issueText}`,
      `5. ${meta.processRecordLabel}: ${resultText}`,
      `6. ${meta.outputLabel}: 已生成处理后的输出文件 ${output}，具体内容以输出文件为准。`,
      `7. 输出记录: 结果已同步到文件处理结果和下载内容。`
    ].join('\n')
  }

  function defaultNoIssueText(operationValue) {
    return {
      code_review: '未发现明显扣分点。',
      text_analysis: '未发现明显文本分析遗漏。',
      content_extraction: '未发现明显遗漏风险。',
      format_check: '未发现明显格式异常。',
      category_tagging: '未发现明显不确定因素。',
      custom: '未发现明显注意事项。'
    }[operationValue] || '未发现明显问题。'
  }

  function sanitizeProcessText(value) {
    return stripUploadedRuleSections(String(value || '')).trim()
  }

  function stripUploadedRuleSections(value) {
    const text = String(value || '')
    const markerIndex = text.indexOf('[上传的批处理逻辑文件')
    if (markerIndex < 0) return text
    const kept = text.slice(0, markerIndex).trimEnd()
    return kept
      ? `${kept}\n\n[已读取上传的批处理逻辑文件，过程面板不展示文件全文。]`
      : '[已读取上传的批处理逻辑文件，过程面板不展示文件全文。]'
  }

  function isPreAiPreparationDetail(value) {
    const text = String(value || '')
    return text.includes('下一步会把')
      || text.includes('将基于可直接读取的文本内容处理')
      || text.includes('先理解文本结构与主要内容，再输出摘要、关键发现和分析结论')
  }

  function buildThinkingSummary(filePath, task) {
    const operationValue = task?.operation || operation.value
    const rule = task?.operation_label || operationLabel(operationValue)
    const file = splitFilePath(filePath)
    const focus = {
      text_analysis: '先梳理文本结构、主题和关键内容，再形成摘要、主要发现和分析结论。',
      content_extraction: '先定位文本中的实体、事实、数字和关键结论，再提取成清晰结果。',
      code_review: '先理解代码文件职责和上下文，再检查正确性、关键逻辑、可读性与潜在问题。',
      format_check: '先核对格式规范、字段完整性和异常内容，再输出格式检查结论。',
      category_tagging: '先判断文本主题、类型和关键特征，再给出分类与标签。',
      custom: '先按自定义批处理逻辑识别目标和处理要求，再组织结构化输出。'
    }[operationValue] || '先判断文件类型和处理目标，再按当前规则组织输出结果。'
    const checkpoints = {
      text_analysis: '重点核对主题覆盖、信息完整度、关键观点和分析依据。',
      content_extraction: '重点核对关键信息是否完整、字段是否准确，以及是否遗漏重要事实。',
      code_review: '重点核对实现是否符合题意、是否存在 bug、是否遗漏边界情况和扣分点。',
      format_check: '重点核对字段格式、空值异常、命名一致性和明显脏数据。',
      category_tagging: '重点核对分类依据是否清晰、标签是否贴合内容，以及结果是否便于筛选。',
      custom: '重点核对自定义规则是否命中、证据是否充分，以及输出是否符合要求。'
    }[operationValue] || '重点核对当前规则命中情况、主要证据和最终输出要求。'
    const meta = operationDisplayMeta(operationValue)

    return [
      `1. 文件识别：当前处理文件是「${file.name}」，按「${rule}」规则进入 AI 处理。`,
      `2. 处理目标：${focus}`,
      `3. 检查重点：${checkpoints}`,
      `4. 处理记录：AI 完成后，会在这里复盘${meta.basisLabel}、${meta.issueLabel}、${meta.processRecordLabel}和${meta.outputLabel}；不展示模型内部隐藏推理。`
    ].join('\n')
  }

  function outputDisplayName(item) {
    return splitFilePath(item?.output_path).name
  }

  function outputDisplayParent(item) {
    return splitFilePath(item?.output_path).parent
  }

  function normalizeHeaderMap(value) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      return {}
    }
    return Object.entries(value).reduce((result, [key, item]) => {
      const normalizedKey = String(key).trim()
      const normalizedValue = item == null ? '' : String(item).trim()
      if (normalizedKey && normalizedValue) {
        result[normalizedKey] = normalizedValue
      }
      return result
    }, {})
  }

  function normalizeProviderOption(option) {
    return {
      value: option?.value || CUSTOM_PROVIDER_VALUE,
      label: option?.label || option?.value || '自定义配置',
      apiUrl: option?.api_url || option?.apiUrl || '',
      apiStyle: option?.api_style || option?.apiStyle || 'openai',
      apiVersion: option?.api_version || option?.apiVersion || '',
      model: option?.model || '',
      description: option?.description || '',
      apiUrlPlaceholder: option?.api_url_placeholder || option?.apiUrlPlaceholder || 'https://api.openai.com/v1',
      modelPlaceholder: option?.model_placeholder || option?.modelPlaceholder || 'gpt-4o',
      apiKeyPlaceholder: option?.api_key_placeholder || option?.apiKeyPlaceholder || 'sk-...',
      extraHeaders: normalizeHeaderMap(option?.extra_headers || option?.extraHeaders || {})
    }
  }

  function mergeProviderOptions(remoteOptions) {
    const normalizedRemote = remoteOptions.map(normalizeProviderOption)
    const remoteByValue = new Map(normalizedRemote.map((item) => [item.value, item]))
    const defaultByValue = new Set(DEFAULT_PROVIDER_OPTIONS.map((item) => item.value))
    const merged = DEFAULT_PROVIDER_OPTIONS.map((item) => remoteByValue.get(item.value) || item)
    const remoteOnly = normalizedRemote.filter((item) => !defaultByValue.has(item.value))
    return [...merged, ...remoteOnly]
  }

  function applyProviderDefaults(providerValue) {
    const selected = providerOptions.value.find((item) => item.value === providerValue)
    if (!selected || providerValue === CUSTOM_PROVIDER_VALUE) return
    aiConfig.apiUrl = selected.apiUrl
    aiConfig.model = selected.model
    aiConfig.apiStyle = selected.apiStyle
    aiConfig.apiVersion = selected.apiVersion || ''
    aiConfig.extraHeadersText = Object.keys(selected.extraHeaders).length
      ? JSON.stringify(selected.extraHeaders, null, 2)
      : ''
  }

  function parseExtraHeadersText() {
    const raw = aiConfig.extraHeadersText.trim()
    if (!raw) return {}

    const parsed = JSON.parse(raw)
    if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') {
      throw new Error('自定义请求头必须是 JSON 对象')
    }
    return normalizeHeaderMap(parsed)
  }

  function humanizeError(error, fallback = '请求失败') {
    if (error instanceof Error && error.message) return error.message
    if (typeof error === 'string' && error.trim()) return error
    return fallback
  }

  function selectUploadType(type) {
    selectedUploadType.value = uploadTypes.some((item) => item.key === type) ? type : 'multiple'
  }

  function triggerUpload(type = selectedUploadType.value) {
    selectUploadType(type)
    if (!fileInput.value) return
    const fileMode = selectedUploadType.value === 'folder' ? 'multiple' : selectedUploadType.value
    fileInput.value.multiple = fileMode !== 'single'
    fileInput.value.accept = fileMode === 'zip' ? '.zip,application/zip,application/x-zip-compressed' : ''
    fileInput.value.click()
  }

  async function triggerFolderUpload() {
    selectUploadType('folder')
    if (typeof window !== 'undefined' && typeof window.showDirectoryPicker === 'function') {
      try {
        const directoryHandle = await window.showDirectoryPicker({ mode: 'read' })
        const files = await readDirectoryHandleFiles(directoryHandle)
        appendSelectedFiles(files)
        return
      } catch (error) {
        if (error?.name === 'AbortError') return
        errorMessage.value = humanizeError(error, '读取文件夹失败，请重试或改用拖拽上传。')
        return
      }
    }
    folderInput.value?.click()
  }

  async function readDirectoryHandleFiles(directoryHandle) {
    const rootName = directoryHandle.name || 'folder'
    const files = []

    async function walk(handle, parentPath) {
      for await (const [name, child] of handle.entries()) {
        const relativePath = parentPath ? `${parentPath}/${name}` : name
        if (child.kind === 'file') {
          const file = await child.getFile()
          files.push({
            file,
            path: `${rootName}/${relativePath}`,
            size: file.size
          })
        } else if (child.kind === 'directory') {
          await walk(child, relativePath)
        }
      }
    }

    await walk(directoryHandle, '')
    return files
  }

  function appendSelectedFiles(incoming) {
    const normalized = incoming.filter((item) => item?.file)
    if (!normalized.length) return
    const existing = new Set(selectedFiles.value.map((item) => `${item.path}:${item.size}`))
    selectedFiles.value = [
      ...selectedFiles.value,
      ...normalized.filter((item) => !existing.has(`${item.path}:${item.size}`))
    ]
  }

  function addFiles(fileList) {
    const incoming = Array.from(fileList).map((file) => ({
      file,
      path: file.webkitRelativePath || file.name,
      size: file.size
    }))
    appendSelectedFiles(incoming)
  }

  function handleFileChange(event) {
    addFiles(event.target.files || [])
    event.target.value = ''
  }

  function removeFile(index) {
    selectedFiles.value.splice(index, 1)
  }

  function clearFiles() {
    selectedFiles.value = []
  }

  function triggerRuleFileUpload() {
    ruleFileInput.value?.click()
  }

  function addRuleFiles(fileList) {
    const incoming = Array.from(fileList || []).filter(Boolean)
    if (!incoming.length) return

    const existing = new Set(ruleFiles.value.map((file) => `${file.name}:${file.size}:${file.lastModified}`))
    ruleFiles.value = [
      ...ruleFiles.value,
      ...incoming.filter((file) => !existing.has(`${file.name}:${file.size}:${file.lastModified}`))
    ]
  }

  function handleRuleFileChange(event) {
    addRuleFiles(event.target.files)
    event.target.value = ''
  }

  function handleRuleFileDrop(event) {
    event.preventDefault()
    addRuleFiles(event.dataTransfer.files)
  }

  function removeRuleFile(index) {
    ruleFiles.value.splice(index, 1)
  }

  function clearRuleFiles() {
    ruleFiles.value = []
  }

  function formatFileSize(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return '0 B'
    const units = ['B', 'KB', 'MB', 'GB']
    const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
    const value = bytes / (1024 ** index)
    return `${value.toFixed(index === 0 ? 0 : 1)} ${units[index]}`
  }

  async function handleDrop(event) {
    event.preventDefault()
    const items = Array.from(event.dataTransfer.items || [])
    const entries = items.map((item) => item.webkitGetAsEntry?.()).filter(Boolean)
    if (!entries.length) {
      addFiles(event.dataTransfer.files || [])
      return
    }
    const files = []
    for (const entry of entries) {
      files.push(...await readEntry(entry))
    }
    selectedFiles.value = [...selectedFiles.value, ...files]
  }

  function readEntry(entry, basePath = '') {
    return new Promise((resolve) => {
      if (entry.isFile) {
        entry.file((file) => {
          resolve([{ file, path: `${basePath}${file.name}`, size: file.size }])
        })
        return
      }
      if (entry.isDirectory) {
        const reader = entry.createReader()
        readDirectoryEntries(reader).then(async (entries) => {
          const nested = []
          for (const child of entries) {
            nested.push(...await readEntry(child, `${basePath}${entry.name}/`))
          }
          resolve(nested)
        })
        return
      }
      resolve([])
    })
  }

  function readDirectoryEntries(reader) {
    return new Promise((resolve) => {
      const entries = []
      const readBatch = () => {
        reader.readEntries((batch) => {
          if (!batch.length) {
            resolve(entries)
            return
          }
          entries.push(...batch)
          readBatch()
        })
      }
      readBatch()
    })
  }

  async function testAiConnection() {
    errorMessage.value = ''
    aiTestResult.value = null

    let extraHeaders = {}
    try {
      extraHeaders = parseExtraHeadersText()
    } catch (error) {
      aiTestResult.value = {
        ok: false,
        message: humanizeError(error, '自定义请求头解析失败')
      }
      return
    }

    if (!aiConfig.apiKey.trim()) {
      aiTestResult.value = { ok: false, message: '请先填写 API Key。' }
      return
    }
    if (!aiConfig.apiUrl.trim()) {
      aiTestResult.value = { ok: false, message: '请先填写 API URL。' }
      return
    }
    if (!aiConfig.model.trim()) {
      aiTestResult.value = {
        ok: false,
        message: aiConfig.apiStyle === 'azure-openai' ? '请先填写部署名称。' : '请先填写模型名称。'
      }
      return
    }

    isTestingAi.value = true
    try {
      const response = await fetch(`${API_BASE}/api/ai/test`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: aiConfig.provider,
          api_url: aiConfig.apiUrl.trim(),
          api_key: aiConfig.apiKey,
          model: aiConfig.model.trim(),
          api_style: aiConfig.apiStyle,
          api_version: aiConfig.apiVersion.trim() || null,
          extra_headers: extraHeaders
        })
      })

      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload.detail || `AI 连通性测试失败: ${response.status}`)
      }
      aiTestResult.value = {
        ok: true,
        ...payload
      }
    } catch (error) {
      aiTestResult.value = {
        ok: false,
        message: humanizeError(error, 'AI 连通性测试失败')
      }
    } finally {
      isTestingAi.value = false
    }
  }

  async function submitTask() {
    errorMessage.value = ''
    if (!selectedFiles.value.length) {
      errorMessage.value = '请先选择要处理的文件、ZIP 或文件夹。'
      return
    }

    let extraHeaders = {}

    try {
      extraHeaders = parseExtraHeadersText()
    } catch (error) {
      errorMessage.value = humanizeError(error, '自定义请求头解析失败')
      return
    }

    isSubmitting.value = true
    try {
      const form = new FormData()
      selectedFiles.value.forEach((item) => {
        form.append('files', item.file, item.path)
      })
      form.append('relative_paths', JSON.stringify(selectedFiles.value.map((item) => item.path)))
      form.append('operation', operation.value)
      form.append('custom_instruction', customInstruction.value)
      ruleFiles.value.forEach((file) => {
        form.append('rule_files', file, file.name)
      })
      if (ruleFiles.value.length) {
        form.append('rule_file', ruleFiles.value[0], ruleFiles.value[0].name)
      }
      form.append('scoring_standard', '{}')
      form.append('ai_provider', aiConfig.provider)
      form.append('api_url', aiConfig.apiUrl.trim())
      form.append('api_key', aiConfig.apiKey)
      form.append('model', aiConfig.model.trim())
      form.append('api_style', aiConfig.apiStyle)
      form.append('api_version', aiConfig.apiVersion.trim())
      form.append('extra_headers', JSON.stringify(extraHeaders))

      const response = await fetch(`${API_BASE}/api/tasks`, {
        method: 'POST',
        body: form
      })
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}))
        throw new Error(detail.detail || `创建任务失败: ${response.status}`)
      }
      const data = await response.json()
      await loadTask(data.task_id)
      await loadTaskHistory()
      startPolling(data.task_id)
    } catch (error) {
      errorMessage.value = humanizeError(error, '创建任务失败')
    } finally {
      isSubmitting.value = false
    }
  }

  async function loadTask(taskId) {
    openTaskMenuId.value = ''
    const response = await fetch(`${API_BASE}/api/tasks/${taskId}`)
    if (!response.ok) {
      throw new Error(`读取任务失败: ${response.status}`)
    }
    currentTask.value = await response.json()
  }

  async function loadTaskHistory() {
    openTaskMenuId.value = ''
    isLoadingTasks.value = true
    try {
      const response = await fetch(`${API_BASE}/api/tasks?limit=50`)
      if (!response.ok) {
        throw new Error(`读取任务列表失败: ${response.status}`)
      }
      const data = await response.json()
      taskHistory.value = data.items || []
    } catch (error) {
      errorMessage.value = humanizeError(error, '读取任务列表失败')
    } finally {
      isLoadingTasks.value = false
    }
  }

  function toggleTaskMenu(taskId) {
    openTaskMenuId.value = openTaskMenuId.value === taskId ? '' : taskId
  }

  function closeTaskMenu() {
    openTaskMenuId.value = ''
    operationMenuOpen.value = false
  }

  async function viewTaskDetails(taskId) {
    if (!taskId) return
    try {
      await loadTask(taskId)
      scrollToSection('ai-work')
    } catch (error) {
      errorMessage.value = humanizeError(error, '查看任务详情失败')
    }
  }

  async function deleteTask(task) {
    if (!task?.id || isDeletingTask.value) return
    const confirmed = window.confirm(`确定删除「${task.name}」吗？这会移除该任务记录、输出文件和报告。`)
    if (!confirmed) return

    openTaskMenuId.value = ''
    isDeletingTask.value = true
    errorMessage.value = ''
    try {
      const response = await fetch(`${API_BASE}/api/tasks/${task.id}`, {
        method: 'DELETE'
      })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload.detail || `删除任务失败: ${response.status}`)
      }
      if (currentTask.value?.task_id === task.id) {
        currentTask.value = null
        if (pollTimer.value) {
          clearInterval(pollTimer.value)
          pollTimer.value = null
        }
      }
      await loadTaskHistory()
    } catch (error) {
      errorMessage.value = humanizeError(error, '删除任务失败')
    } finally {
      isDeletingTask.value = false
    }
  }

  async function togglePauseTask(action) {
    if (!currentTask.value || isTogglingPause.value) return
    errorMessage.value = ''
    isTogglingPause.value = true
    try {
      const response = await fetch(`${API_BASE}/api/tasks/${currentTask.value.task_id}/${action}`, {
        method: 'POST'
      })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload.detail || `${action === 'pause' ? '暂停' : '继续'}任务失败: ${response.status}`)
      }
      currentTask.value = payload
      await loadTaskHistory()
      if (action === 'resume') {
        startPolling(currentTask.value.task_id)
      }
    } catch (error) {
      errorMessage.value = humanizeError(error, action === 'pause' ? '暂停任务失败' : '继续任务失败')
    } finally {
      isTogglingPause.value = false
    }
  }

  async function loadAppConfig() {
    try {
      const response = await fetch(`${API_BASE}/api/config`)
      if (!response.ok) {
        throw new Error(`读取系统配置失败: ${response.status}`)
      }
      const data = await response.json()

      if (Array.isArray(data.providers) && data.providers.length) {
        providerOptions.value = mergeProviderOptions(data.providers)
      }
      if (Array.isArray(data.operations) && data.operations.length) {
        operationOptions.value = mergeOperationOptions(data.operations)
      }
      if (Array.isArray(data.api_styles) && data.api_styles.length) {
        aiStyleOptions.value = data.api_styles.map((item) => ({
          value: item.value,
          label: item.label
        }))
      }
      if (data.default_ai && typeof data.default_ai === 'object') {
        aiConfig.provider = data.default_ai.provider || aiConfig.provider
        aiConfig.apiUrl = data.default_ai.api_url || data.default_ai.apiUrl || aiConfig.apiUrl
        aiConfig.model = data.default_ai.model || aiConfig.model
        aiConfig.apiStyle = data.default_ai.api_style || data.default_ai.apiStyle || aiConfig.apiStyle
        aiConfig.apiVersion = data.default_ai.api_version || data.default_ai.apiVersion || ''
        aiConfig.extraHeadersText = Object.keys(normalizeHeaderMap(data.default_ai.extra_headers || data.default_ai.extraHeaders || {})).length
          ? JSON.stringify(normalizeHeaderMap(data.default_ai.extra_headers || data.default_ai.extraHeaders || {}), null, 2)
          : ''
      }
      applyProviderDefaults(aiConfig.provider)
    } catch (error) {
      errorMessage.value = humanizeError(error, '读取系统配置失败')
    }
  }

  function startPolling(taskId) {
    if (pollTimer.value) clearInterval(pollTimer.value)
    pollTimer.value = setInterval(async () => {
      try {
        await loadTask(taskId)
        await loadTaskHistory()
        if (terminalTask.value) {
          clearInterval(pollTimer.value)
          pollTimer.value = null
        }
      } catch (error) {
        errorMessage.value = humanizeError(error, '任务轮询失败')
      }
    }, 1500)
  }

  function downloadUrl(type) {
    if (!currentTask.value) return '#'
    if (type === 'zip') return `${API_BASE}/api/tasks/${currentTask.value.task_id}/download`
    return `${API_BASE}/api/tasks/${currentTask.value.task_id}/report/${type}`
  }

  function outputUrl(item) {
    if (!currentTask.value || !item?.id || !item?.output_path) return '#'
    return `${API_BASE}/api/tasks/${currentTask.value.task_id}/files/${item.id}/download`
  }

  function buildCurrentTaskConfigPayload() {
    let extraHeaders = {}
    try {
      extraHeaders = parseExtraHeadersText()
    } catch (error) {
      throw new Error(humanizeError(error, '自定义请求头解析失败'))
    }

    return {
      operation: operation.value,
      custom_instruction: customInstruction.value,
      scoring_standard: {},
      ai: {
        provider: aiConfig.provider,
        api_url: aiConfig.apiUrl.trim(),
        api_key: aiConfig.apiKey,
        model: aiConfig.model.trim(),
        api_style: aiConfig.apiStyle,
        api_version: aiConfig.apiVersion.trim() || null,
        extra_headers: extraHeaders
      }
    }
  }

  function isResultActionPending(fileId) {
    return Boolean(resultActionState[fileId])
  }

  function taskIsBusy() {
    return Boolean(
      currentTask.value &&
      (['processing', 'paused'].includes(currentTask.value.status) || currentTask.value.pause_requested)
    )
  }

  function resultHasExistingWork(item) {
    return Boolean(item?.status !== 'queued' || item?.score != null || item?.output_path || item?.error || item?.comment)
  }

  function canModifyResultItem(item) {
    return Boolean(
      currentTask.value &&
      item?.id &&
      !taskIsBusy() &&
      item.status !== 'processing'
    )
  }

  function canReprocessResultItem(item) {
    return Boolean(
      currentTask.value &&
      item?.id &&
      resultHasExistingWork(item) &&
      !item.reprocess_requested &&
      !isResultActionPending(item.id) &&
      aiConfig.apiKey.trim() &&
      aiConfig.apiUrl.trim() &&
      aiConfig.model.trim()
    )
  }

  function canClearResultItem(item) {
    return Boolean(canModifyResultItem(item))
  }

  function reprocessButtonText(item) {
    if (isResultActionPending(item?.id)) return '提交中'
    if (item?.reprocess_requested) return '等待重处理'
    if (taskIsBusy() && resultHasExistingWork(item)) return '完成后重处理'
    return '重新处理'
  }

  async function reprocessResult(item) {
    if (!currentTask.value || !item?.id || isResultActionPending(item.id)) return

    let taskConfig
    try {
      taskConfig = buildCurrentTaskConfigPayload()
    } catch (error) {
      errorMessage.value = humanizeError(error, '重新处理前的配置校验失败')
      return
    }

    resultActionState[item.id] = true
    errorMessage.value = ''
    try {
      const response = await fetch(`${API_BASE}/api/tasks/${currentTask.value.task_id}/files/${item.id}/reprocess`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(taskConfig)
      })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload.detail || `重新处理失败: ${response.status}`)
      }
      currentTask.value = payload
      await loadTaskHistory()
    } catch (error) {
      errorMessage.value = humanizeError(error, '重新处理失败')
    } finally {
      resultActionState[item.id] = false
    }
  }

  async function clearResult(item) {
    if (!currentTask.value || !item?.id || isResultActionPending(item.id)) return

    const confirmed = window.confirm(`确定删除「${splitFilePath(item.relative_path).name}」的处理结果吗？输出文件、结果值和处理说明会被清空，但原始文件会保留。`)
    if (!confirmed) return

    resultActionState[item.id] = true
    errorMessage.value = ''
    try {
      const response = await fetch(`${API_BASE}/api/tasks/${currentTask.value.task_id}/files/${item.id}/result`, {
        method: 'DELETE'
      })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload.detail || `删除结果失败: ${response.status}`)
      }
      currentTask.value = payload
      await loadTaskHistory()
    } catch (error) {
      errorMessage.value = humanizeError(error, '删除结果失败')
    } finally {
      resultActionState[item.id] = false
    }
  }

  function formatEventTime(value) {
    if (!value) return ''
    try {
      return new Date(value).toLocaleTimeString()
    } catch {
      return value
    }
  }

  function isNavItemActive(item) {
    if (item.page) return currentPage.value === item.page
    return currentPage.value === 'workspace' && activeNavTarget.value === item.target
  }

  function handleNavItem(item) {
    if (item.page) {
      showPage(item.page, item.target)
      return
    }
    scrollToSection(item.target)
  }

  async function showPage(page, target = page) {
    currentPage.value = page
    activeNavTarget.value = target
    await nextTick()
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function showApiDocs() {
    showPage('api-docs', 'api-docs')
  }

  function showHelpPage() {
    showPage('help', 'help-guide')
  }

  function showHomePage() {
    scrollToSection('overview')
  }

  async function scrollToSection(target) {
    currentPage.value = 'workspace'
    activeNavTarget.value = target
    await nextTick()
    document.getElementById(target)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  onMounted(async () => {
    document.addEventListener('click', closeTaskMenu)
    await loadAppConfig()
    await loadTaskHistory()
  })

  onUnmounted(() => {
    if (pollTimer.value) clearInterval(pollTimer.value)
    document.removeEventListener('click', closeTaskMenu)
  })

  return {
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
  }
}
