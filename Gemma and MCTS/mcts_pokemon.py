from mcts_simple import *

class mcts_pokemon(Game):
    def __init__(self, my_active, opp_active, my_hp, opp_hp, my_moves, opp_moves, my_switches, opp_switches):
        self.my_active = my_active
        self.opp_active = opp_active
        self.my_hp = my_hp
        self.opp_hp = opp_hp
        self.my_moves = my_moves
        self.opp_moves = opp_moves
        self.my_switches = my_switches
        self.opp_switches = opp_switches
        #0: my pokemon, 1: opponent pokemon
        self._current_player = 0
        self.my_turn = None
        self.opp_turn = None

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
        
    def damage_calculation(self):
        pass