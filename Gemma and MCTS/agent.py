import json
import asyncio
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData
from mcts_simple import MCTS
from mcts_pokemon import mcts_pokemon
from poke_env.battle.move import Move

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
            #To guess the opponent's move when it is unknown
            self.fallback_moves_map = {
                "NORMAL": ["doubleedge", "hypervoice"],
                "FIRE": ["flareblitz", "flamethrower"],
                "WATER": ["liquidation", "surf"],
                "ELECTRIC": ["wildcharge", "thunderbolt"],
                "GRASS": ["seedbomb", "energyball"],
                "ICE": ["iciclecrash", "icebeam"],
                "FIGHTING": ["closecombat", "focusblast"],
                "POISON": ["gunkshot", "sludgebomb"],
                "GROUND": ["earthquake", "earthpower"],
                "FLYING": ["bravebird", "hurricane"],
                "PSYCHIC": ["zenheadbutt", "psychic"],
                "BUG": ["lunge", "bugbuzz"],
                "ROCK": ["stoneedge", "powergem"],
                "GHOST": ["poltergeist", "shadowball"],
                "DRAGON": ["outrage", "dragonpulse"],
                "DARK": ["crunch", "darkpulse"],
                "STEEL": ["ironhead", "flashcannon"],
                "FAIRY": ["playrough", "moonblast"]
            }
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
        
    def get_mcts_scores(self, battle:Battle) -> dict:
        my_active = battle.active_pokemon
        opp_active = battle.opponent_active_pokemon
        my_moves = battle.available_moves
        opp_moves = 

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
    
    def guess_opponent_moves(self, opponent_pokemon) -> list:
        guessed_moves = []
        if not opponent_pokemon or not opponent_pokemon.types:
            return [Move("tackle", gen=8)]
        #Obtain opponent pokemon types
        opponent_pokemon_types = [opponent_pokemon_type.name.upper() for opponent_pokemon_type in opponent_pokemon.types if opponent_pokemon_type]
        #Add moves based on types
        for type_name in opponent_pokemon_types:
            if type_name in self.fallback_moves_map:
                for move_id in self.fallback_moves_map[type_name]:
                    guessed_moves.append(Move(move_id, gen=8))
        #In a Pokemon only has one type, add the normal type moves
        if len(opponent_pokemon_types == 1) and opponent_pokemon_types[0] != "NORMAL":
            for move_id in self.fallback_moves_map["NORMAL"]:
                guessed_moves.append(Move(move_id, gen=8)) 
        return guessed_moves[:4]

    def create_prompt(self, battle:Battle) -> str:
        my_active = battle.active_pokemon
        opp_active = battle.opponent_active_pokemon
        if opp_active:
            opponent_pokemon_info = f"Opponent_pokemon (HP: {opp_active.current_hp_fraction * 100:.1f}%)"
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
                effectiveness = self.calculate_type_effectiveness(move, opp_active)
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
                stab = 1.5 if move.type in my_active.types else 1.0
                real_power = int(move.base_power * stab)
                print(real_power)   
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
                switch_advantage_score = self.calculate_switch_advantages(pkmn, opp_active)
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
                "your_pokemon": "{my_active.species} (HP: {my_active.current_hp_fraction * 100:.1f}%)",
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