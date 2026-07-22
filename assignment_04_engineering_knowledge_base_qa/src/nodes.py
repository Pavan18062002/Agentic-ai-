
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.state import GraphState
from src.ingest import load_vectorstore


# ── LLM Setup ────────────────────────────────────────────────
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


# ── Node 1: Retrieve ─────────────────────────────────────────
def retrieve(state: GraphState) -> GraphState:
    """Retrieve top-k relevant chunks from FAISS for the question."""
    print("📥 Node: retrieve")
    question = state["question"]
    vectorstore = load_vectorstore()
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
    documents = retriever.invoke(question)
    print(f"   Found {len(documents)} chunk(s)")
    return {"documents": documents}


# ── Node 2: Check Relevance ───────────────────────────────────
def check_relevance(state: GraphState) -> GraphState:
    """Grade each retrieved document — are they relevant to the question?"""
    print("🔍 Node: check_relevance")
    question  = state["question"]
    documents = state["documents"]

    grading_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "You are a relevance grader. Given a question and a document chunk, "
         "respond with ONLY 'yes' if the document is relevant, or 'no' if it is not."),
        ("human", "Question: {question}\n\nDocument:\n{document}")
    ])

    grader = grading_prompt | llm | StrOutputParser()

    relevant_docs = []
    for i, doc in enumerate(documents, start=1):
        score = grader.invoke({
            "question": question,
            "document": doc.page_content
        }).strip().lower()

        verdict = "✅ Relevant" if score == "yes" else "❌ Irrelevant"
        snippet = doc.page_content[:80].replace("\n", " ")
        print(f"   Doc {i}: {snippet}... → {verdict}")

        if score == "yes":
            relevant_docs.append(doc)

    # ≥2-doc rule: need at least 2 relevant docs to generate an answer
    is_relevant = len(relevant_docs) >= 2
    print(f"   Relevant docs: {len(relevant_docs)} | is_relevant: {is_relevant}")
    return {"documents": relevant_docs, "is_relevant": is_relevant}


# ── Node 3: Generate Answer ───────────────────────────────────
def generate(state: GraphState) -> GraphState:
    """Generate a final answer using relevant documents as context."""
    print("💡 Node: generate")
    question  = state["question"]
    documents = state["documents"]

    context = "\n\n".join(doc.page_content for doc in documents)

    answer_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "You are a helpful engineering knowledge base assistant. "
         "Answer the question using ONLY the context provided below. "
         "If the answer is not in the context, say 'I don't know based on the available documents.'\n\n"
         "Context:\n{context}"),
        ("human", "{question}")
    ])

    chain = answer_prompt | llm | StrOutputParser()
    generation = chain.invoke({"context": context, "question": question})
    print(f"   Answer generated ✅")
    return {"generation": generation}


# ── Node 4: Handle No Relevant Docs ──────────────────────────
def handle_no_relevant_docs(state: GraphState) -> GraphState:
    """Fallback response when no relevant documents are found."""
    print("⚠️  Node: handle_no_relevant_docs")
    return {
        "generation": "Insufficient information — I couldn't find enough relevant "
                      "information in the knowledge base to answer your question."
    }
