from mcts_simple import *
from poke_env.stats import compute_raw_stats
from typing import Any, List
import math

class mcts_pokemon(Game):
    def __init__(self, my_active, opp_active, my_hp, opp_hp, my_moves, opp_moves, my_switches, opp_switches, my_types, opp_types, my_stats, opp_stats, gen_data):
        self.my_active = my_active
        self.opp_active = opp_active
        self.my_hp = my_hp
        self.opp_hp = opp_hp
        self.my_moves = my_moves
        self.opp_moves = opp_moves
        self.my_switches = my_switches
        self.opp_switches = opp_switches
        self.my_types = my_types
        self.opp_types = opp_types
        self.my_stats = my_stats
        self.opp_stats = opp_stats
        #0: my pokemon, 1: opponent pokemon
        self._current_player = 0
        self.my_turn = None
        self.opp_turn = None
        self.gen_data = gen_data
        self.num_turns = 0
        self.update_pokemon_state(is_my_side=True, pokemon=my_active)
        self.update_pokemon_state(is_my_side=False, pokemon=opp_active)

    def render(self) -> None:
        pass

    def get_state(self) -> Any:
        """
        RETURNS:
            Current state of the game
        """
        return f"MYPOKEMON:{self.my_active}_MYHP:{self.my_hp}_OPPPOKEMON:{self.opp_active}_OPPHP:{self.opp_hp}_Turn:{self._current_player}_MYACT:{self.my_turn}_OPPACT:{self.opp_turn}_NumTurns:{self.num_turns}"
    
    def number_of_players(self) -> int:
        """
        RETURNS:
            Number of players
        """
        return 2
    
    def current_player(self) -> int:
        """
        RETURNS:
            Player that is taking an action this turn
        """
        return self._current_player
    
    def possible_actions(self) -> List[int]:
        """
        RETURNS:
            Possible actions that can be taken by current player this turn
        """
        if self._current_player == 0:
            actions = []
            for i in range(len(self.my_moves)):
                actions.append(i)
            for j in range(len(self.my_switches)):
                actions.append(len(self.my_moves)+j)
            return actions
        else:
            actions = []
            for i in range(len(self.opp_moves)):
                actions.append(i)
            for j in range(len(self.opp_switches)):
                actions.append(len(self.opp_moves)+j)
            return actions

    def take_action(self, action: int) -> None:
        if self._current_player == 0:
            self.my_turn = action
            self._current_player = 1
        else:
            self.opp_turn = action
            self.check_battle_state()
            self.num_turns += 1
            self._current_player = 0

    def has_outcome(self) -> bool:
        """
        RETURNS:
            True if game has ended
            OR
            False if game is still ongoing
        """
        return self.my_hp <= 0 or self.opp_hp <= 0 or self.num_turns >= 15

    def winner(self) -> List[int]:
        """
        RETURNS:
            Empty list if all players lose
            OR
            List of players if game ends in a draw
            OR
            List of winners if at least 1 player wins
        """
        if self.my_hp > 0 and self.opp_hp <= 0:
            return [0]
        elif self.my_hp <= 0 and self.opp_hp > 0:
            return [1]
        elif self.num_turns >= 15:
            if self.my_hp > self.opp_hp:
                return [0]
            elif self.my_hp < self.opp_hp:
                return [1]
            else:
                return []
        else:
            return []
        
    def check_battle_state(self):
        my_switch = self.my_turn >= len(self.my_moves)
        opp_switch = self.opp_turn >= len(self.opp_moves)

        #Switches occur before moves
        if my_switch:
            switch_index = self.my_turn - len(self.my_moves)
            new_pokemon = self.my_switches[switch_index]
            self.update_pokemon_state(is_my_side=True, pokemon=new_pokemon) 
            
        if opp_switch:
            switch_index = self.opp_turn - len(self.opp_moves)
            new_pokemon = self.opp_switches[switch_index]
            self.update_pokemon_state(is_my_side=False, pokemon=new_pokemon)

        if my_switch and opp_switch:
            self.my_turn = None
            self.opp_turn = None
        
        #Moves
        first_attacker = None
        second_attacker = None
        
        if not my_switch and not opp_switch:
            if self.my_stats['spe'] >= self.opp_stats['spe']:
                first_attacker = "my_agent"
                second_attacker = "opp_agent"
            else:
                first_attacker = "opp_agent"
                second_attacker = "my_agent"
        elif not my_switch:
            first_attacker = "my_agent"
        elif not opp_switch:
            first_attacker = "opp_agent"
        #Damage calculation
        if first_attacker:
            self.damage_calculation(first_attacker)
        if second_attacker and not self.has_outcome():
            self.damage_calculation(second_attacker)

    def update_pokemon_state(self, is_my_side: bool, pokemon):
        species = pokemon.species
        hp = pokemon.current_hp_fraction
        moves = list(pokemon.moves.values())
        types = pokemon.types
        base_hp = pokemon.base_stats['hp']
        base_atk = pokemon.base_stats['atk']
        base_spa = pokemon.base_stats['spa']
        
        #For Shedinja
        if base_hp == 1:
            max_hp = 1.0
            calculated_stats = pokemon.stats
        else:
            #Assume opponent pokemon's ivs and evs
            #EVs [hp, atk, def, spa, spd, spe]
            assumed_ivs = [31, 31, 31, 31, 31, 31]
            assumed_evs = [0, 0, 0, 0, 0, 0]
            assumed_nature="hardy"
            #Assume the worst case
            assumed_evs[0] = 252
            if base_atk >= base_spa:
                assumed_evs[1] = 252
            else:
                assumed_evs[3] = 252

            raw_stats = compute_raw_stats(
                species=species,
                evs=assumed_evs,
                ivs=assumed_ivs,
                level=50,
                nature=assumed_nature,
                data=self.gen_data
            )                
            max_hp = raw_stats[0]
            calculated_stats = {
                'hp': raw_stats[0],
                'atk': raw_stats[1],
                'def': raw_stats[2],
                'spa': raw_stats[3],
                'spd': raw_stats[4],
                'spe': raw_stats[5]                
            }
        
        if is_my_side:
            self.my_active = species
            self.my_hp = hp
            if len(moves) > 0:
                self.my_moves = moves
            self.my_types = types
            self.my_stats = calculated_stats
            self.my_max_hp = max_hp
        else: 
            self.opp_active = species
            self.opp_hp = hp
            if len(moves) > 0:
                self.opp_moves = moves
            self.opp_types = types
            self.opp_stats = calculated_stats
            self.opp_max_hp = max_hp
    
    def damage_calculation(self, attacker_side):
        if attacker_side == "my_agent":
            move = self.my_moves[self.my_turn]
            atk_stats = self.my_stats
            def_stats = self.opp_stats
            def_max_hp = self.opp_max_hp
            atk_types = self.my_types
            def_types = self.opp_types
        else:
            move = self.opp_moves[self.opp_turn]
            atk_stats = self.opp_stats
            def_stats = self.my_stats
            def_max_hp = self.my_max_hp
            atk_types = self.opp_types
            def_types = self.my_types

        #If the move is STATUS, skip the damage calculation
        if move.category.name == "STATUS":
            return
        if move.category.name == "PHYSICAL":
            atk_stat = atk_stats['atk']
            def_stat = def_stats['def']
        #SPECIAL
        else:
            atk_stat = atk_stats['spa']
            def_stat = def_stats['spd']
        power = move.base_power
        type_effectiveness = self.calculate_type_effectiveness(move, def_types)
        #STAB: If a Pokémon uses a damaging move that has the same type as one of that Pokémon's types, the move's damage is increased by ×1.5
        stab = 1.5 if move.type in atk_types else 1.0
        #damage calculation
        #Damage = ((((2 × Level ÷ 5 + 2) × Power × [Attack/Defence]) ÷ 50) + 2) × Modifiers × Random
        #Random: A random factor between 85% and 100% that creates damage ranges
        base_damage = (((22 * power *(atk_stat / def_stat)) / 50) + 2)
        expected_damage = math.floor(base_damage * type_effectiveness * stab * 0.925)
        damage_fraction = expected_damage / def_max_hp
        if attacker_side == "my_agent":
            self.opp_hp = max(0.0, self.opp_hp - damage_fraction)
        else:
            self.my_hp = max(0.0, self.my_hp - damage_fraction)

    def calculate_type_effectiveness(self, move, target_pokemon_types)->float:
        if move.category.name == "STATUS":
            return 1.0
        if not target_pokemon_types: 
            return 1.0
        multiplier = 1.0
        for def_type in target_pokemon_types:
            multiplier *= move.type.damage_multiplier( #Returns the damage multiplier associated with a given type or move on this pokemon
                def_type,
                type_chart = self.gen_data.type_chart
            ) 
        return multiplier        