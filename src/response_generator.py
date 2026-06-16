from __future__ import annotations

import os
from typing import Iterable

import requests

from src.config import DEFAULT_CONFIG, RagConfig
from src.document_loader import load_documents
from src.emotion_analyzer import analyze_emotion
from src.glossary import Glossary
from src.intent_classifier import classify_intent
from src.language_detector import detect_language
from src.retriever import ensure_index, retrieve_context
from src.schemas import QueryAnalysis, RetrievedChunk, SupportResponse


TONE_LABELS = {
    "auto": "自动",
    "normal": "普通",
    "polite": "正式",
    "apology": "道歉",
    "bilingual": "中日双语",
}


def generate_support_response(
    customer_message: str,
    tone_mode: str = "auto",
    use_llm: bool = False,
    config: RagConfig = DEFAULT_CONFIG,
) -> SupportResponse:
    ensure_index(config=config)
    language = detect_language(customer_message)
    intent = classify_intent(customer_message)
    emotion = analyze_emotion(customer_message)
    resolved_tone = resolve_tone_mode(tone_mode, emotion)
    retrieval_query = f"{customer_message} {intent} {_intent_query_expansion(intent)}"
    retrieved = retrieve_context(retrieval_query, top_k=max(config.top_k * 3, 8), config=config)
    relevant_chunks = _filter_relevant_chunks(retrieved, intent, config)
    needs_review = not relevant_chunks
    review_reason = "" if relevant_chunks else "知识库中没有找到足够依据，需要人工确认。"

    analysis = QueryAnalysis(language=language, intent=intent, emotion=emotion, tone_mode=resolved_tone)
    fallback_reply = generate_fallback_reply(customer_message, analysis, relevant_chunks, needs_review)
    reply = _try_generate_with_llm(customer_message, analysis, relevant_chunks) if use_llm and os.getenv("OPENAI_API_KEY") else ""
    final_reply = reply or fallback_reply
    return SupportResponse(
        analysis=analysis,
        retrieved_chunks=relevant_chunks,
        reply_draft=final_reply,
        final_reply=final_reply,
        needs_human_review=needs_review,
        review_reason=review_reason,
    )


def resolve_tone_mode(requested_mode: str, emotion: str) -> str:
    if requested_mode == "auto":
        return "apology" if emotion == "愤怒" else "normal"
    if emotion == "愤怒" and requested_mode in {"normal", "polite"}:
        return "apology"
    return requested_mode


def generate_fallback_reply(
    customer_message: str,
    analysis: QueryAnalysis,
    chunks: list[RetrievedChunk],
    needs_review: bool,
) -> str:
    glossary = Glossary()
    evidence_summary_zh = _build_evidence_summary(chunks, "zh")
    evidence_summary_ja = glossary.standardize_text(_build_evidence_summary(chunks, "ja"), "ja")

    if needs_review:
        zh = (
            "您好，感谢您的咨询。当前知识库中没有找到足够依据，需要人工确认后再回复客户。"
            "建议客服核对订单状态、商品页面和店铺最新公告后再发送正式回复。"
        )
        ja = (
            "お問い合わせいただきありがとうございます。恐れ入りますが、現時点のナレッジベースでは"
            "十分な根拠を確認できませんでした。担当者にて注文状況、商品ページ、店舗からの最新案内を確認のうえ、"
            "改めてご案内いたします。"
        )
    else:
        zh = _compose_zh_reply(analysis, evidence_summary_zh)
        ja = _compose_ja_reply(analysis, evidence_summary_ja)

    if analysis.tone_mode == "bilingual":
        return f"【中文】\n{zh}\n\n【日本語】\n{ja}"
    if analysis.language == "zh":
        return zh
    return ja


def _compose_zh_reply(analysis: QueryAnalysis, evidence_summary: str) -> str:
    prefix = "您好，感谢您的咨询。"
    if analysis.tone_mode == "apology":
        prefix = "您好，非常抱歉给您带来不便，也理解您现在着急和不满的心情。"
    elif analysis.tone_mode == "polite":
        prefix = "您好，感谢您联系本店客服。关于您的咨询，谨回复如下。"

    return (
        f"{prefix}\n\n"
        f"根据店铺知识库中与“{analysis.intent}”相关的说明：\n{evidence_summary}\n\n"
        "如您的订单状态或商品页面存在个别差异，我们会以实际订单信息为准进一步确认。"
        "感谢您的理解与配合。"
    )


def _compose_ja_reply(analysis: QueryAnalysis, evidence_summary: str) -> str:
    if analysis.tone_mode == "apology":
        prefix = (
            "お問い合わせいただきありがとうございます。\n"
            "このたびはご不便をおかけしておりますこと、深くお詫び申し上げます。"
        )
        closing = "ご心配をおかけし誠に恐れ入りますが、何卒よろしくお願い申し上げます。"
    elif analysis.tone_mode == "polite":
        prefix = "お問い合わせいただきありがとうございます。恐れ入りますが、以下の内容をご確認ください。"
        closing = "何卒よろしくお願い申し上げます。"
    else:
        prefix = "お問い合わせいただきありがとうございます。以下の通りご案内いたします。"
        closing = "ご不明点がございましたら、お気軽にお問い合わせください。"

    return (
        f"{prefix}\n\n"
        f"店舗ナレッジベースの「{analysis.intent}」に関する案内では、以下の通りです。\n"
        f"{evidence_summary}\n\n"
        f"個別のご注文状況により確認が必要な場合は、担当者にて詳細を確認いたします。{closing}"
    )


def _filter_relevant_chunks(chunks: list[RetrievedChunk], intent: str, config: RagConfig) -> list[RetrievedChunk]:
    if intent == "其他":
        return [chunk for chunk in chunks if chunk.score >= config.min_relevance_score + 0.08][:2]
    intent_terms = {
        "预售": ("预售", "予約", "入荷", "発送"),
        "物流": ("物流", "配送", "国際配送", "追跡"),
        "退换货": ("返品", "返品・交換", "交換", "破損", "破損・不良品", "损坏", "不良品", "初期不良", "返金"),
        "抽赏": ("抽赏", "くじ", "一番賞", "ランダム"),
        "特典": ("特典", "赠品", "ノベルティ"),
        "取消": ("取消", "キャンセル"),
        "投诉": ("破損", "不便", "お詫び", "投诉", "クレーム"),
    }.get(intent, ())
    preferred_sources = {
        "预售": ("preorder_policy",),
        "物流": ("shipping_policy",),
        "退换货": ("return_policy",),
        "投诉": ("return_policy",),
        "抽赏": ("lottery_policy",),
        "特典": ("faq_ja", "faq_zh"),
        "取消": ("preorder_policy", "faq_ja", "faq_zh"),
    }.get(intent, ())
    relevant = []
    for chunk in chunks:
        text = f"{chunk.chunk.title}\n{chunk.chunk.content}"
        keyword_hit = any(term in text for term in intent_terms)
        if chunk.score >= config.min_relevance_score and keyword_hit:
            relevant.append(chunk)
    preferred = [item for item in relevant if any(source in item.chunk.source for source in preferred_sources)]
    if preferred:
        return preferred[: config.top_k]
    source_fallback = _preferred_source_fallback(preferred_sources, intent_terms)
    if source_fallback:
        return source_fallback[: config.top_k]
    return relevant[: config.top_k]


def _preferred_source_fallback(preferred_sources: tuple[str, ...], intent_terms: tuple[str, ...]) -> list[RetrievedChunk]:
    if not preferred_sources:
        return []
    fallback: list[RetrievedChunk] = []
    for chunk in load_documents():
        if not any(source in chunk.source for source in preferred_sources):
            continue
        text = f"{chunk.title}\n{chunk.content}"
        if intent_terms and not any(term in text for term in intent_terms):
            continue
        fallback.append(RetrievedChunk(chunk=chunk, score=1.0))
    return fallback


def _intent_query_expansion(intent: str) -> str:
    return {
        "预售": "予約販売 預售 発送時期 入荷予定 発売延期 まとめて発送",
        "物流": "国際配送 物流 追跡番号 通関 配送遅延",
        "退换货": "返品・交換 退换货 破損 不良品 初期不良 交換 返金 壊れていました お詫び",
        "抽赏": "くじ 抽賞 一番賞 ランダム ブラインド 重複",
        "特典": "特典 赠品 ノベルティ 数量限定 特典付き",
        "取消": "キャンセル 取消 注文後 予約商品",
        "投诉": "お詫び クレーム ご不便 破損 誤配送 最優先",
    }.get(intent, "")


def _build_evidence_summary(chunks: Iterable[RetrievedChunk], language: str) -> str:
    bullet_prefix = "・" if language == "ja" else "-"
    summaries = []
    for item in chunks:
        first_lines = [line.strip(" -・") for line in item.chunk.content.splitlines() if line.strip() and not line.startswith("#")]
        snippet = " ".join(first_lines[:3])
        if not snippet:
            continue
        summaries.append(f"{bullet_prefix} {snippet}（来源: {item.chunk.source}）")
    return "\n".join(summaries)


def _try_generate_with_llm(customer_message: str, analysis: QueryAnalysis, chunks: list[RetrievedChunk]) -> str:
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    api_key = os.getenv("OPENAI_API_KEY", "")
    context = "\n\n".join(f"[{chunk.chunk.source}] {chunk.chunk.content}" for chunk in chunks)
    prompt = (
        "You are a bilingual Japanese anime goods EC support agent. "
        "Draft a customer support reply using only the provided knowledge base context. "
        "If the context is insufficient, say human confirmation is needed.\n"
        f"Customer message: {customer_message}\n"
        f"Language: {analysis.language}\nIntent: {analysis.intent}\nEmotion: {analysis.emotion}\n"
        f"Tone mode: {analysis.tone_mode}\nContext:\n{context}"
    )
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "Use polite Japanese EC customer support style when replying in Japanese."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=25,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return ""
