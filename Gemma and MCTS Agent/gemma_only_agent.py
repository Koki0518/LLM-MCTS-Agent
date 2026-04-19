import json
import asyncio
import logging
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData

try:
    from llmConnection import LLMConnection as llm_connection
except ImportError:
    print("LLMConnection.py cannot be found.")
    exit()
    
    
class gemma_only_agent(Player):
    #*args and **kwargs allow functions to accept a unknown number of arguments
    def __init__(self, *args, **kwargs):
        llm_instance = kwargs.pop("llm_instance", None)
        super().__init__(*args, **kwargs)
        try:
            self.llm_agent = llm_instance if llm_instance else llm_connection()
            self.gen_data = GenData.from_gen(8)
            self.battle_logger = logging.getLogger(__name__)
            self.battle_logger.setLevel(logging.INFO)
            if not self.battle_logger.handlers:
                stream_handler = logging.StreamHandler()
                file_handler = logging.FileHandler("battle_log.txt", mode='a', encoding="utf-8")
                formatter = logging.Formatter('%(message)s')
                stream_handler.setFormatter(formatter)
                file_handler.setFormatter(formatter)
                self.battle_logger.addHandler(stream_handler)
                self.battle_logger.addHandler(file_handler) 
            self.battle_logger.info("Initialisation successful.")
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
        if not battle.available_moves and battle.available_switches:
            return self.create_order(battle.available_switches[0])
        prompt = self.create_prompt(battle)
        if hasattr(self.llm_agent, 'lock'):
            async with self.llm_agent.lock:
                response = await asyncio.to_thread(self.llm_agent.generate_text, prompt)
        else:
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
                    self.battle_logger.info(f"\n[LLM Reasoning (Gemma-Only Agent)]: {reasoning}")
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
                            self.battle_logger.info(f"[Action (Gemma-Only Agent)]: Attack with {target_move.id}")
                            return self.create_order(target_move)
                        else:
                            self.battle_logger.info(f"Move '{move_id}' not found in available moves")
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
                            self.battle_logger.info(f"[Action (Gemma-Only Agent)]: Switch to {pokemon_name}")
                            return self.create_order(target_pokemon)
                        else:
                            self.battle_logger.info(f"Pokemon '{pokemon_name}' not found in switches")
                    return self.choose_random_move(battle)

            except json.JSONDecodeError as e:
                self.battle_logger.error(f"JSON Decode Error: {e}")
            except Exception as e:
                self.battle_logger.error(f"Unexpected Error: {e}")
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
        if not battle.weather:
            weather_info = "None"
        elif hasattr(battle.weather, 'name'):
            weather_info = battle.weather.name
        elif isinstance(battle.weather, dict):
            weather_info = ", ".join([str(k) for k in battle.weather.keys()])
        else:
            weather_info = str(battle.weather)
        #Field information
        if not battle.fields:
            field_info = "None"
        elif isinstance(battle.fields, dict):
            field_info = ", ".join([str(k) for k in battle.fields.keys()])
        else:
            field_info = str(battle.fields)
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