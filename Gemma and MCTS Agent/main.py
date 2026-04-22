#Class to connect poke_env server

import asyncio
import random
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 
from agent import agent
from mcts_only_agent import mcts_only_agent
from gemma_only_agent import gemma_only_agent
from llmConnection import LLMConnection as llm_connection
from poke_env.player import Player
from poke_env.battle import Battle 


my_team = """
Charizard @ Life Orb
Ability: Solar Power
Level: 50
Tera Type: Grass
EVs: 252 SpA / 4 SpD / 252 Spe
Naive Nature
IVs: 0 Atk
- Sunny Day
- Solar Beam
- Fire Blast
- Air Slash

Blastoise @ White Herb
Ability: Torrent
Level: 50
Tera Type: Steel
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
IVs: 0 Atk
- Aqua Jet
- Surf
- Ice Beam
- Aura Sphere 

Venusaur @ Black Sludge
Ability: Chlorophyll
Level: 50
Tera Type: Ground
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
IVs: 0 Atk
- Energy Ball
- Sludge Bomb
- Earth Power
- Synthesis
"""

opponent_team = """
Charizard @ Life Orb
Ability: Solar Power
Level: 50
Tera Type: Grass
EVs: 252 SpA / 4 SpD / 252 Spe
Naive Nature
IVs: 0 Atk
- Sunny Day
- Solar Beam
- Fire Blast
- Air Slash

Blastoise @ White Herb
Ability: Torrent
Level: 50
Tera Type: Steel
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
IVs: 0 Atk
- Aqua Jet
- Surf
- Ice Beam
- Aura Sphere 

Venusaur @ Black Sludge
Ability: Chlorophyll
Level: 50
Tera Type: Ground
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
IVs: 0 Atk
- Energy Ball
- Sludge Bomb
- Earth Power
- Synthesis
"""

# opponent_team = """
# Infernape @ Focus Sash
# Ability: Blaze
# Level: 50
# Tera Type: Electric
# EVs: 252 Atk / 4 SpA / 252 Spe
# Naive Nature
# - Close Combat
# - Grass Knot
# - Mach Punch
# - Overheat

# Empoleon @ Shuca Berry
# Ability: Competitive
# Level: 50
# Tera Type: Flying
# EVs: 252 HP / 4 Def / 252 SpA
# Calm Nature
# IVs: 0 Atk
# - Air Slash
# - Flash Cannon
# - Roost
# - Grass Knot

# Torterra @ Yache Berry
# Ability: Overgrow
# Level: 50
# Tera Type: Rock
# EVs: 252 HP / 252 Atk / 4 SpD
# Adamant Nature
# - Wood Hammer
# - Earthquake
# - Stone Edge
# - Synthesis
# """


class MaxDamagePlayer(Player):
    def choose_move(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)
        

async def main():
    agent_config = AccountConfiguration("llm_mcts_team", None)
    max_damage_config = AccountConfiguration("max_damage_heuristic_team", None)
    shared_llm = llm_connection()
    shared_llm.lock = asyncio.Lock()

    max_damage_player = MaxDamagePlayer(
        battle_format = "gen8customgame",
        team = opponent_team,
        account_configuration = max_damage_config
    )

    llm_mcts_player = agent(
        llm_instance=shared_llm,
        battle_format = "gen8customgame",
        team = my_team,
        account_configuration = agent_config
    )

    # await llm_agent.battle_against(opponent_config, n_battles=50)

    # print(
    #     "LLM agent won %d / 50 battles"
    #     % (llm_agent.n_won_battles)
    # )

    # mcts_only_player = mcts_only_agent(
    #     battle_format = "gen8customgame",
    #     team = opponent_team,
    #     account_configuration = opponent_config
    # )

   
    # gemma_only_player = gemma_only_agent(
    #     llm_instance=shared_llm,
    #     battle_format="gen8customgame",
    #     team=opponent_team, 
    #     account_configuration = opponent_config
    # )


    # print(
    #     "MCTS-Only agent won %d / 50 battles"
    #     % (mcts_agent.n_won_battles)
    # )

    for i in range(1, 51):
        print(f"\n[Match {i}/50] Starting battle...")
        await llm_mcts_player.battle_against(max_damage_player, n_battles=1)
        latest_battle_id = list(llm_mcts_player.battles.keys())[-1]
        latest_battle = llm_mcts_player.battles[latest_battle_id]
        await asyncio.sleep(15)
        await llm_mcts_player.gemini_feedback(latest_battle)

    print("\n" + "="*50)
    #print("Final Battle Results (30 Matches):")
    print("LLM-MCTS Agent won: %d / 50 battles" % llm_mcts_player.n_won_battles)
    # print("Gemma-Only Agent won: %d / 30 battles" % gemma_only_player.n_won_battles)
    print("="*50)

if __name__ == "__main__":
    random.seed(42)
    asyncio.run(main())
