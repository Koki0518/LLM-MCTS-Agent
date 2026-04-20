import json
import asyncio
import logging
import os
os.environ['TQDM_DISABLE'] = '1'
from poke_env.player import Player
from poke_env.battle import Battle 
from poke_env import AccountConfiguration
from poke_env.data import GenData
from mcts_simple import MCTS
from mcts_pokemon import mcts_pokemon
from poke_env.battle.move import Move

try:
    from llmConnection import LLMConnection as llm_connection
    from geminiConnection import GeminiConnection as gemini_connection
except ImportError:
    print("LLMConnection.py cannot be found.")
    exit()
    
    
class agent(Player):
    #*args and **kwargs allow functions to accept a unknown number of arguments
    def __init__(self, *args, **kwargs):
        llm_instance = kwargs.pop("llm_instance", None)
        super().__init__(*args, **kwargs)
        self.last_action_was_switch = False
        try:
            self.llm_agent = llm_instance if llm_instance else llm_connection()
            self.gen_data = GenData.from_gen(8)
            self.opponent_revealed_moves = {}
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
        offensive_multiplier = 0.0
        for my_type in my_pokemon.types:
            multiplier = 1.0
            for opp_def_type in opponent_pokemon.types:
                multiplier *= my_type.damage_multiplier(
                    opp_def_type,
                    type_chart = self.gen_data.type_chart
                )
            if multiplier > offensive_multiplier:
                offensive_multiplier = multiplier
        defensive_multiplier = 0.0
        for opp_type in opponent_pokemon.types:
            multiplier = 1.0
            for my_def_type in my_pokemon.types:
                multiplier *= opp_type.damage_multiplier(
                    my_def_type,
                    type_chart = self.gen_data.type_chart
                )
            if multiplier > defensive_multiplier:
                defensive_multiplier = multiplier
        if offensive_multiplier >= 2.0 and defensive_multiplier <= 0.5:
            return f"[PERFECT-SWITCH / Super-Effective (x{offensive_multiplier}) AND Resists (x{defensive_multiplier})]"
        elif defensive_multiplier <= 0.5:
            return f"[SAFE-SWITCH (x{defensive_multiplier})]"
        elif offensive_multiplier >= 2.0 and defensive_multiplier <= 1.0:
            return f"[AGGRESSIVE-SWITCH (x{offensive_multiplier})]"
        elif defensive_multiplier >= 2.0:
            return f"[BAD-SWITCH / Weak to opponent (x{defensive_multiplier})]"
        else:
            return "Neutral"
        
    def get_mcts_analysis(self, battle:Battle) -> dict:
        my_active = battle.active_pokemon
        opp_active = battle.opponent_active_pokemon
        my_moves = battle.available_moves
        opp_moves = []
        if opp_active:
            species = opp_active.species
            if species not in self.opponent_revealed_moves:
                self.opponent_revealed_moves[species] = set()
            #Store the opp moves that they already used
            for move_id in opp_active.moves:
                self.opponent_revealed_moves[species].add(move_id)
            opp_moves = [Move(m_id, gen=8) for m_id in self.opponent_revealed_moves[species]]
            #If the moves are not all revealed, fill that with the guessed moves
            if len(opp_moves) < 4:
                guessed = self.guess_opponent_moves(opp_active)
                for gm in guessed:
                    if gm.id not in self.opponent_revealed_moves[species] and len(opp_moves) < 4:
                        opp_moves.append(gm)
        opp_switches = [opp_pokemon for opp_pokemon in battle.opponent_team.values() if not opp_pokemon.active and opp_pokemon.current_hp_fraction > 0]
        current_state = mcts_pokemon(
            my_active = my_active,
            opp_active = opp_active,
            my_hp = my_active.current_hp_fraction,
            opp_hp = opp_active.current_hp_fraction if opp_active else 1.0,
            my_moves = my_moves,
            opp_moves = opp_moves,
            my_switches = battle.available_switches,
            opp_switches = opp_switches,
            my_types = my_active.types,
            opp_types = opp_active.types if opp_active else [],
            my_stats = my_active.stats,
            opp_stats = opp_active.stats if opp_active else {},
            gen_data = self.gen_data
        )
        mcts = MCTS(current_state, training = True)
        mcts.self_play(iterations = 10000)
        action_nodes = []
        for index, child_node in mcts.root.children.items():
            current_node = child_node
            procedure = []
            depth = 0
            while current_node and depth < 5:
                procedure.append(current_node.state)
                #break when it reaches the terminal node
                if not current_node.children:
                    break
                #UCT
                best_next_action = max(current_node.children, key=lambda x: current_node.children[x].n)
                current_node = current_node.children[best_next_action]
                depth += 1
            action_nodes.append({
                "action": index,
                "score": child_node.eval(training=False),
                "procedure": procedure
            })
        action_nodes.sort(key=lambda x:(-x["score"], len(x["procedure"])))
        results = {}
        for item in action_nodes[:3]:
            root = item["action"]
            score = item["score"]
            procedure = item["procedure"]
            results[root] = {
                "score": score,
                "procedure": procedure
                }
        return results

    async def choose_move(self, battle:Battle):
        if not battle.available_moves and battle.available_switches:
            return self.create_order(battle.available_switches[0])
        if battle.available_moves or battle.available_switches:
            mcts_results = await asyncio.to_thread(self.get_mcts_analysis, battle)
            #Print MCTS results ---
            # self.battle_logger.info(f"\n{'='*50}")
            # self.battle_logger.info(f"[MCTS DEBUG] Turn {battle.turn}")
            # self.battle_logger.info(f"{'='*50}")
            # for index, data in mcts_results.items():
            #     self.battle_logger.info(f"Action Index : {index}")
            #     self.battle_logger.info(f"Win Prob     : {data['score'] * 100:.1f}%")
            #     path = " ->\n  ".join([str(state).split("_Turn")[0] for state in data["procedure"]])
            #     self.battle_logger.info(f"Trajectory   :\n  {path}")
            #     self.battle_logger.info("-" * 50)
        #----------------------
        else:
            mcts_results = {}
        best_moves = self.choose_best_move(battle, mcts_results)
        #self.battle_logger.info(f"\n[DEBUG] best_moves: {json.dumps(best_moves, indent=2)}")
        if best_moves.get("status") == "IN DANGER":
            self.last_action_was_switch = False
            return self.choose_max_damage(battle)
        prompt = self.create_prompt(battle, mcts_results, best_moves)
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
                    self.battle_logger.info(f"\n[LLM Reasoning (Gemma and MCTS Agent)]: {reasoning}")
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
                            self.battle_logger.info(f"[Action (Gemma and MCTS Agent)]: Attack with {target_move.id}")
                            self.last_action_was_switch = False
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
                            self.battle_logger.info(f"[Action (Gemma and MCTS Agent)]: Switch to {pokemon_name}")
                            self.last_action_was_switch = True
                            return self.create_order(target_pokemon)
                        else:
                            self.battle_logger.info(f"Pokemon '{pokemon_name}' not found in switches")
                    return self.choose_random_move(battle)

            except json.JSONDecodeError as e:
                self.battle_logger.info(f"JSON Decode Error: {e}")
            except Exception as e:
                self.battle_logger.info(f"Unexpected Error: {e}")
        return self.choose_max_damage(battle)    

    # Helper method to normalise strings (removing spaces, dashes, lowercase)               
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
        if len(opponent_pokemon_types) == 1 and opponent_pokemon_types[0] != "NORMAL":
            for move_id in self.fallback_moves_map["NORMAL"]:
                guessed_moves.append(Move(move_id, gen=8)) 
        return guessed_moves[:4]
    
    #Battle Feedback from Gemini
    async def gemini_feedback(self, battle: Battle):
        if battle.won:
            self.battle_logger.info(f"\n Battle won. No feedback needed.")
            open("battle_log.txt", "w").close()
            return
        self.battle_logger.info(f"\n Battle lost. Obtaining the battle feedback from Gemini...")
        battle_log_content = "No logs available"
        if os.path.exists("battle_log.txt"):
            with open("battle_log.txt", "r", encoding="utf-8") as f:
                battle_log_content = f.read()
        my_team = [p.species for p in battle.team.values()]
        opponent_team = [p.species for p in battle.opponent_team.values()]
        prompt = f"""

        You are an expert Pokemon battle analyst.
        Our AI agent just lost a battle. Below is the full battle log from the terminal.
        
        [MY TEAM]: {my_team}
        [OPPONENT TEAM]: {opponent_team}

        [Battle Log]: {battle_log_content}

        Task: Analyse the Battle Log. Identify the exact strategic mistake, bad switch, hallucinations, or unexpected opponent counter-move that led to this loss.
        Generate a short feedback to prevent this exact mistake against this opponent team in the future.
        
        Output format must be:
        Feedback: [Short feedback about the improvement points]    
        """
        try:
            try:
                self.gemini_agent = gemini_connection(llm='gemini-2.5-flash')
                self.battle_logger.info("Gemini initialisation successful.")
            except (ValueError, ConnectionError) as e:
                self.battle_logger.error(f"Gemini initialisation failed: {e}")
                raise
            lesson = await asyncio.to_thread(self.gemini_agent.generate_text, prompt)
            if not lesson:
                lesson = "No feedback generated"
            lesson_structured = lesson.strip().replace("\n", " ")
            with open("feedbacks.txt", "a", encoding="utf-8") as f:
                f.write(f"- {lesson_structured}\n")
            self.battle_logger.info(f"Feedback saved: {lesson_structured}")
        except Exception as e:
            self.battle_logger.error(f"Feedback process failed: {e}")
        finally:
            open("battle_log.txt", "w").close()

    def choose_best_move(self, battle:Battle, mcts_results: dict) -> dict:
        if not mcts_results:
            return {}
        # Extract ONLY the number of the absolute highest MCTS Win Probability
        highest_probability = max(data["score"] for data in mcts_results.values())
        # Check if the highest_probability is below 0.01 and add some info
        if highest_probability <= 0.01:
            return {"status": "IN DANGER", "highest_probability": 0.0, "attack": {}, "switch": {}}
        # List ALL moves and switches that share this exact highest probability
        list_tied_actions = {idx: data for idx, data in mcts_results.items() if data["score"] == highest_probability}
        num_moves = len(battle.available_moves)
        attack = {}
        switch = {}
        for idx, data in list_tied_actions.items():
            if idx < num_moves:
                target_attack = battle.available_moves[idx]
                attack[str(idx)] = {"move_id": target_attack.id, "steps": len(data["procedure"])}
            elif not self.last_action_was_switch:
                switch_idx = idx - num_moves
                if switch_idx < len(battle.available_switches):
                    switch_pokemon = battle.available_switches[switch_idx]
                    tag = self.calculate_switch_advantages(switch_pokemon, battle.opponent_active_pokemon)
                    if "[BAD-SWITCH" in tag:
                        continue
                    switch[str(idx)] = {"pokemon": switch_pokemon.species, "mcts_score": data["score"]}
        return {
            "status": "NORMAL",
            "highest_probability": highest_probability,
            "attack": attack,
            "switch": switch
        }

    def create_prompt(self, battle:Battle, mcts_results: dict, best_moves: dict) -> str:
        #--- For ICRL ---
        feedback = "No previous feedbacks"
        if os.path.exists("feedbacks.txt"):
            with open("feedbacks.txt", "r", encoding="utf-8") as f:
                lines = f.readlines()
                valid_feedbacks = [line for line in lines if "No feedback generated" not in line and line.strip()]
                if valid_feedbacks:
                    feedback = "".join(valid_feedbacks[-3:]).strip()
        #----------------
        my_active = battle.active_pokemon
        opp_active = battle.opponent_active_pokemon
        if opp_active:
            opponent_pokemon_info = f"Opponent_pokemon (HP: {opp_active.current_hp_fraction * 100:.1f}%)"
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
            for i, move in enumerate(battle.available_moves):
                effectiveness = self.calculate_type_effectiveness(move, opp_active)
                effectiveness_text = ""
                if effectiveness >= 2.0:
                    effectiveness_text = f"[CRITICAL-DAMAGE / SUPER-EFFECTIVE (x{effectiveness})]"
                elif effectiveness == 0.0:
                    effectiveness_text = f"[USELESS / NO EFFECT (x0)]"
                elif effectiveness <=  0.5:
                    effectiveness_text = f"[BAD / NOT VERY EFFECTIVE (x{effectiveness})]"
                else:
                    effectiveness_text = f"[Normal (x{effectiveness})]"
                #STAB: If a Pokémon uses a damaging move that has the same type as one of that Pokémon's types, the move's damage is increased by ×1.5
                stab = 1.5 if move.type in my_active.types else 1.0
                real_power = int(move.base_power * stab)
                #print(real_power)
                #mcts
                mcts_data = mcts_results.get(i, None)
                if mcts_data:
                    mcts_score = mcts_data["score"]
                    mcts_path_str = "->".join([state.split("_Turn")[0] for state in mcts_data["procedure"]])
                    steps = len(mcts_data["procedure"])
                    mcts_text = f"- MCTS Win Probability: {mcts_score * 100:.1f}% (Steps: {steps}) | Predicted Battle Senario: {mcts_path_str} -"
                else:
                    mcts_text = "- MCTS Win Probability: Not evaluated -"
                desc = (
                    f"- {move.id} (Power: {real_power}, Acc: {move.accuracy}, PP: {move.current_pp}/{move.max_pp}, Type: {move.type.name.upper()}, Cat: {move.category.name}, " 
                    f"Effectiveness: {effectiveness_text}) | MCTS Evaluation: {mcts_text}"
                )       
                move_descriptions.append(desc)
            available_moves_info = "\n".join(move_descriptions)
        else:
            available_moves_info += "- None (Must switch or use an item)"

        available_switches_info = ""
        num_moves = len(battle.available_moves) if battle.available_moves else 0
        if battle.available_switches and not self.last_action_was_switch:
            available_switches = []
            for j, pkmn in enumerate(battle.available_switches):
                switch_advantage_score = self.calculate_switch_advantages(pkmn, opp_active)
                #mcts
                mcts_data = mcts_results.get(num_moves+j, None)
                if mcts_data:
                    mcts_score = mcts_data["score"]
                    #mcts_path_str = "->".join([state.split("_Turn")[0] for state in mcts_data["procedure"]])
                    steps = len(mcts_data["procedure"])
                    mcts_text = f"- MCTS Win Probability: {mcts_score * 100:.1f}% (Steps: {steps}) | Predicted Battle Senario: {mcts_path_str} -"
                else:
                    mcts_text = "- MCTS Win Probability: Not evaluated -"
                info = (
                    f"- {pkmn.species} (HP: {pkmn.current_hp_fraction * 100:.1f}%, "
                    f"Switch Advantage: {switch_advantage_score}) | MCTS Evaluation: {mcts_text}"
                )
                available_switches.append(info)
            available_switches_info = "\n".join(available_switches)
        else:
            available_switches_info += "- None"
        
        #IBM Style
        prompt = f"""
        
        You are a strategic Pokemon battle AI. Your task is to analyse the battle state and output the optimal move.
        
        DO NOT USE EXTERNAL KNOWLEDGE. Ignore inherent Pokemon types (e.g. Fire, Water) and rely ONLY on the provided "Effectiveness", "Type", and "Cat" (Physical/Special/Status).

        [INSTRUCTION]
        Rule 1: If the 'switch' dictionary is NOT empty, you MUST choose 'switch'.
        Rule 2: If the 'switch' dictionary is empty, you MUST choose 'attack'.

        {{
            "task": "pokemon_battle_analysis",
            "description": "Analyse the current battle state based on type matchups and stats, then decide the optimal move.",
            
            "input_data": {{
                "your_pokemon": "{my_active.species} (HP: {my_active.current_hp_fraction * 100:.1f}%)",
                "opponent_pokemon": "{opponent_pokemon_info}",
                "past_battle_feedback": "{feedback}",
                "battle_condition":{{
                    "weather": "{weather_info}",
                    "field": "{field_info}"
                }},
                "best_moves": {json.dumps(best_moves)},
                "detailed_analysis": {{
                    "available_moves": "{available_moves_info.replace(chr(10), ' / ')}",
                    "available_switches": "{available_switches_info.replace(chr(10), ' / ')}"
                }}
            }},

            "output_requirements": {{
                "schema": {{
                    "reasoning": "string (First, state if the 'switch' dictionary is empty or not. Second, explain your choice based strictly on the INSTRUCTION rules. Third, look at 'detailed_analysis' and explain WHY your chosen attack/switch is the best)",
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
                    "ALL_SCHEMA_KEYS_ARE_REQUIRED": true,
                    "include_reasoning": true
                }}
            }}
        }}
        Output ONLY the raw JSON object starting exactly with {{
        """
        return prompt
    
    def choose_max_damage(self, battle:Battle):
        if battle.available_moves:
            #Check the weather
            is_sunny = False
            is_rain = False
            if battle.weather:
                weather_str = ""
                if hasattr(battle.weather, 'name'):
                    weather_str = battle.weather.name.upper()
                elif isinstance(battle.weather, dict):
                    weather_str = str(list(battle.weather.keys())).upper()
                else:
                    weather_str = str(battle.weather).upper()
                
                if "SUNNYDAY" in weather_str:
                    is_sunny = True
                if "RAINDANCE" in weather_str:
                    is_rain = True
            #Check if the move takes 2 turn
            immediate_moves = []
            for move in battle.available_moves:
                is_two_turn_move = 'charge' in move.flags
                #Only if it's a particular day, we can use the specific move in 1 turn
                if is_two_turn_move:
                    if (is_sunny and move.id in ["solarbeam", "solarblade"]) or (is_rain and move.id == "electroshot"):
                        is_two_turn_move = False
                #Store the move that takes just 1 turn
                if not is_two_turn_move:
                    immediate_moves.append(move)
            #If there're no immediate moves
            if not immediate_moves:
                immediate_moves = battle.available_moves
            best_move = max(immediate_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)