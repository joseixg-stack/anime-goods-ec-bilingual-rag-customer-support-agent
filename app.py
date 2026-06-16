from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.config import KNOWLEDGE_BASE_DIR
from src.response_generator import TONE_LABELS, generate_support_response
from src.retriever import ensure_index
from src.vector_store import build_vector_index, get_vector_store


ROOT_DIR = Path(__file__).resolve().parent
EXAMPLES_PATH = ROOT_DIR / "examples" / "customer_messages.json"


def load_examples() -> list[dict[str, str]]:
    return json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))


def main() -> None:
    st.set_page_config(page_title="Anime Goods EC Bilingual RAG Customer Support Agent", page_icon="💬", layout="wide")
    st.title("Anime Goods EC Bilingual RAG Customer Support Agent")
    st.caption("二次元周边知识库客服智能体")
    st.markdown(
        "面向日本动漫周边 EC 网站的中日双语客服 Demo。系统基于 FAQ、预售规则、抽赏规则、"
        "退换货政策、国际物流说明和术语表做 RAG 检索，生成可直接发送给客户的回复草稿。"
    )

    with st.sidebar:
        st.subheader("知识库状态")
        store = get_vector_store()
        chunk_count = store.count()
        st.metric("索引片段数", chunk_count)
        st.caption(f"Vector backend: {store.backend_name}")
        if st.button("重新构建知识库索引", width="stretch"):
            count, backend = build_vector_index(KNOWLEDGE_BASE_DIR)
            st.success(f"已重建索引：{count} chunks / {backend}")

        st.subheader("生成设置")
        tone_options = {
            "auto": "自动",
            "normal": "普通",
            "polite": "正式",
            "apology": "道歉",
            "bilingual": "中日双语",
        }
        selected_label = st.selectbox("语气模式", options=list(tone_options.values()), index=0)
        selected_tone = next(key for key, value in tone_options.items() if value == selected_label)
        use_llm = st.checkbox("使用 OpenAI-compatible LLM（无 Key 自动回退）", value=False)

    if chunk_count == 0:
        count, backend = ensure_index()
        st.info(f"首次运行已自动构建知识库索引：{count} chunks / {backend}")

    examples = load_examples()
    example_labels = ["手动输入"] + [item["title"] for item in examples]
    selected_example = st.selectbox("Demo 示例", example_labels)
    default_message = ""
    if selected_example != "手动输入":
        default_message = next(item["message"] for item in examples if item["title"] == selected_example)

    customer_message = st.text_area(
        "客户咨询内容",
        value=default_message,
        height=180,
        placeholder="例如：预售商品到底什么时候发货？我已经等很久了。",
    )

    if st.button("生成客服回复", type="primary"):
        if not customer_message.strip():
            st.warning("请先输入客户咨询内容。")
            return

        result = generate_support_response(customer_message, tone_mode=selected_tone, use_llm=use_llm)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("客户语言", result.analysis.language)
        col2.metric("咨询类型", result.analysis.intent)
        col3.metric("情绪判断", result.analysis.emotion)
        col4.metric("语气模式", TONE_LABELS.get(result.analysis.tone_mode, result.analysis.tone_mode))

        if result.needs_human_review:
            st.warning(result.review_reason or "需要人工确认。")
        else:
            st.success("已找到知识库依据，可作为客服回复草稿使用。")

        st.subheader("检索到的知识库片段")
        if result.retrieved_chunks:
            for item in result.retrieved_chunks:
                with st.expander(f"{item.chunk.source} / {item.chunk.title} / relevance {item.score:.3f}"):
                    st.write(item.chunk.content)
        else:
            st.info("未检索到足够相关的片段。")

        st.subheader("回复草稿")
        st.text_area("可复制的最终回复", value=result.final_reply, height=280)


if __name__ == "__main__":
    main()

