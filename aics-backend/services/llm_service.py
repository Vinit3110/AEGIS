"""
AICS Unified LLM Service.
Handles rate-limits, model tiering (8b vs 70b), semantic caching,
and graceful try/except model fallback routing.
"""
import json
import asyncio
from typing import Dict, Any, Optional, Type
from datetime import datetime

from pydantic import BaseModel
import aiosqlite
import numpy as np

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langchain_core.prompt_values import PromptValue

from config import settings
from services import embeddings
from core import database

class LLMService:
    def __init__(self):
        # Models Definition
        self._cache_initialized = False
        self.groq_8b = None
        self.groq_70b = None
        if getattr(settings, "GROQ_API_KEY", ""):
            self.groq_8b = ChatGroq(model="llama-3.1-8b-instant", api_key=settings.GROQ_API_KEY)
            self.groq_70b = ChatGroq(model="llama-3.3-70b-versatile", api_key=settings.GROQ_API_KEY)
            
        self.openrouter_fallback = None
        if getattr(settings, "OPENROUTER_API_KEY", ""):
            self.openrouter_fallback = ChatOpenAI(
                model="mistralai/mistral-7b-instruct", 
                api_key=settings.OPENROUTER_API_KEY, 
                base_url="https://openrouter.ai/api/v1"
            )
            
        self.ollama_local = ChatOllama(model="llama3.2:3b", base_url=getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434"))
        
    async def _init_db_cache(self):
        if self._cache_initialized:
            return
        if not database._db_conn:
            return
        await database._db_conn.execute("""
            CREATE TABLE IF NOT EXISTS llm_semantic_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_embedding BLOB,
                response TEXT,
                created_at TEXT
            )
        """)
        await database._db_conn.commit()
        self._cache_initialized = True

    async def _get_from_semantic_cache(self, user_prompt: str) -> Optional[str]:
        # Embed the prompt string
        query_vec = embeddings.embed([user_prompt])[0]
        
        try:
            if not database._db_conn:
                return None
            async with database._db_conn.execute("SELECT prompt_embedding, response FROM llm_semantic_cache ORDER BY id DESC LIMIT 500") as cursor:
                rows = await cursor.fetchall()
                
                for row in rows:
                    emb_bytes, response = row
                    db_vec = np.frombuffer(emb_bytes, dtype=np.float32)
                    
                    # Cosine similarity
                    similarity = np.dot(query_vec, db_vec)
                    if similarity > 0.95:
                        return response
        except Exception as e:
            pass
        return None

    async def _save_to_semantic_cache(self, user_prompt: str, response: str):
        query_vec = embeddings.embed([user_prompt])[0]
        emb_bytes = query_vec.astype(np.float32).tobytes()
        
        try:
            if not database._db_conn:
                return
            await database._db_conn.execute(
                "INSERT INTO llm_semantic_cache (prompt_embedding, response, created_at) VALUES (?,?,?)",
                (emb_bytes, response, datetime.utcnow().isoformat())
            )
            # Prune cache to 500 rows max — keep only the most recent entries
            await database._db_conn.execute(
                "DELETE FROM llm_semantic_cache WHERE id NOT IN (SELECT id FROM llm_semantic_cache ORDER BY id DESC LIMIT 500)"
            )
            await database._db_conn.commit()
        except Exception:
            pass

    async def generate_structured(
        self, 
        prompt: PromptValue, 
        schema: Type[BaseModel], 
        tier: str = "8b", 
        max_tokens: int = 150, 
        use_cache: bool = True
    ) -> Optional[BaseModel]:
        """
        Executes a LangChain PromptValue with structured output.
        Handles semantic caching and explicit `try/except` model routing.
        """
        
        # Extrapolate flat string for semantic cache
        prompt_str = prompt.to_string()
        
        if use_cache:
            await self._init_db_cache()
            cached = await self._get_from_semantic_cache(prompt_str)
            if cached:
                try:
                    return schema.model_validate_json(cached)
                except Exception:
                    pass  # JSON decode error, regenerate
                    
        # Select Primary Model by Tier
        primary_model = self.groq_70b if tier == "70b" and self.groq_70b else self.groq_8b
        if not primary_model:
            primary_model = self.openrouter_fallback or self.ollama_local

        # Build fallback chain
        models_to_try = []
        # Safely bind kwargs only for remote providers
        if primary_model == self.ollama_local:
            models_to_try.append(primary_model)
        else:
            models_to_try.append(primary_model.bind(max_tokens=max_tokens))
        
        if self.openrouter_fallback and primary_model != self.openrouter_fallback:
            models_to_try.append(self.openrouter_fallback.bind(max_tokens=max_tokens))
            
        if primary_model != self.ollama_local and self.openrouter_fallback != self.ollama_local:
            models_to_try.append(self.ollama_local)
            
        MAX_RETRIES = getattr(settings, "LLM_MAX_RETRIES", 3)
        
        for attempt in range(MAX_RETRIES):
            for model in models_to_try:
                try:
                    if model == self.ollama_local:
                        print("[LLMService] ⚠️ Hitting local Ollama node. External keys missing or exhausted.")
                        
                    structured_llm = model.with_structured_output(schema)
                    result = await structured_llm.ainvoke(prompt)
                    
                    if use_cache and result:
                        await self._save_to_semantic_cache(prompt_str, result.model_dump_json())
                    
                    return result
                except Exception as e:
                    print(f"[LLMService] Model query failed: {e}")
                    # Try next model in sequence
                    continue
            
            # If all models fail, back off
            if attempt < MAX_RETRIES - 1:
                print(f"[LLMService] Attempt {attempt+1}/{MAX_RETRIES} failed across all models. Retrying...")
                await asyncio.sleep(1)
            
        print("[LLMService] Exhausted resources. Returning None.")
        return None

# Global Singleton
llm = LLMService()
