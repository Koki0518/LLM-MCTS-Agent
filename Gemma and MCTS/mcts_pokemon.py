from mcts_simple import *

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

    def render(self) -> None:
        pass

    def get_state(self) -> Any:
        """
        RETURNS:
            Current state of the game
        """
        return f"MYHP:{self.my_hp}_OPPHP:{self.opp_hp}_Turn:{self._current_player}"
    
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
            self.damage_calculation()
            self._current_player = 0

    def has_outcome(self) -> bool:
        """
        RETURNS:
            True if game has ended
            OR
            False if game is still ongoing
        """
        return self.my_hp <= 0 or self.opp_hp <= 0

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
        else:
            return []
        
    def check_bettle_state(self):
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
        elif not opp_switch = "opp_agent"
    



    def update_pokemon_state(self, is_my_side: bool, pokemon):
        species = pokemon.spercies
        hp = pokemon.current_hp_fraction
        moves = list(pokemon.moves.values())
        types = pokemon.types
        stats = pokemon.stats

        if is_my_side:
            self.my_active = species
            self.my_hp = hp
            self.my_moves = moves
            self.my_types = types
            self.my_stats = stats
        else: 
            self.opp_active = species
            self.opp_hp = hp
            self.opp_moves = moves
            self.opp_types = types
            self.opp_stats = stats
    
    def damage_calculation(self, attacker_side):
        if attacker_side == "my_agent":
            move = self.my_moves[self.my_turn]
            target_pokemon_types = self.opp_types
            type_effectiveness = self.calculate_type_effectiveness(move, target_pokemon_types)
            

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