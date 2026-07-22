import os
from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv

load_dotenv()

DOCS_PATH = "docs"
FAISS_INDEX_PATH = "faiss_index"


def load_documents():
    """Load all .txt files from the docs/ folder."""
    loader = DirectoryLoader(
        DOCS_PATH,
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"}
    )
    documents = loader.load()
    print(f"✅ Loaded {len(documents)} document(s) from '{DOCS_PATH}/'")
    return documents


def split_documents(documents):
    """Split documents into smaller chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(documents)
    print(f"✅ Split into {len(chunks)} chunk(s)")
    return chunks


def build_vectorstore(chunks):
    """Embed chunks and save FAISS index to disk."""
    embeddings = OpenAIEmbeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(FAISS_INDEX_PATH)
    print(f"✅ FAISS index saved to '{FAISS_INDEX_PATH}/'")
    return vectorstore


def load_vectorstore():
    """Load existing FAISS index from disk."""
    embeddings = OpenAIEmbeddings()
    vectorstore = FAISS.load_local(
        FAISS_INDEX_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )
    print(f"✅ FAISS index loaded from '{FAISS_INDEX_PATH}/'")
    return vectorstore


def ingest():
    """Full ingestion pipeline: load → split → embed → save."""
    documents = load_documents()
    if not documents:
        print("⚠️ No documents found in docs/ folder. Add .txt files first!")
        return
    chunks = split_documents(documents)
    build_vectorstore(chunks)
    print("\n🎉 Ingestion complete! Ready for QA.")
