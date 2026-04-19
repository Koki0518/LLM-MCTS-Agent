import asyncio
from poke_env.battle import Battle
from agent import agent

class mcts_only_agent(agent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_battle_id = None

    async def choose_move(self, battle: Battle):
        if self.current_battle_id != battle.battle_tag:
            self.current_battle_id = battle.battle_tag
            current_match = self.n_finished_battles + 1
            msg = f"\n{'='*40}\n  [ {current_match} / 50 ] Battle is started \n{'='*40}"
            self.battle_logger.info(msg)

        if not battle.available_moves and battle.available_switches:
            return self.create_order(battle.available_switches[0])
            
        mcts_results = {}
        if battle.available_moves or battle.available_switches:
            mcts_results = await asyncio.to_thread(self.get_mcts_analysis, battle)

        if mcts_results:
            best_action_idx = max(mcts_results, key=lambda k: mcts_results[k]["score"])
            best_score = mcts_results[best_action_idx]["score"]
            
            num_moves = len(battle.available_moves)

            if best_action_idx < num_moves:
                target_move = battle.available_moves[best_action_idx]
                self.battle_logger.info(f"Attack with {target_move.id} (Win Prob: {best_score*100:.1f}%)")
                self.last_action_was_switch = False
                return self.create_order(target_move)
            
            else:
                switch_idx = best_action_idx - num_moves
                if switch_idx < len(battle.available_switches):
                    target_pokemon = battle.available_switches[switch_idx]
                    self.battle_logger.info(f"Switch to {target_pokemon.species} (Win Prob: {best_score*100:.1f}%)")
                    self.last_action_was_switch = True
                    return self.create_order(target_pokemon)

        self.last_action_was_switch = False
        self.battle_logger.info("Fallback triggered.")
        return self.choose_max_damage(battle)