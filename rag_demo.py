#!/usr/bin/env python3
"""
RAG Demo - Document Processing and Query System
Demonstrates the difference between generic AI and RAG-enhanced AI
"""

import os
import sys
import json
from pathlib import Path
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
import ollama
from sentence_transformers import SentenceTransformer
import PyPDF2
import docx
from io import BytesIO

class DocumentProcessor:
    """Handles document loading and text extraction"""
    
    def __init__(self):
        self.supported_formats = {'.txt', '.pdf', '.docx', '.md'}
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    
    def extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    
    def process_document(self, file_path: str) -> str:
        """Process document and return extracted text"""
        path = Path(file_path)
        if path.suffix not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {path.suffix}")
        
        if path.suffix == '.pdf':
            return self.extract_text_from_pdf(file_path)
        elif path.suffix == '.docx':
            return self.extract_text_from_docx(file_path)
        elif path.suffix in ['.txt', '.md']:
            return self.extract_text_from_txt(file_path)

class TextChunker:
    """Splits text into manageable chunks for RAG"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.overlap):
            chunk = ' '.join(words[i:i + self.chunk_size])
            if chunk.strip():
                chunks.append(chunk)
        
        return chunks

class RAGSystem:
    """Complete RAG system with vector storage and retrieval"""
    
    def __init__(self, model_name: str = "llama3.2:3b"):
        self.model_name = model_name
        self.client = chromadb.Client(Settings(persist_directory="./chroma_db"))
        self.collection = None
        self.doc_processor = DocumentProcessor()
        self.chunker = TextChunker()
        
        # Initialize embedding model
        print("Loading embedding model...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize Ollama
        print(f"Initializing Ollama with model: {model_name}")
        self._check_ollama_model()
    
    def _check_ollama_model(self):
        """Check if the Ollama model is available"""
        try:
            models = ollama.list()
            available_models = [model['name'] for model in models['models']]
            if self.model_name not in available_models:
                print(f"Model {self.model_name} not found. Pulling...")
                ollama.pull(self.model_name)
        except Exception as e:
            print(f"Error checking Ollama model: {e}")
            print("Make sure Ollama is running and the model is available")
    
    def create_collection(self, name: str = "documents"):
        """Create or get a collection for storing document embeddings"""
        try:
            self.collection = self.client.get_collection(name=name)
            print(f"Using existing collection: {name}")
        except:
            self.collection = self.client.create_collection(name=name)
            print(f"Created new collection: {name}")
    
    def add_document(self, file_path: str, metadata: Dict[str, Any] = None):
        """Add a document to the RAG system"""
        if not self.collection:
            self.create_collection()
        
        print(f"Processing document: {file_path}")
        
        # Extract text from document
        text = self.doc_processor.process_document(file_path)
        
        # Split into chunks
        chunks = self.chunker.chunk_text(text)
        
        # Create embeddings and store
        for i, chunk in enumerate(chunks):
            embedding = self.embedding_model.encode([chunk])[0].tolist()
            
            doc_metadata = {
                "source": file_path,
                "chunk_id": i,
                "chunk_text": chunk[:100] + "..." if len(chunk) > 100 else chunk
            }
            if metadata:
                doc_metadata.update(metadata)
            
            self.collection.add(
                embeddings=[embedding],
                documents=[chunk],
                ids=[f"{file_path}_{i}"],
                metadatas=[doc_metadata]
            )
        
        print(f"Added {len(chunks)} chunks from {file_path}")
    
    def retrieve_relevant_chunks(self, query: str, n_results: int = 3) -> List[str]:
        """Retrieve relevant text chunks for a query"""
        if not self.collection:
            return []
        
        # Create query embedding
        query_embedding = self.embedding_model.encode([query])[0].tolist()
        
        # Search for similar chunks
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        return results['documents'][0] if results['documents'] else []
    
    def generic_query(self, question: str) -> str:
        """Generate response using only the LLM (no RAG)"""
        try:
            response = ollama.chat(model=self.model_name, messages=[
                {'role': 'user', 'content': question}
            ])
            return response['message']['content']
        except Exception as e:
            return f"Error with generic query: {e}"
    
    def rag_query(self, question: str) -> str:
        """Generate response using RAG (retrieval + generation)"""
        if not self.collection:
            return "No documents loaded in RAG system."
        
        # Retrieve relevant context
        relevant_chunks = self.retrieve_relevant_chunks(question)
        
        if not relevant_chunks:
            return "No relevant information found in the documents."
        
        # Create context from retrieved chunks
        context = "\n\n".join(relevant_chunks)
        
        # Generate response with context
        prompt = f"""Based on the following context from the documents, please answer the question. If the answer is not in the context, say so.

Context:
{context}

Question: {question}

Answer:"""
        
        try:
            response = ollama.chat(model=self.model_name, messages=[
                {'role': 'user', 'content': prompt}
            ])
            return response['message']['content']
        except Exception as e:
            return f"Error with RAG query: {e}"
    
    def demo_comparison(self, question: str):
        """Demonstrate the difference between generic and RAG responses"""
        print("="*80)
        print("RAG DEMO COMPARISON")
        print("="*80)
        print(f"Question: {question}")
        print("-"*80)
        
        print("GENERIC AI RESPONSE (No Document Context):")
        print("-"*50)
        generic_response = self.generic_query(question)
        print(generic_response)
        print()
        
        print("RAG-ENHANCED AI RESPONSE (With Document Context):")
        print("-"*50)
        rag_response = self.rag_query(question)
        print(rag_response)
        print()
        
        print("="*80)
        print("Notice the difference! RAG provides specific, accurate information from YOUR documents.")
        print("="*80)

def main():
    """Main demo function"""
    print("🚀 RAG Demo: Beyond ChatGPT - Making AI Work with YOUR Data")
    print("="*80)
    
    # Initialize RAG system
    rag = RAGSystem()
    
    # Add sample documents
    documents_dir = Path("sample_documents")
    if documents_dir.exists():
        for doc_file in documents_dir.glob("*"):
            if doc_file.suffix in rag.doc_processor.supported_formats:
                rag.add_document(str(doc_file))
    else:
        print("Warning: sample_documents directory not found!")
        print("Create the directory and add your documents for the demo.")
    
    # Demo questions
    demo_questions = [
        "What are the key compliance requirements mentioned in the document?",
        "What is the policy on data retention?",
        "What are the penalties for non-compliance?",
        "Who is responsible for compliance monitoring?",
        "What training is required for employees?"
    ]
    
    print("\n🎯 Running Demo Comparisons...")
    
    for question in demo_questions:
        rag.demo_comparison(question)
        input("\nPress Enter to continue to next question...\n")

if __name__ == "__main__":
    main()
