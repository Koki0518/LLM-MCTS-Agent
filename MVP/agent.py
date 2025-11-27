import asyncio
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
            self.llm_agent = llm_connection(llm='gemini-2.5-flash')
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def choose_move(self, battle:Battle):
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        #Chooose Moves based on reponse 
        if response:
            if "switch" in response.lower():
                if battle.available_switches:
                    return self.choose_random_move(battle)
                else:
                    return self.choose_max_damage(battle)
            if "attack" in response.lower():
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
        
        prompt = f"""
        You're a pokemon trainer. Analyze the below information and determine the optimal actions to achieve victory in a pokemon battle.

        [Current situation]
        Your pokemon: {active.species} (HP: {active.current_hp_fraction * 100:.1f}%, Status: {active.status.name if active.status else 'None'})
        Opponment pokemon: {opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%, Status: {opponent.status.name if opponent.status else 'None'})

        [Available moves]
        {available_moves_info}

        [Available switches]
        {available_switches_info}

        Based on those information, Decide whether to attack or switch, and return only one of the following word: 
        - If you decide to attack: "attack"
        - If you decide to switch: "switch"
        """
        return prompt
    
    def choose_max_damage(self, battle:Battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)