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
                    effectiveness_text = f"[SUPER-EFFECTIVE (x{effectiveness})]"
                elif effectiveness == 0.0:
                    effectiveness_text = f"[NO EFFECT (x{effectiveness})]"
                elif effectiveness <=  0.5:
                    effectiveness_text = f"[NOT VERY EFFECTIVE (x{effectiveness})]"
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

        [CRITICAL RULES]
        1. TRUST THE DATA: I have pre-calculated the type effectiveness for you.
            - If the data says "NOT EFFECTIVE (x0.5)", you MUST accept that it is weak.
            - Do NOT rely on your internal memory for type matchups.
            - Fire resists Fire (0.5x). Water resists Water (0.5x).
        2. STRATEGY: 
            - Pick moves marked "SUPER-EFFECTIVE" or with high "RealPower".
            - Do NOT use "NOT EFFECTIVE" moves unless it is the only option.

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