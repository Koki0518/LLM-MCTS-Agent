import asyncio
import time
from poke_env.player import Player
from poke_env.battle import Battle 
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
            self.llm_agent = llm_connection()
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def choose_move(self, battle:Battle):
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        #Chooose Moves based on reponse 
        if response:
            decision = response.strip()
            if decision == "ACTION-SWITCH" and battle.available_switches:
                return self.choose_random_move(battle)
            if decision == "ACTION-ATTACK":
                return self.choose_max_damage(battle)
        return self.choose_max_damage(battle)
    
    def create_prompt(self, battle:Battle) -> str:
        active = battle.active_pokemon
        opponent = battle.opponent_active_pokemon
        available_moves_info = ""
        if battle.available_moves:
            available_moves_info += "\n".join(
                [
                    f"- {move.id} (Type: {move.type.name}, BP: {move.base_power}, Acc: {move.accuracy}, PP: {move.current_pp}/{move.max_pp}, Cat: {move.category.name})"
                    for move in battle.available_moves               
                ]
            )
        else:
            available_moves_info += "- None (Must switch or use an item)"

        available_switches_info = ""
        if battle.available_switches:
            available_switches_info += "\n".join(
                  [f"- {pkmn.species} (HP: {pkmn.current_hp_fraction * 100:.1f}%, Status: {pkmn.status.name if pkmn.status else 'None'})"
                   for pkmn in battle.available_switches]
              )
        else:
            available_switches_info += "- None"
        
        #IBM Style
        prompt = f"""
        
        You are a strategic Pokemon battle AI. Your task is to analyze the battle state and output the optimal move.

        IMPORTANT:
        - Output MUST be a single valid JSON object
        - Do NOT include explanations outside JSON
        - Do NOT use markdown

        {{
            "task": "pokemon_battle_analysis",
            "description": "Analyse the current battle state based on type matchups and stats, then decide the optimal move.",
            
            "input_data": {{
                "your_pokemon": "{active.species} (HP: {active.current_hp_fraction * 100:.1f}%)",
                "opponent_pokemon": "{opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%)",
                "available_moves": [
                    "{available_moves_info}" 
                ],
                "available_switches": [
                    "{available_switches_info}"
                ]
            }},

            "output_requirements": {{
                "schema": {{
                    "reasoning": "string (Explain your strategy step-by-step, considering type effectiveness and risks)",
                    "action": "string (Must be exactly 'attack' or 'switch')",
                    "target": "string (The exact move ID (lowercase, e.g., 'protect') or the pokemon species to switch to)" 
                }},
                "constraints": {{
                    "output_format": "JSON",
                    "include_reasoning": true
                }}
            }}
        }}
        """
        return prompt
    
    def choose_max_damage(self, battle:Battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)