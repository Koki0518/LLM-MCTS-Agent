import asyncio
from poke_env.player import Player, RandomPlayer
from poke_env import AccountConfiguration 

#hi

class MaxDamagePlayer(Player):
    def choose_move(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)

async def main():
    my_bot_1_config = AccountConfiguration("KokiTestBot", None)
    my_bot_2_config = AccountConfiguration("KokiDamageBot", None)

    random_player = RandomPlayer(
        account_configuration=my_bot_1_config,
        battle_format="gen8randombattle",
    )

    max_damage_player = MaxDamagePlayer(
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