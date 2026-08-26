from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

# Load your knowledge
with open("knowledge.txt", "r", encoding="utf-8") as f:
    text = f.read()

# Split into paragraphs
paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

# Create Documents
docs = [Document(page_content=p, metadata={"source": "knowledge.txt"}) for p in paragraphs]

# Embedding model
embedding = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

# Create Chroma vector DB
vectordb = Chroma.from_documents(docs, embedding, persist_directory="vectordb")
vectordb.persist()

print("✅ Vector DB created successfully!")