import asyncio
from poke_env.player import Player
from poke_env import AccountConfiguration

try:
    from llmConnection import llmConnectionnt as llm_connection
except ImportError:
    print("LLMConnection.py cannot be found.")
    exit()
    
    
class agent(Player):
    def __init__(self):
        super().__init__()
        try:
            self.llm_agent = llm_connection(llm='gemini-2.5-flash')
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    