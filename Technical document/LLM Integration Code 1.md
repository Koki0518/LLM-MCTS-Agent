# agent.py class 

```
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
            self.llm_agent = llm_connection(llm='gemini-2.5-flash')
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def choose_move(self, battle:Battle):
        #To avoid API limits, wait 5 seconds
        time.sleep(5)
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        print(response)
        #Chooose Moves based on reponse 
        if response:
            if "ACTION-SWITCH" in response:
                if battle.available_switches:
                    return self.choose_random_move(battle)
                else:
                    return self.choose_max_damage(battle)
            if "ACTION-ATTACK" in response:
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
        Your pokemon: {active.species} (HP: {active.current_hp_fraction * 100:.1f}%)
        Opponment pokemon: {opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%)

        [Available moves]
        {available_moves_info}

        [Available switches]
        {available_switches_info}

        [Instructrion]
        1. Think step-by-step about the strategy.
        2. Then, respond your final decision in the exact format below:

        If you decide to attack: 
        ACTION-ATTACK

        If you decide to switch:
        ACTION-SWITCH
        """
        return prompt
    
    def choose_max_damage(self, battle:Battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)
```

---
## Reflection and Challenges
 - I added time.sleep(5) to avoid API limits. Otherwise, it gets an error.
 - Turned off safety settings
    - Words like 'attack' may trigger AI safety filters.
 - Changed prompt for passing to gemini
    - Added detailed explanation
    - Used ACTION-ATTACK and ACTION-SWITCH

- **I could successfuly integrate LLM to the agent, however, it lost to an opponent using the same pokemon team**
    - The reason for losing against the same Pokemon is probably because the opponent always confidently uses the strongest moves, current LLM agent chose slightly more conservative actions (like switching) for reasoning purposes, which may have caused it to lose the damage race. Besides, the timing when the agent changed the pokemon was not the best.
    - However, the thought process is very advanced and human-like for an AI agent. A simple MaxDamagePlayer just keeps attacking until it dies, but LLM agent has a survival strategy.]

--- 
## Next Goal 
- MCTS
- Implementing a dual-role internal dialogue system (Analyst & Strategist) 
- ICRL-inspired self-reflection mechanism that generates post-battle analyses for adaptive improvement without external rewards.
