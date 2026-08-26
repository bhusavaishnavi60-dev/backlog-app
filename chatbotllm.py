# chatbotllm.py
from langchain_classic.chains import RetrievalQA
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_ollama import ChatOllama

embedding = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

# Load vector DB
vectorstore = Chroma(persist_directory="vectordb", embedding_function=embedding)
retriever = vectorstore.as_retriever(search_kwargs={"k": 1})

# Ollama LLM (Phi-3)
llm = ChatOllama(model="gemma:2b", temperature=0,num_predicts=150)  

# Create QA chain
qa = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=retriever,
    chain_type="stuff"
)

# Chat function
def ask_llm(question):
    """
    Ask a question to th RAG LLM using the knowledge.txt in the vector database.
    """

    result = qa.invoke({"query":question})
    print("RAG LLM Result:", result)
    return result