#!/usr/bin/env python3
"""
Test script to verify both Gemini and Ollama LLM provider configurations.
"""

import os
from dotenv import load_dotenv

def test_gemini_config():
    """Test Google Gemini configuration."""
    print("=" * 50)
    print("Testing Google Gemini Configuration")
    print("=" * 50)
    
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
        
        google_api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
        if not google_api_key:
            print("✗ GOOGLE_GEMINI_API_KEY not found in environment")
            return False
            
        # Test LLM
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash", 
            temperature=0, 
            google_api_key=google_api_key
        )
        print("✓ Google Gemini LLM initialized successfully")
        
        # Test Embeddings
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001", 
            google_api_key=google_api_key
        )
        print("✓ Google Gemini embeddings initialized successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Google Gemini configuration failed: {e}")
        return False

def test_ollama_config():
    """Test Ollama configuration."""
    print("=" * 50)
    print("Testing Ollama Configuration")
    print("=" * 50)
    
    try:
        from langchain_ollama import ChatOllama, OllamaEmbeddings
        
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = os.getenv("OLLAMA_MODEL", "llama2")
        ollama_embedding_model = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        
        print(f"Base URL: {ollama_base_url}")
        print(f"Chat Model: {ollama_model}")
        print(f"Embedding Model: {ollama_embedding_model}")
        
        # Test LLM
        llm = ChatOllama(
            base_url=ollama_base_url,
            model=ollama_model,
            temperature=0
        )
        print("✓ Ollama LLM initialized successfully")
        
        # Test Embeddings
        embeddings = OllamaEmbeddings(
            base_url=ollama_base_url,
            model=ollama_embedding_model
        )
        print("✓ Ollama embeddings initialized successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Ollama configuration failed: {e}")
        print("Note: Make sure Ollama is running locally and models are pulled")
        return False

def main():
    """Main test function."""
    load_dotenv()
    
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    print(f"Current LLM Provider: {llm_provider}")
    print()
    
    if llm_provider == "gemini":
        success = test_gemini_config()
    elif llm_provider == "ollama":
        success = test_ollama_config()
    else:
        print(f"✗ Unsupported LLM provider: {llm_provider}")
        success = False
    
    print()
    print("=" * 50)
    print("Test Summary")
    print("=" * 50)
    
    if success:
        print(f"✓ {llm_provider.title()} configuration test PASSED")
        print("The doc-rag-mcp-server should work with this configuration.")
    else:
        print(f"✗ {llm_provider.title()} configuration test FAILED")
        print("Please check your environment variables and dependencies.")
    
    print()
    print("To switch providers:")
    print("1. Edit the .env file")
    print("2. Change LLM_PROVIDER to 'gemini' or 'ollama'")
    print("3. Ensure the required environment variables are set")
    print("4. For Ollama, ensure the service is running and models are pulled")

if __name__ == "__main__":
    main()