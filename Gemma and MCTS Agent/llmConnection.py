#An interface class for managing connections to the LLM.
import os
import json
from llama_cpp import Llama

class LLMConnection:
    def __init__(self, gemma_folder="Gemma", llm_path = 'google_gemma-4-E4B-it-Q8_0.gguf'):
        self.llm_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), gemma_folder, llm_path)
        if not os.path.exists(self.llm_path):
            raise FileNotFoundError(f"{self.llm_path} is not found")
        print(f"Using Local Model from {self.llm_path}")
        try:
            self.llm = Llama(
                model_path=self.llm_path,
                n_gpu_layers=-1,
                n_ctx=4096,
                seed=42,
                verbose=False
            )
            print("Gemma successfully loaded")
        except Exception as e:
            print(f"Failed to load Gemma: {e}")
            raise

    def generate_text(self, prompt: str) -> str|None: #Return str or None
        if not self.llm:
            print("model is not initialised")
            return None        
        try:
            response = self.llm.create_chat_completion(
                messages=[
                    {"role":"user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=1000
            )
            return response['choices'][0]['message']['content']
        
        except Exception as e:
            print(f"Error: {e}")
            return None