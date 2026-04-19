#Class to connect poke_env server

import asyncio
import random
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 
from agent import agent
from mcts_only_agent import mcts_only_agent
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
Infernape @ Focus Sash
Ability: Blaze
Level: 50
Tera Type: Electric
EVs: 252 Atk / 4 SpA / 252 Spe
Naive Nature
- Close Combat
- Grass Knot
- Mach Punch
- Overheat

Empoleon @ Shuca Berry
Ability: Competitive
Level: 50
Tera Type: Flying
EVs: 252 HP / 4 Def / 252 SpA
Calm Nature
IVs: 0 Atk
- Air Slash
- Flash Cannon
- Roost
- Grass Knot

Torterra @ Yache Berry
Ability: Overgrow
Level: 50
Tera Type: Rock
EVs: 252 HP / 252 Atk / 4 SpD
Adamant Nature
- Wood Hammer
- Earthquake
- Stone Edge
- Synthesis
"""


class MaxDamagePlayer(Player):
    def choose_move(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)
        

async def main():
    agent_config = AccountConfiguration("my_team", None)
    opponent_config = AccountConfiguration("opp_team", None)

    opponent_config = MaxDamagePlayer(
        battle_format = "gen8customgame",
        team = opponent_team,
        account_configuration = opponent_config
    )

    # llm_agent = agent(
    #     battle_format = "gen8customgame",
    #     team = my_team,
    #     account_configuration = agent_config
    # )

    # await llm_agent.battle_against(opponent_config, n_battles=50)

    # print(
    #     "LLM agent won %d / 50 battles"
    #     % (llm_agent.n_won_battles)
    # )

    mcts_agent = mcts_only_agent(
        battle_format = "gen8customgame",
        team = my_team,
        account_configuration = agent_config
    )

    await mcts_agent.battle_against(opponent_config, n_battles=50)

    print(
        "MCTS-Only agent won %d / 50 battles"
        % (mcts_agent.n_won_battles)
    )

    # for battle_id, battle in llm_agent.battles.items():
    #     if battle.finished:
    #         print(f"Generating feedback for battle {battle_id}...")
    #         await llm_agent.gemini_feedback(battle)

if __name__ == "__main__":
    random.seed(42)
    asyncio.run(main())
