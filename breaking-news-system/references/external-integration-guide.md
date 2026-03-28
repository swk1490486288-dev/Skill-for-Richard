# 外部集成配置指南

## 目录
- [概览](#概览)
- [大模型集成](#大模型集成)
- [信源资源集成](#信源资源集成)
- [最佳实践](#最佳实践)
- [常见问题](#常见问题)

---

## 概览

本Skill支持开放性扩展，允许用户根据实际需求接入外部大模型和信源资源。

### 集成架构

```
┌─────────────────────────────────────────────────────────────┐
│                    新闻编写系统核心                           │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 选题筛选引擎  │  │ 内容创作引擎  │  │ 合规审核引擎  │      │
│  └──────┬───────┘  └──────┬───────┘  └──────────────┘      │
├─────────┴──────────────────┴─────────────────────────────────┤
│                      外部集成层                               │
│  ┌──────────────────────┐  ┌──────────────────────┐         │
│  │    LLM适配器          │  │   信源适配器          │         │
│  │  (llm_adapter.py)    │  │  (source_adapter.py)  │         │
│  └──────────┬───────────┘  └──────────┬───────────┘         │
├─────────────┴────────────────────────┴──────────────────────┤
│                     外部服务层                                │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐           │
│  │ OpenAI  │ │ Claude  │ │ 文心    │ │ 通义    │ ...       │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘           │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐           │
│  │NewsAPI  │ │ GNews   │ │MediaStack│ │  RSS   │ ...       │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘           │
└─────────────────────────────────────────────────────────────┘
```

### 集成价值

| 集成类型 | 核心价值 | 适用场景 |
|----------|----------|----------|
| **大模型集成** | 提升创作质量、增强分析能力 | 深度分析、专业写作、多语言支持 |
| **信源集成** | 拓展信息渠道、提高事实准确性 | 素材收集、事实核查、时效性保障 |

---

## 大模型集成

### 支持的大模型

| 厂商 | 模型 | 特点 | 适用场景 |
|------|------|------|----------|
| **OpenAI** | GPT-4o, GPT-4, GPT-3.5 | 综合能力强、多语言支持 | 通用创作、深度分析 |
| **Anthropic** | Claude 3.5 Sonnet, Claude 3 Opus | 长文本处理、推理能力强 | 长篇报道、复杂分析 |
| **百度文心** | ERNIE-4.0, ERNIE-3.5 | 中文理解深入、本土化 | 中文新闻、国内时政 |
| **阿里通义** | Qwen-Max, Qwen-Plus | 中文创作、多模态 | 中文内容、配图生成 |
| **智谱AI** | GLM-4, GLM-3 | 中文优化、性价比高 | 批量创作、日常任务 |
| **DeepSeek** | DeepSeek-Chat, DeepSeek-Coder | 高性价比、推理能力 | 成本敏感场景、技术分析 |

### 配置步骤

#### 步骤1：选择大模型

根据创作需求选择合适的大模型：
- **深度分析类报道** → Claude 3.5 Sonnet / GPT-4
- **中文时政新闻** → 文心ERNIE-4.0 / 通义Qwen-Max
- **成本敏感场景** → 智谱GLM-4 / DeepSeek

#### 步骤2：获取API Key

| 厂商 | 获取地址 | 凭证格式 |
|------|----------|----------|
| OpenAI | https://platform.openai.com/api-keys | sk-xxx |
| Anthropic | https://console.anthropic.com/ | sk-ant-xxx |
| 百度文心 | https://console.bce.baidu.com/qianfan/ | API_KEY:SECRET_KEY |
| 阿里通义 | https://dashscope.console.aliyun.com/ | sk-xxx |
| 智谱AI | https://open.bigmodel.cn/ | xxx.xxx |
| DeepSeek | https://platform.deepseek.com/ | sk-xxx |

#### 步骤3：配置凭证

使用 `skill_credentials` 工具配置API Key：

```
配置名称: openai_llm（对应OpenAI）
配置名称: anthropic_llm（对应Anthropic）
配置名称: wenxin_llm（对应百度文心）
配置名称: qwen_llm（对应阿里通义）
配置名称: zhipu_llm（对应智谱AI）
配置名称: deepseek_llm（对应DeepSeek）
```

#### 步骤4：验证配置

```bash
# 检查厂商配置状态
python scripts/llm_adapter.py --check-provider openai

# 测试调用
python scripts/llm_adapter.py --call --provider openai --prompt "你好，请介绍自己"
```

### 调用方式

#### 基础调用

```python
# 在SKILL.md中指导调用方式
调用 scripts/llm_adapter.py 进行大模型辅助创作：

python scripts/llm_adapter.py --call \
  --provider openai \
  --model gpt-4o \
  --prompt "分析当前中东局势的核心矛盾"
```

#### 多轮对话

```python
python scripts/llm_adapter.py --chat \
  --provider anthropic \
  --messages '[{"role":"system","content":"你是国际新闻分析师"},{"role":"user","content":"分析美俄关系现状"}]'
```

### 使用场景映射

| 创作阶段 | 推荐模型 | 调用目的 |
|----------|----------|----------|
| 选题筛选 | GPT-4o / Qwen-Max | 热点分析、冲突性评估 |
| 深度分析 | Claude 3.5 Sonnet | 复杂局势解读、利益博弈分析 |
| 标题创作 | 文心ERNIE-4.0 | 中文标题优化、传播力提升 |
| 去AI化润色 | GLM-4 | 人性化改写、AI痕迹消除 |
| 质量评估 | GPT-4 | 多维度评分、改进建议 |

---

## 信源资源集成

### 支持的信源类型

#### 付费新闻API

| 信源 | 特点 | 免费额度 | 付费方案 |
|------|------|----------|----------|
| **NewsAPI** | 覆盖广、更新快 | 100请求/天 | $449/月（企业版） |
| **GNews** | 实时性强、多语言 | 100请求/天 | $29/月起 |
| **MediaStack** | 来源权威、历史数据 | 500请求/月 | $29.99/月起 |
| **CurrentsAPI** | 实时新闻、免费额度大 | 6000请求/天 | $20/月起 |

#### 免费RSS订阅源

| 订阅源 | 可信度 | 更新频率 | 适用领域 |
|--------|--------|----------|----------|
| 路透社 | B级 | 实时 | 国际新闻 |
| BBC | C级 | 实时 | 国际新闻 |
| 美联社 | B级 | 实时 | 突发新闻 |
| 半岛电视台 | C级 | 实时 | 中东新闻 |
| 新华社 | A级 | 实时 | 中国官方新闻 |
| 人民网 | A级 | 实时 | 中国官方新闻 |

### 配置步骤

#### 步骤1：选择信源

根据报道需求选择信源：
- **国际突发事件** → NewsAPI + RSS（路透社、美联社）
- **中国时政新闻** → RSS（新华社、人民网）
- **中东局势** → RSS（半岛电视台）+ GNews
- **综合素材收集** → 多信源并行

#### 步骤2：获取API Key（付费信源）

| 信源 | 获取地址 |
|------|----------|
| NewsAPI | https://newsapi.org/register |
| GNews | https://gnews.io/dashboard |
| MediaStack | https://mediastack.com/product |
| CurrentsAPI | https://currentsapi.services/ |

#### 步骤3：配置凭证

```
配置名称: newsapi（对应NewsAPI）
配置名称: gnews（对应GNews）
配置名称: mediastack（对应MediaStack）
配置名称: currentsapi（对应CurrentsAPI）
```

#### 步骤4：验证配置

```bash
# 检查信源配置状态
python scripts/source_adapter.py --check-source newsapi

# 测试获取
python scripts/source_adapter.py --fetch \
  --source newsapi \
  --keywords "international politics" \
  --language en
```

### 调用方式

#### 单信源获取

```python
# 从NewsAPI获取新闻
python scripts/source_adapter.py --fetch \
  --source newsapi \
  --keywords "Middle East conflict" \
  --language en \
  --page-size 20
```

#### RSS订阅获取

```python
# 从预设RSS源获取
python scripts/source_adapter.py --fetch \
  --source rss \
  --feed-id reuters_world

# 可用feed-id: reuters_world, bbc_world, ap_news, aljazeera_world, 
#              wsj_world, ft_world, xinhua_world, people_world
```

#### 多信源并行获取

```python
# 同时从多个信源获取
python scripts/source_adapter.py --fetch-multi \
  --sources "newsapi,gnews,rss" \
  --keywords "breaking news" \
  --language en
```

### 信源使用策略

#### 按可信度分层使用

```
【A级信源】新华社、人民网 → 核心事实、官方立场
【B级信源】路透社、美联社 → 事件描述、事实核查
【C级信源】BBC、CNN、半岛 → 观点引用、背景补充
【D级信源】智库报告 → 趋势分析、深度解读
【E级信源】社交媒体 → 热度参考、舆论观察（需交叉验证）
```

#### 按报道类型匹配

| 报道类型 | 主信源 | 辅助信源 | 核查信源 |
|----------|--------|----------|----------|
| 突发事件 | RSS（路透社） | NewsAPI | 官方声明 |
| 深度分析 | 智库报告 | 多媒体报道 | 官方数据 |
| 中国时政 | 新华社 | 人民网 | 政府公告 |
| 国际局势 | 多RSS源 | GNews | 官方声明 |

---

## 最佳实践

### 大模型选择策略

```
【创作阶段适配】
选题筛选 → 高性价比模型（GLM-4 / DeepSeek）
正文撰写 → 高质量模型（GPT-4 / Claude）
标题优化 → 中文优化模型（文心 / 通义）
润色修改 → 人性化模型（Claude / GLM-4）

【成本控制】
日常任务：GLM-4 / DeepSeek
重要报道：GPT-4 / Claude 3.5
批量处理：Qwen-Plus / DeepSeek
```

### 信源使用策略

```
【时效性保障】
优先使用RSS订阅（实时更新）
次选付费API（更新快、覆盖广）

【可信度保障】
核心事实：仅使用A/B级信源
观点引用：C级信源需标注来源
交叉验证：至少2个独立信源

【成本控制】
免费额度优先：RSS + CurrentsAPI免费层
付费API补充：NewsAPI企业版（高频场景）
```

### 集成工作流

```
【选题阶段】
1. 调用source_adapter获取热点新闻
2. 调用llm_adapter分析冲突性和传播潜力
3. 智能体进行四维评分

【素材阶段】
1. 调用source_adapter多信源获取详细信息
2. 调用llm_adapter进行信源分级和事实核查
3. 智能体完成交叉验证

【创作阶段】
1. 调用llm_adapter辅助深度分析
2. 智能体完成正文撰写
3. 调用llm_adapter优化标题
4. 调用llm_adapter进行去AI化润色

【审核阶段】
1. 调用source_adapter核查关键事实
2. 调用llm_adapter进行质量评估
3. 智能体完成合规审核
```

---

## 常见问题

### Q1: 如何选择合适的大模型？

**A:** 根据任务特点选择：
- 需要深度推理 → Claude 3.5 Sonnet / GPT-4
- 需要中文优化 → 文心ERNIE-4.0 / 通义Qwen-Max
- 需要成本控制 → 智谱GLM-4 / DeepSeek

### Q2: 信源API调用超限怎么办？

**A:** 多信源轮换策略：
1. 优先使用RSS免费源
2. 合理分配各API调用频次
3. 使用缓存减少重复请求
4. 升级付费套餐

### Q3: 如何确保信源可信度？

**A:** 分层验证机制：
1. 核心事实仅使用A/B级信源
2. 关键信息需2个独立信源验证
3. 标注所有信息来源
4. 存疑信息明确标注

### Q4: 大模型输出不稳定怎么办？

**A:** 优化策略：
1. 降低temperature参数（0.3-0.5）
2. 使用更详细的提示词
3. 多次生成取最优
4. 人工审核关键内容

### Q5: 如何处理多语言新闻？

**A:** 多语言策略：
1. 英文源：NewsAPI + RSS（路透社、BBC）
2. 中文源：RSS（新华社、人民网）+ 文心
3. 其他语言：GNews（多语言支持）
4. 翻译：调用通义/文心进行专业翻译

---

## 附录

### API响应格式

#### LLM调用响应

```json
{
  "success": true,
  "provider": "openai",
  "model": "gpt-4o",
  "content": "生成的内容...",
  "usage": {
    "prompt_tokens": 100,
    "completion_tokens": 500,
    "total_tokens": 600
  }
}
```

#### 信源获取响应

```json
{
  "success": true,
  "source": "NewsAPI",
  "total": 100,
  "articles": [
    {
      "title": "新闻标题",
      "description": "新闻摘要",
      "url": "https://...",
      "source": "NewsAPI",
      "published_at": "2024-01-01T00:00:00Z",
      "credibility_level": "B"
    }
  ]
}
```

### 错误处理

| 错误码 | 含义 | 处理方式 |
|--------|------|----------|
| 401 | 认证失败 | 检查API Key配置 |
| 429 | 请求超限 | 等待或切换信源 |
| 500 | 服务器错误 | 重试或联系服务商 |
| timeout | 请求超时 | 检查网络或重试 |
