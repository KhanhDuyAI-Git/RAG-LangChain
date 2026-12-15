"""LLM answer generation with structured citations."""

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from ingestion.config import Settings


class RagAnswer(BaseModel):
    """Structured answer returned by the generator."""

    answer: str
    citations: list[int]


def build_context(docs: list[Document]) -> str:
    """Format retrieved documents as numbered context blocks."""
    parts = []
    for i, doc in enumerate(docs, start=1):
        parts.append(f"[id={i}]\n{doc.page_content}")
    return "\n\n".join(parts)


def ask(result_hybrid: list[Document], query: str) -> RagAnswer:
    """Generate a grounded answer for ``query`` from retrieved documents.

    Args:
        result_hybrid: Reranked documents used as context.
        query: User question.

    Returns:
        A ``RagAnswer`` with the answer text and validated citation IDs.
    """
    context = build_context(result_hybrid)
    llm = ChatOpenAI(
        model=Settings.LLM_MODEL,
        api_key=Settings.OPENAI_API_KEY,
        temperature=Settings.TEMPERATURE,
        streaming=False,
    )
    system = (
        "You are an AI assistant whose job is to give an answer that STAYS CLOSE to, never wanders from, the information in the provided documents.\n"
        "MANDATORY RULES:\n"
        "1. Use only information from the context. Near-synonym reasoning is allowed; NEVER invent facts.\n"
        "2. If the context has no information to answer, set field 'answer' = 'Tôi không tìm thấy thông tin này trong tài liệu.' and 'citations' = [].\n"
        "3. The 'citations' field must contain only the integer IDs taken from [id=...] markers corresponding to the context passages you used to build the answer.\n"
        "4. Always reply in Vietnamese (tiếng Việt).\n"
        "5. Return exactly according to the specified JSON schema."
    )
    structure_output = llm.with_structured_output(RagAnswer)
    response = structure_output.invoke(
        [
            SystemMessage(content=system),
            HumanMessage(content=f"Context:\n{context}\n\nQuestion: {query}"),
        ]
    )
    kept_citations = []
    for index_citations in response.citations:
        if 1 <= index_citations <= len(result_hybrid):
            kept_citations.append(index_citations)
    response.citations = kept_citations
    return response


if __name__ == "__main__":
    docs = [
        Document(
            page_content="Xin chào! Rất vui được hỗ trợ bạn.",
        ),
        Document(
            page_content="Ngôn ngữ lập trình Python rất phổ biến trong AI.",
        ),
        Document(
            page_content="LangChain giúp kết nối các LLM với dữ liệu riêng của bạn.",
        )
    ]
    query = "LangChain có vai trò gì?"
    print(ask(docs, query))
