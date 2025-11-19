#Class to connect poke_env server

import asyncio
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 
from agent import agent

async def main():
    my_bot_1_config = AccountConfiguration("KokiTestBot", None)

    random_player = RandomPlayer(
        battle_format = "gen8randombattle",
    )

    llm_agent = agent(
        account_configuration = my_bot_1_config,
        battle_format = "gen8randombattle"
    )

    await llm_agent.battle_against(random_player, n_battles=100)

    print(
        "Max damage player won %d / 100 battles"
        % (llm_agent.n_won_battles)
    )

if __name__ == "__main__":
    asyncio.run(main())
