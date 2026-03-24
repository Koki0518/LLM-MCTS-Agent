#Class to connect poke_env server

import asyncio
import random
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 
from agent import agent
from poke_env.player import Player
from poke_env.battle import Battle 


Fire_team = """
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

Blaziken @ Weakness Policy
Ability: Speed Boost
Level: 50
Tera Type: Flying
EVs: 252 Atk / 4 SpD / 252 Spe
Adamant Nature
- Swords Dance
- Thunder Punch
- Close Combat
- Flare Blitz  
"""

Water_team = """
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

Swampert @ Leftovers
Ability: Damp
Level: 50
Tera Type: Poison
EVs: 252 HP / 252 Def / 4 SpD
Relaxed Nature
- Stealth Rock
- Earthquake
- Flip Turn
- Yawn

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
"""


class MaxDamagePlayer(Player):
    def choose_move(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)
        

async def main():
    agent_config = AccountConfiguration("LLM_Fire_team", None)
    opponent_config = AccountConfiguration("OpponentWaterteam", None)

    opponent_config = MaxDamagePlayer(
        battle_format = "gen8customgame",
        team = Water_team,
        account_configuration = opponent_config
    )

    llm_agent = agent(
        battle_format = "gen8customgame",
        team = Fire_team,
        account_configuration = agent_config
    )

    await llm_agent.battle_against(opponent_config, n_battles=2)

    print(
        "LLM agent won %d / 2 battles"
        % (llm_agent.n_won_battles)
    )

if __name__ == "__main__":
    random.seed(42)
    asyncio.run(main())
