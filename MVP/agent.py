import asyncio
from poke_env.player import Player
from poke_env import AccountConfiguration

try:
    from llmConnection import llmConnectionnt as llm_connection
except ImportError:
    print("LLMConnection.py cannot be found.")
    exit()
    
    
class agent(Player):