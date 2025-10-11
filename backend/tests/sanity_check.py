"""
Sanity Check Script for V2 Multi-Agent System
Tests basic connectivity to LLM, embeddings, and vector store
"""
import os
import sys
import asyncio
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from app.core.config import settings


async def test_config():
    """Test configuration loading."""
    print("Testing configuration...")
    try:
        llm_config = settings.get_llm_config()
        embeddings_config = settings.get_embeddings_config()
        
        print(f"OK LLM Provider: {llm_config['provider']}")
        print(f"OK LLM Model: {llm_config['model']}")
        print(f"OK Embeddings Provider: {embeddings_config['provider']}")
        print(f"OK Embeddings Model: {embeddings_config['model']}")
        
        return True
    except Exception as e:
        print(f"ERROR Configuration error: {e}")
        return False


async def test_llm_connection():
    """Test LLM connection."""
    print("\nTesting LLM connection...")
    
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        llm_config = settings.get_llm_config()
        if llm_config['provider'] == 'google':
            llm = ChatGoogleGenerativeAI(
                model=llm_config['model'],
                google_api_key=llm_config['api_key'],
                temperature=0.1
            )
            
            response = await llm.ainvoke("Say 'Hello from V2!'")
            print(f"OK LLM Response: {response.content}")
            return True
        elif llm_config['provider'] == 'openai':
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=llm_config['model'],
                api_key=llm_config['api_key'],
                temperature=0.1
            )
            
            response = await llm.ainvoke("Say 'Hello from V2!'")
            print(f"OK LLM Response: {response.content}")
            return True
        else:
            print("WARNING LLM provider not implemented yet")
            return True
            
    except Exception as e:
        print(f"ERROR LLM connection error: {e}")
        return False


async def test_embeddings():
    """Test embeddings generation."""
    print("\nTesting embeddings...")
    
    try:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        
        embeddings_config = settings.get_embeddings_config()
        if embeddings_config['provider'] == 'google':
            embeddings = GoogleGenerativeAIEmbeddings(
                model=embeddings_config['model'],
                google_api_key=embeddings_config['api_key']
            )
            
            test_text = "This is a test document for V2"
            embedding = await embeddings.aembed_query(test_text)
            
            print(f"✅ Embedding generated: {len(embedding)} dimensions")
            print(f"✅ First 5 values: {embedding[:5]}")
            return True
        elif embeddings_config['provider'] == 'openai':
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings(
                model=embeddings_config['model'],
                api_key=embeddings_config['api_key']
            )
            
            test_text = "This is a test document for V2"
            embedding = await embeddings.aembed_query(test_text)
            
            print(f"✅ Embedding generated: {len(embedding)} dimensions")
            print(f"✅ First 5 values: {embedding[:5]}")
            return True
        else:
            print("⚠️  Embeddings provider not implemented yet")
            return True
            
    except Exception as e:
        print(f"❌ Embeddings error: {e}")
        return False


async def test_vector_store():
    """Test ChromaDB vector store."""
    print("\nTesting vector store...")
    
    try:
        import chromadb
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        from langchain_chroma import Chroma
        
        # Ensure data directory exists
        os.makedirs(settings.chroma_dir, exist_ok=True)
        
        # Create test collection
        embeddings_config = settings.get_embeddings_config()
        if embeddings_config['provider'] == 'google':
            embeddings = GoogleGenerativeAIEmbeddings(
                model=embeddings_config['model'],
                google_api_key=embeddings_config['api_key']
            )
        elif embeddings_config['provider'] == 'openai':
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings(
                model=embeddings_config['model'],
                api_key=embeddings_config['api_key']
            )
        else:
            print("⚠️  Vector store provider not implemented yet")
            return True
            
        # Create vector store
        vectorstore = Chroma(
            collection_name="test_collection",
            embedding_function=embeddings,
            persist_directory=settings.chroma_dir
        )
        
        # Add test document
        test_docs = ["This is a test document for V2 sanity check"]
        test_metadatas = [{"source": "sanity_check", "page": 1}]
        
        vectorstore.add_texts(
            texts=test_docs,
            metadatas=test_metadatas
        )
        
        # Test retrieval
        retriever = vectorstore.as_retriever(k=1)
        results = retriever.get_relevant_documents("test document")
        
        print(f"✅ Vector store created and tested")
        print(f"✅ Retrieved {len(results)} documents")
        print(f"✅ Document content: {results[0].page_content[:50]}...")
        return True
            
    except Exception as e:
        print(f"❌ Vector store error: {e}")
        return False


async def main():
    """Run all sanity checks."""
    print("Starting V2 Multi-Agent Sanity Check")
    print("=" * 50)
    
    tests = [
        test_config,
        test_llm_connection,
        test_embeddings,
        test_vector_store
    ]
    
    results = []
    for test in tests:
        result = await test()
        results.append(result)
    
    print("\n" + "=" * 50)
    print("Sanity Check Results:")
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"✅ All tests passed ({passed}/{total})")
        print("🎉 V2 system is ready!")
    else:
        print(f"❌ {total - passed} tests failed ({passed}/{total})")
        print("🔧 Please check configuration and API keys")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
