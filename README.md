# Anime Goods EC Bilingual RAG Customer Support Agent

二次元周边知识库客服智能体。这个作品集项目面向日本动漫周边 EC 网站，基于店铺 FAQ、利用规约、预售说明、抽赏规则、退换货政策、国际物流说明和角色/作品术语表，生成中日双语客服回复草稿。

## 项目背景

跨境动漫周边 EC 客服经常需要同时处理日本客户和中国客户的咨询。问题集中在预售发货、特典、抽赏规则、国际物流、退换货和投诉处理上。客服既要查规约，又要保持日企客服语气，还要避免对没有依据的问题擅自承诺。

本项目把知识库检索、术语标准化、情绪识别和客服回复生成结合起来，演示“客服经验 + 多语言对应 + AI 自动化”的作品集能力。

## EC 客服痛点

- 预售、特典、抽赏、物流、退换货规则分散在多个文档中。
- 中日术语容易不统一，例如“崩坏：星穹铁道 / 崩壊：スターレイル”。
- 投诉场景需要更正式的敬语和お詫びメール风格。
- 客服回复不能胡编，需要明确引用店铺知识库依据。
- 新人客服需要时间学习商品规则和日企客服语气。

## 为什么选择 RAG

RAG 适合客服场景，因为回复必须有知识库依据。相比直接让模型自由回答，RAG 可以：

- 先检索 FAQ、规约、政策文件，再生成回复。
- 展示引用来源，方便客服确认。
- 当知识库没有依据时，标记 `needs_human_review = true`。
- 保持店铺规则可更新，重新 ingest 即可刷新索引。

技术方案上，本项目优先保证本地可复现：默认依赖使用项目自带 JSON vector store；如果额外安装 ChromaDB，系统会自动切换到本地 ChromaDB 持久化向量库。为了避免首次运行下载大型 embedding 模型，项目内置 deterministic multilingual hashing embedding。这样无 API Key、无模型下载也能稳定运行。

## 工作流说明

1. 把 FAQ、退换货、物流、预售、抽赏和术语表放入 `sample_knowledge_base/`。
2. 运行 `python scripts/ingest.py` 构建本地向量索引。
3. 用户在 Streamlit 输入客户咨询。
4. 系统判断语言、咨询类型和情绪。
5. 系统检索相关知识库片段。
6. fallback 模式用规则模板生成客服回复；配置 OpenAI-compatible API 后可使用 LLM 生成更自然回复。
7. UI 展示引用来源、回复草稿和是否需要人工确认。

## 技术栈

- Python 3.11+
- Streamlit
- Local JSON vector store
- ChromaDB（可选增强）
- 自实现 multilingual hashing embedding
- requests
- pytest
- 可选 OpenAI-compatible LLM

参考的稳定官方资料：

- Chroma Persistent / client usage: <https://docs.trychroma.com/docs/run-chroma/clients>
- Sentence Transformers 可作为后续替换 embedding 方案: <https://sbert.net/>
- Streamlit UI / download widgets: <https://docs.streamlit.io/develop/api-reference/widgets/st.download_button>

## 本地运行方法

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/ingest.py
streamlit run app.py
```

打开 Streamlit 后，可以从 Demo 示例下拉框选择客户咨询，点击“生成客服回复”。

如果希望使用 ChromaDB 持久化向量库，可以额外安装：

```bash
python -m pip install -r requirements-optional.txt
python scripts/ingest.py
```

## 如何导入知识库

知识库目录：`sample_knowledge_base/`

当前包含：

- `faq_ja.md`：日语常见问题
- `faq_zh.md`：中文常见问题
- `return_policy_ja.md`：退换货政策
- `shipping_policy_ja.md`：国际物流说明
- `preorder_policy_ja.md`：预售规则
- `lottery_policy_ja.md`：抽赏规则
- `terms_glossary.json`：中日术语表

添加或修改知识库后，重新运行：

```bash
python scripts/ingest.py
```

## Demo 示例

`examples/customer_messages.json` 提供 8 条测试咨询：

- 中文催发货
- 日语询问预售时间
- 中文问特典
- 日语愤怒投诉商品损坏
- 中文问抽赏规则
- 日语问能否取消订单
- 中文问国际物流
- 日语普通 FAQ 咨询

## LLM 模式

无 API Key 时，系统使用稳定 fallback：规则模板 + RAG 检索片段。

如需启用 OpenAI-compatible LLM：

```bash
copy .env.example .env
```

然后配置：

```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

不要把 `.env` 提交到 GitHub。

## Dify / FastGPT 可扩展方案

这个本地 Demo 适合作品集展示和代码审查。如果部署到实际客服环境，可以扩展为：

- Dify：把 `sample_knowledge_base/` 导入 Dify 知识库，使用工作流节点做语言识别、情绪识别、RAG 检索和回复模板控制。
- FastGPT：把 FAQ/政策文件导入知识库集合，配置问题分类器、知识库检索和客服回复 Prompt。
- 本项目保留 Python RAG 管线，可作为离线批量质检、客服话术生成或知识库更新脚本。

## 项目截图占位说明

发布到简历或作品集页面时，建议补充：

- `docs/screenshot-home.png`：知识库状态、输入框和语气模式。
- `docs/screenshot-rag-result.png`：语言/意图/情绪判断、检索片段和回复草稿。
- `docs/screenshot-apology.png`：愤怒投诉自动切换お詫びメール模式。

## 简历可用描述

“开发了一个面向日本动漫周边 EC 网站的中日双语 RAG 客服智能体，能够基于店铺 FAQ、利用规约、预售规则、抽赏规则、退换货政策和术语表自动检索依据，并生成符合日企客服语气的中文 / 日语回复草稿。系统支持情绪识别，在客户催发货或投诉场景下自动切换为更高等级的敬语和お詫びメール模板，提升跨境 EC 客服响应效率与客户满意度。”

## 后续扩展方向

- 使用 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` 或商业 embedding 替换 hashing embedding。
- 增加客服工单导入和批量回复草稿生成。
- 增加后台知识库编辑器和版本管理。
- 增加客服质检评分，例如是否道歉、是否引用依据、是否过度承诺。
- 接入 Shopify、BASE、Rakuten 或 Zendesk 工单系统。
- 增加日语敬语等级和品牌语气模板。

## 测试

```bash
python -m pytest
```

测试覆盖：

- 语言检测
- 情绪识别
- 术语表映射
- 知识库检索
- 无知识库依据时标记人工确认
- 愤怒投诉进入 apology 模式
- 中日双语回复模式
