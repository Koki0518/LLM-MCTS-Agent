# Knowledge Distillation

## Synthetic Data Generation -> Probably don't use
- I initially considered using ChatGPT and other models, 
but given the OpenAI terms and conditions that restrict use 
of competing models, I decided to use Google Gemini, 
which has a clean license and a highly compatible model 
structure, as the training model and will use it to distill 
knowledge into Gemma.

## Learn basic rules such as type compatibility, weather, and characteristics.
- Relying on AI learning for general rules like type compatibility and weather calculations leaves the risk of hallucination. 
Therefore, rather than forcing AI to learn these rules, I use internal functions in the poke-env environment library to perform programmatic calculations. 
The results of these calculations are passed to the prompt, providing a hybrid approach that assists Gemma's reasoning.


---
### Ver1
- Improved but there're several hallucinations.

**Code(agent.py)**
```
import json
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData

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
            self.gen_data = GenData.from_gen(8)
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def calculate_type_effectiveness(self, move, opponent_pokemon)->float:
        if move.category.name == "STATUS":
            return 1.0
        if opponent_pokemon is None or not opponent_pokemon.types:
            return 1.0
        multiplier = 1.0
        for def_type in opponent_pokemon.types:
            multiplier *= move.type.damage_multiplier( #Returns the damage multiplier associated with a given type or move on this pokemon
                def_type,
                type_chart = self.gen_data.type_chart
            ) 
        return multiplier

    def choose_move(self, battle:Battle):
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        #print(f"\n[DEBUG] Raw LLM Response: {response}")
        #Chooose Moves based on reponse 
        if response:
            try:
                #Remove Markdown
                clean_text = response.replace("```json", "").replace("``` ", "").strip()
                decision = json.loads(clean_text)
                if "output" in decision:
                    decision = decision["output"]
                reasoning = decision.get("reasoning")
                if reasoning:
                    print(f"\n[LLM Reasoning]: {reasoning}")
                action = decision.get("action")
                move_map = {self.normalize(i.id): i for i in battle.available_moves}
                switch_map = {self.normalize(s.species): s for s in battle.available_switches}
                #Attack
                if action == "attack":
                    attack_info = decision.get("attack", {})
                    if attack_info is None: attack_info = {}
                    move_id = attack_info.get("move_id")
                    if move_id:
                        target_move = move_map.get(self.normalize(move_id))
                        if target_move:
                            print(f"[Action]: Attack with {target_move.id}")
                            return self.create_order(target_move)
                        else:
                            print(f"Move '{move_id}' not found in available moves")
                    return self.choose_max_damage(battle)
                #Switch
                elif action == "switch":
                    switch_info = decision.get("switch", {})
                    if switch_info is None: switch_info = {}
                    pokemon_name = switch_info.get("pokemon")
                    if pokemon_name:
                        target_pokemon = switch_map.get(self.normalize(pokemon_name))
                        if target_pokemon:
                            print(f"[Action]: Switch to {pokemon_name}")
                            return self.create_order(target_pokemon)
                        else:
                            print(f"Pokemon '{pokemon_name}' not found in switches")
                    return self.choose_random_move(battle)

            except json.JSONDecodeError as e:
                print(f"JSON Decode Error: {e}")
            except Exception as e:
                print(f"Unexpected Error: {e}")
        return self.choose_max_damage(battle)    

    # Helper method to normalize strings (removing spaces, dashes, lowercase)               
    def normalize(self, s: str) -> str:
        return s.lower().replace("-", "").replace(" ", "")

    def create_prompt(self, battle:Battle) -> str:
        active = battle.active_pokemon
        opponent = battle.opponent_active_pokemon
        if opponent:
            opponent_pokemon_info = f"{opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%)"
        else:
            opponent_pokemon_info = "Unknown"
        #Weather information
        weather_info = battle.weather.name if battle.weather else "None"
        #Field information
        field_info = battle.fields if battle.fields else "None"
        available_moves_info = ""
        if battle.available_moves:
            move_descriptions = []
            for move in battle.available_moves:
                effectiveness = self.calculate_type_effectiveness(move, opponent)
                effectiveness_text = ""
                if effectiveness >= 2.0:
                    effectiveness_text = f"[Super-effective (x{effectiveness})]"
                elif effectiveness == 0.0:
                    effectiveness_text = f"[No effect (x{effectiveness})]"
                elif effectiveness <=  0.5:
                    effectiveness_text = f"[Not very effective (x{effectiveness})]"
                else:
                    effectiveness_text = f"[Normal (x{effectiveness})]"
                #STAB: If a Pokémon uses a damaging move that has the same type as one of that Pokémon's types, the move's damage is increased by ×1.5
                stab = 1.5 if move.type in active.types else 1.0
                real_power = int(move.base_power * stab)   
                desc = (
                    f"- {move.id} ("
                    f" Type: {move.type.name}, "
                    f" BP: {move.base_power}, "
                    f" Real Power: {real_power}, "
                    f" Acc: {move.accuracy}, "
                    f" PP: {move.current_pp}/{move.max_pp}, " 
                    f" Cat: {move.category.name}, " 
                    f" Effectiveness: {effectiveness_text})"
                )       
                move_descriptions.append(desc)
            available_moves_info = "\n".join(move_descriptions)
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
                "opponent_pokemon": "{opponent_pokemon_info}",
                "battle_condition":{{
                    "weather": "{weather_info}",
                    "field": "{field_info}"
                }},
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
                    "action": "attack | switch",
                    "attack": {{
                        "move_id":"string | null"
                    }},
                    "switch":{{
                        "pokemon":"string | null"
                    }}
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
```

**terminal**
```
PS C:\Users\kirib\OneDrive\デスクトップ\ドキュメント\essex final project> & C:/Users/kirib/AppData/Local/Microsoft/WindowsApps/python3.13.exe "c:/Users/kirib/OneDrive/デスクトップ/ドキュメント/essex final project/25-26_CE301_kiriyama_koki/Code/main.py"
Using Local Model from c:\Users\kirib\OneDrive\デスクトップ\ドキュメント\essex final project\25-26_CE301_kiriyama_koki\Gemma\gemma-3-4b-it-q4_0.gguf
llama_context: n_ctx_per_seq (4096) < n_ctx_train (131072) -- the full capacity of the model will not be utilized
llama_kv_cache_unified_iswa: using full-size SWA cache (ref: https://github.com/ggml-org/llama.cpp/pull/13194#issuecomment-2868343055)
Gemma successfully loaded
Initialisation successful.

[LLM Reasoning]: Chimchar is a Fire-type Pokemon, and Torchic is also a Fire-type Pokemon. Fire-type moves are super effective against Fire-type opponents. Since Chimchar has no moves that are particularly advantageous, I will use Substitute to potentially set up a status condition or switch to a more advantageous Pokemon.
[Action]: Switch to charmander

[LLM Reasoning]: Torchic is a Fire-type, and Charmander is a Fire-type. Fire-on-Fire is not very effective, giving Charmander a 50% chance to hit hard. Dragondance is a Dragon-type move, which is super effective against Fire-type Pokemon. However, it's a status move, which could be risky. Protect is a safe move that doesn't risk anything. Firepunch has low effectiveness. Willowisp is a status move, but it doesn't do much damage. Given the type matchup and the potential for a strong attack, I will use Dragondance to maximize damage. Since the move has a chance to inflict a status condition, it's a reasonable risk to take.
[Action]: Attack with dragondance

[LLM Reasoning]: Torchic is a Fire-type, and Charmander is a Fire-type. Fire is super effective against Fire. Dragondance has a decent base power, but its effectiveness is only Normal. Firepunch has a lower power but is more reliable. Willowisp is a status move, which could be useful, but it's not the most effective attack. Given the type matchup, Firepunch is the best option. Protecting would be a defensive strategy, but it doesn't address the immediate threat of Torchic's attacks. Switching to Chimchar would be a valid option, but it would require a new move selection.
Unexpected Error: 'str' object has no attribute 'get'

[LLM Reasoning]: My opponent, Torchic, is a Fire-type Pokemon. Charmander is a Fire-type Pokemon, so this is a super effective matchup. I should use a move with high power to maximize damage. Firepunch has a decent power and is available. Willowisp is a status move, but it doesn't deal much damage. Protect is a defensive move, which isn't optimal in this situation. Dragondance is a Dragon-type move, which is not effective against Fire. Therefore, I will use Firepunch.
[Action]: Attack with firepunch

[LLM Reasoning]: My opponent, Torchic, is a Fire-type Pokemon. Charmander is a Fire-type Pokemon, so this is a super effective matchup. I should use a move that maximizes damage. Firepunch has the highest base power of the available moves. Willowisp is a status move and Protect is a defensive move. Dragondance is a Dragon-type move, which is not effective against Fire. Therefore, I will use Firepunch to maximize damage.
[Action]: Attack with firepunch

[LLM Reasoning]: My opponent, Torchic, is a Fire-type Pokemon. Charmander is a Fire-type Pokemon, so this is a super effective matchup. I should use a powerful Fire-type move to maximize damage. Firepunch has the highest base power of the available moves. Since it's a physical move, I'll use it. Protect is a defensive move and doesn't contribute to dealing damage. Dragondance is a Dragon-type move, which is ineffective against Fire. Willowisp is a status move, which doesn't deal damage.
[Action]: Attack with firepunch

[LLM Reasoning]: My opponent, Torchic, is very low on health. Fire attacks will be highly effective against it. Dragondance is a good option, but it has a low accuracy. Firepunch has a high power and good accuracy. Willowisp is a status move, which isn't ideal when Torchic is so low on health. I will use Firepunch to maximize damage and quickly defeat Torchic.
[Action]: Attack with firepunch

[LLM Reasoning]: Both Pokemon are Charmander, so a Fire-type move will be effective. Since my opponent's HP is full, I should use a move that deals significant damage. Firepunch has a decent power and is available. Willowisp is a status move and doesn't offer a significant advantage in this situation. Protect is a defensive move and doesn't contribute to winning the battle.    
[Action]: Attack with firepunch

[LLM Reasoning]: Both Pokemon are Charmander, so a Fire-type move will be effective. Firepunch has a decent power and is available. Protect is a viable option to stall, but attacking is preferable to deal damage. Willowisp is a status move, but it's less effective than Firepunch.
[Action]: Attack with firepunch
```

---
### Ver2
- Changed prompt and some codes. Now Gemma can choose appropriate moves based on type effectiveness.
However, there's still some hallucinations about pokemon type. 

**Code(agent.py)**

```
import json
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData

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
            self.gen_data = GenData.from_gen(8)
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def calculate_type_effectiveness(self, move, opponent_pokemon)->float:
        if move.category.name == "STATUS":
            return 1.0
        if opponent_pokemon is None or not opponent_pokemon.types:
            return 1.0
        multiplier = 1.0
        for def_type in opponent_pokemon.types:
            multiplier *= move.type.damage_multiplier( #Returns the damage multiplier associated with a given type or move on this pokemon
                def_type,
                type_chart = self.gen_data.type_chart
            ) 
        return multiplier

    def choose_move(self, battle:Battle):
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        #print(f"\n[DEBUG] Raw LLM Response: {response}")
        #Chooose Moves based on reponse 
        if response:
            try:
                #Remove Markdown
                clean_text = response.replace("```json", "").replace("``` ", "").strip()
                decision = json.loads(clean_text)
                if "output" in decision:
                    decision = decision["output"]
                reasoning = decision.get("reasoning")
                if reasoning:
                    print(f"\n[LLM Reasoning]: {reasoning}")
                action = decision.get("action")
                move_map = {self.normalize(i.id): i for i in battle.available_moves}
                switch_map = {self.normalize(s.species): s for s in battle.available_switches}
                #Attack
                if action == "attack":
                    attack_info = decision.get("attack")
                    move_id = None
                    if isinstance(attack_info, dict):
                        move_id = attack_info.get("move_id")
                    elif isinstance(attack_info, str):
                        move_id = attack_info
                    if move_id:
                        target_move = move_map.get(self.normalize(move_id))
                        if target_move:
                            print(f"[Action]: Attack with {target_move.id}")
                            return self.create_order(target_move)
                        else:
                            print(f"Move '{move_id}' not found in available moves")
                    return self.choose_max_damage(battle)
                #Switch
                elif action == "switch":
                    switch_info = decision.get("switch")
                    pokemon_name = None
                    if isinstance(switch_info, dict):
                        pokemon_name = switch_info.get("pokemon")
                    elif isinstance(switch_info, str):
                        pokemon_name = switch_info
                    if pokemon_name:
                        target_pokemon = switch_map.get(self.normalize(pokemon_name))
                        if target_pokemon:
                            print(f"[Action]: Switch to {pokemon_name}")
                            return self.create_order(target_pokemon)
                        else:
                            print(f"Pokemon '{pokemon_name}' not found in switches")
                    return self.choose_random_move(battle)

            except json.JSONDecodeError as e:
                print(f"JSON Decode Error: {e}")
            except Exception as e:
                print(f"Unexpected Error: {e}")
        return self.choose_max_damage(battle)    

    # Helper method to normalize strings (removing spaces, dashes, lowercase)               
    def normalize(self, s: str) -> str:
        return s.lower().replace("-", "").replace(" ", "")

    def create_prompt(self, battle:Battle) -> str:
        active = battle.active_pokemon
        opponent = battle.opponent_active_pokemon
        if opponent:
            opponent_pokemon_info = f"{opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%)"
            opponent_types = "/".join([t.name for t in opponent.types])
            opponent_pokemon_info += f" [Type: {opponent_types}]"
        else:
            opponent_pokemon_info = "Unknown"
        #Weather information
        weather_info = battle.weather.name if battle.weather else "None"
        #Field information
        field_info = battle.fields if battle.fields else "None"
        available_moves_info = ""
        if battle.available_moves:
            move_descriptions = []
            for move in battle.available_moves:
                effectiveness = self.calculate_type_effectiveness(move, opponent)
                effectiveness_text = ""
                if effectiveness >= 2.0:
                    effectiveness_text = f"[EXCELLENT / SUPER-EFFECTIVE (x{effectiveness})]"
                elif effectiveness == 0.0:
                    effectiveness_text = f"[USELESS / NO EFFECT (x0)]"
                elif effectiveness <=  0.5:
                    effectiveness_text = f"[BAD / NOT VERY EFFECTIVE (x{effectiveness})]"
                else:
                    effectiveness_text = f"[Normal (x{effectiveness})]"
                #STAB: If a Pokémon uses a damaging move that has the same type as one of that Pokémon's types, the move's damage is increased by ×1.5
                stab = 1.5 if move.type in active.types else 1.0
                real_power = int(move.base_power * stab)   
                desc = (
                    f"- {move.id} ("
                    f" Type: {move.type.name}, "
                    f" Real Power: {real_power}, "
                    f" BP: {move.base_power}, "
                    f" Acc: {move.accuracy}, "
                    f" PP: {move.current_pp}/{move.max_pp}, " 
                    f" Cat: {move.category.name}, " 
                    f" Effectiveness: {effectiveness_text})"
                )       
                move_descriptions.append(desc)
            available_moves_info = "\n".join(move_descriptions)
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

        [CRITICAL INSTRUCTIONS]
        1. LOOK AT THE "Effectiveness" FIELD for each move.
            - If it says "USELESS" or "NO EFFECT", DO NOT USE THAT MOVE.
            - If it says "BAD" or "NOT VERY EFFECTIVE", AVOID USING THEM AS MUCH AS POSSIBLE AND PRIORITISE "EXCELLENT" or "SUPER-EFFECTIVE" MOVES.
            - If it says "EXCELLENT" or "SUPER-EFFECTIVE", PRIORTIZE THAT MOVE.
        2. TYPE MATCHUP RULES (OVERRIDE YOUR MEMORY):
            EXAMPLE:
            - FIRE vs FIRE = BAD (x0.5)
            - WATER vs WATER = BAD (x0.5)
            - GRASS vs GRASS = BAD (x0.5)
            - ELECTRIC vs GROUND = USELESS (x0)

        {{
            "task": "pokemon_battle_analysis",
            "description": "Analyse the current battle state based on type matchups and stats, then decide the optimal move.",
            
            "input_data": {{
                "your_pokemon": "{active.species} (HP: {active.current_hp_fraction * 100:.1f}%)",
                "opponent_pokemon": "{opponent_pokemon_info}",
                "battle_condition":{{
                    "weather": "{weather_info}",
                    "field": "{field_info}"
                }},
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
                    "action": "attack | switch",
                    "attack": {{
                        "move_id":"string | null"
                    }},
                    "switch":{{
                        "pokemon":"string | null"
                    }}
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
```
**terminal**

```
[LLM Reasoning]: My opponent is also a Charmander, and we are both at full health. 
Fire is effective against Fire, so I should use a move that maximizes damage. 
Firepunch has a low effectiveness of BAD, so I will avoid it. 
Willowisp is a status move and doesn't deal damage, so I will avoid it. 
Dragondance is a status move and doesn't deal damage, so I will avoid it. 
Protect is a status move and doesn't deal damage, so I will avoid it. 
Since I need to deal damage, I will use Firepunch. 
[Action]: Attack with firepunch
```

---
### Ver3
- Success

**Code(agent.py)**

```
import json
import asyncio
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData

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
            self.gen_data = GenData.from_gen(8)
            print("Initialisation successful.")
        except (ValueError, ConnectionError) as e:
            print(f"Initialisation failed: {e}")
            raise
    
    def calculate_type_effectiveness(self, move, opponent_pokemon)->float:
        if move.category.name == "STATUS":
            return 1.0
        if opponent_pokemon is None or not opponent_pokemon.types:
            return 1.0
        multiplier = 1.0
        for def_type in opponent_pokemon.types:
            multiplier *= move.type.damage_multiplier( #Returns the damage multiplier associated with a given type or move on this pokemon
                def_type,
                type_chart = self.gen_data.type_chart
            ) 
        return multiplier
    
    
    def calculate_switch_advantages(self, my_pokemon, opponent_pokemon) -> str:
        if not opponent_pokemon or not opponent_pokemon.types:
            return "Neutral"
        #Since Pokemon can have a maximum of two types, I need to calculate the compatibility of both types against the opponent's type
        pokemon_type_multiplier = 0.0
        for my_type in my_pokemon.types:
            multiplier = 1.0
            for def_type in opponent_pokemon.types:
                multiplier *= my_type.damage_multiplier(
                    def_type,
                    type_chart = self.gen_data.type_chart
                )
                if multiplier > pokemon_type_multiplier:
                    pokemon_type_multiplier = multiplier
        if pokemon_type_multiplier >= 2.0:
                    return f"[EXCELLENT / My type is SUPER-EFFECTIVE (x{pokemon_type_multiplier})]"
        elif pokemon_type_multiplier <=  0.5:
            return f"[BAD / My type is NOT VERY EFFECTIVE (x{pokemon_type_multiplier})]"
        else:
            return "Neutral"


    async def choose_move(self, battle:Battle):
        prompt = self.create_prompt(battle)
        response = await asyncio.to_thread(self.llm_agent.generate_text, prompt)
        #print(f"\n[DEBUG] Raw LLM Response: {response}")
        #Chooose Moves based on reponse 
        if response:
            try:
                #Remove Markdown
                clean_text = response.replace("```json", "").replace("``` ", "").strip()
                decision = json.loads(clean_text)
                if "output" in decision:
                    decision = decision["output"]
                reasoning = decision.get("reasoning")
                if reasoning:
                    print(f"\n[LLM Reasoning]: {reasoning}")
                action = decision.get("action")
                move_map = {self.normalize(i.id): i for i in battle.available_moves}
                switch_map = {self.normalize(s.species): s for s in battle.available_switches}
                #Attack
                if action == "attack":
                    attack_info = decision.get("attack")
                    move_id = None
                    if isinstance(attack_info, dict):
                        move_id = attack_info.get("move_id")
                    elif isinstance(attack_info, str):
                        move_id = attack_info
                    if move_id:
                        target_move = move_map.get(self.normalize(move_id))
                        if target_move:
                            print(f"[Action]: Attack with {target_move.id}")
                            return self.create_order(target_move)
                        else:
                            print(f"Move '{move_id}' not found in available moves")
                    return self.choose_max_damage(battle)
                #Switch
                elif action == "switch":
                    switch_info = decision.get("switch")
                    pokemon_name = None
                    if isinstance(switch_info, dict):
                        pokemon_name = switch_info.get("pokemon")
                    elif isinstance(switch_info, str):
                        pokemon_name = switch_info
                    if pokemon_name:
                        target_pokemon = switch_map.get(self.normalize(pokemon_name))
                        if target_pokemon:
                            print(f"[Action]: Switch to {pokemon_name}")
                            return self.create_order(target_pokemon)
                        else:
                            print(f"Pokemon '{pokemon_name}' not found in switches")
                    return self.choose_random_move(battle)

            except json.JSONDecodeError as e:
                print(f"JSON Decode Error: {e}")
            except Exception as e:
                print(f"Unexpected Error: {e}")
        return self.choose_max_damage(battle)    

    # Helper method to normalize strings (removing spaces, dashes, lowercase)               
    def normalize(self, s: str) -> str:
        return s.lower().replace("-", "").replace(" ", "")

    def create_prompt(self, battle:Battle) -> str:
        active = battle.active_pokemon
        opponent = battle.opponent_active_pokemon
        if opponent:
            opponent_pokemon_info = f"Opponent_pokemon (HP: {opponent.current_hp_fraction * 100:.1f}%)"
        else:
            opponent_pokemon_info = "Unknown"
        #Weather information
        weather_info = battle.weather.name if battle.weather else "None"
        #Field information
        field_info = battle.fields if battle.fields else "None"
        available_moves_info = ""
        if battle.available_moves:
            move_descriptions = []
            for move in battle.available_moves:
                effectiveness = self.calculate_type_effectiveness(move, opponent)
                effectiveness_text = ""
                if effectiveness >= 2.0:
                    effectiveness_text = f"[EXCELLENT / SUPER-EFFECTIVE (x{effectiveness})]"
                elif effectiveness == 0.0:
                    effectiveness_text = f"[USELESS / NO EFFECT (x0)]"
                elif effectiveness <=  0.5:
                    effectiveness_text = f"[BAD / NOT VERY EFFECTIVE (x{effectiveness})]"
                else:
                    effectiveness_text = f"[Normal (x{effectiveness})]"
                #STAB: If a Pokémon uses a damaging move that has the same type as one of that Pokémon's types, the move's damage is increased by ×1.5
                stab = 1.5 if move.type in active.types else 1.0
                real_power = int(move.base_power * stab)   
                desc = (
                    f"- {move.id} ("
                    f" Power: {real_power}, "
                    f" Acc: {move.accuracy}, "
                    f" PP: {move.current_pp}/{move.max_pp}, " 
                    f" Cat: {move.category.name}, " 
                    f" Effectiveness: {effectiveness_text})"
                )       
                move_descriptions.append(desc)
            available_moves_info = "\n".join(move_descriptions)
        else:
            available_moves_info += "- None (Must switch or use an item)"

        available_switches_info = ""
        if battle.available_switches:
            available_switches = []
            for pkmn in battle.available_switches:
                switch_advantage_score = self.calculate_switch_advantages(pkmn, opponent)
                info = (
                    f"- {pkmn.species} ("
                    f" HP: {pkmn.current_hp_fraction * 100:.1f}%, "
                    f" Switch Advantage: {switch_advantage_score}"
                    f")"
                )
                available_switches.append(info)
            available_switches_info = "\n".join(available_switches)
        else:
            available_switches_info += "- None"
        
        #IBM Style
        prompt = f"""
        
        You are a strategic Pokemon battle AI. Your task is to analyze the battle state and output the optimal move.

        IMPORTANT:
            - Output MUST be a single valid JSON object
            - Do NOT include explanations outside JSON
            - Do NOT use markdown

        [CRITICAL INSTRUCTIONS]
        1. DO NOT USE EXTERNAL KNOWLEDGE. Ignore Pokemon types (e.g. Fire, Water).
        2. ONLY LOOK AT "Effectiveness" and "Switch Advantage".
        3. SELECTION LOGIC (ATTACK vs SWITCH):
            - STEP 1: Check your "available_moves". If you have a move with "EXCELLENT" or "Normal" Effectiveness, YOU MUST ATTACK. Do NOT switch.
            - STEP 2: If ALL your available moves are "BAD" or "USELESS", you are at a disadvantage. Now check your "available_switches".
            - STEP 3: If a reserve Pokemon has an "EXCELLENT" Switch Advantage, YOU MUST SWITCH to that Pokemon to gain an advantage.
            - STEP 4: If no reserve Pokemon has an "EXCELLENT" advantage, stay and ATTACK with the highest "Power" move that is not "USELESS".

        {{
            "task": "pokemon_battle_analysis",
            "description": "Analyse the current battle state based on type matchups and stats, then decide the optimal move.",
            
            "input_data": {{
                "your_pokemon": "{active.species} (HP: {active.current_hp_fraction * 100:.1f}%)",
                "opponent_pokemon": "{opponent_pokemon_info}",
                "battle_condition":{{
                    "weather": "{weather_info}",
                    "field": "{field_info}"
                }},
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
                    "action": "attack | switch",
                    "attack": {{
                        "move_id":"string | null"
                    }},
                    "switch":{{
                        "pokemon":"string | null"
                    }}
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
```

**terminal**

```
[LLM Reasoning]: My available moves have no excellent effectiveness. I need to consider switching. Charmander has a bad switch advantage, and Chimchar also has a bad switch advantage. Since no reserve Pokemon has an excellent switch advantage, I will attack with the highest power move that is not useless. Flamecharge is the only available move with power.
[Action]: Attack with flamecharge

[LLM Reasoning]: My available moves have 'BAD' effectiveness. I need to consider switching. Charmander has 'BAD' switch advantage, and Chimchar also has 'BAD' switch advantage. Since no Pokemon has an 'EXCELLENT' switch advantage, I will attack with the highest power move that is not 'USELESS'. Flamecharge is the only available move.
[Action]: Attack with flamecharge

[LLM Reasoning]: My available moves have 'BAD' effectiveness. I need to consider switching. Charmander has a 'BAD' switch advantage, so switching is not beneficial. Therefore, I will attack with the move that has the highest power and is not 'USELESS'. Flamecharge has the highest power (75) and is not 'USELESS'.
[Action]: Attack with flamecharge
```

































```



