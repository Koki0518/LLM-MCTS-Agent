import asyncio
from poke_env.player import Player
from poke_env import AccountConfiguration

try:
    from llmConnection import LLMConnection as llm_connection
except ImportError:
    print("LLMConnection.py cannot be found.")
    exit()
    
    
class agent(Player):
    #*args and **kwargs allow functions to accept a unknown number of arguments
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.llm_agent = llm_connection(llm='gemini-2.5-flash')
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def choose_move(self, battle):
        prompt = self.create_prompt(battle)
        response = self.llm_conncection.generate_text(prompt)
        if response:
    
    def create_prompt(self, battle) -> str: