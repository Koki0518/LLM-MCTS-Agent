#Class to connect poke_env server

import asyncio
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 
from agent import agent
from poke_env.player import Player
from poke_env.battle import Battle 


Fire_team = """
Charmander @ Eviolite  
Ability: Blaze  
Level: 30  
Tera Type: Fire  
- Dragon Dance  
- Protect  
- Fire Punch  
- Will-O-Wisp  

Chimchar @ Focus Sash  
Ability: Blaze  
Level: 30  
Tera Type: Fire  
- Facade  
- Substitute  
- Swords Dance  
- Stealth Rock  

Torchic @ Oran Berry  
Ability: Blaze  
Level: 30  
Tera Type: Fire  
- Flame Charge  
- Detect  
- Swords Dance  
- Feather Dance  
"""

Water_team = """
Squirtle @ Eviolite  
Ability: Torrent  
Level: 30  
Tera Type: Water  
IVs: 0 Atk  
- Water Pulse 
- Ice Beam 
- Aqua Ring  
- Iron Defense  

Mudkip @ Oran Berry  
Ability: Torrent  
Level: 30  
Tera Type: Water  
- Waterfall  
- Rock Tomb  
- Protect  
- Earth Power  

Piplup @ Mystic Water  
Ability: Torrent  
Level: 30  
Tera Type: Water  
IVs: 0 Atk  
- Bubble Beam  
- Icy Wind  
- Yawn  
- Protect  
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
    opponent_config = AccountConfiguration("Opponent_Fire_team", None)

    opponent_config = MaxDamagePlayer(
        battle_format = "gen8customgame",
        team = Fire_team,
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
    asyncio.run(main())
