#Class to connect poke_env server

import asyncio
from player import test_player
from poke_env.player import RandomPlayer
from poke_env import AccountConfiguration 


async def main():
    my_bot_1_config = AccountConfiguration("KokiTestBot", None)
    my_bot_2_config = AccountConfiguration("KokiDamageBot", None)

    random_player = RandomPlayer(
        account_configuration=my_bot_1_config,
        battle_format="gen8randombattle",
    )

    max_damage_player = test_player(
        account_configuration=my_bot_2_config,
        battle_format="gen8randombattle",
    )

    await max_damage_player.battle_against(random_player, n_battles=100)

    print(
        "Max damage player won %d / 100 battles"
        % (max_damage_player.n_won_battles)
    )

if __name__ == "__main__":
    asyncio.run(main())
