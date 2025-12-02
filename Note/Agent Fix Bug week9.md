***Problem: The battle isn't processing***
 - Added logging function inside the choose_move, but it didn't print anything
    
    ```
    def choose_move(self, battle:Battle):
        logger.info(f"--------- Turn {battle.turn} Start -----------")
        prompt = self.create_prompt(battle)
        response = self.llm_agent.generate_text(prompt)
        #Chooose Moves based on reponse
        if response:
            logger.info(f"Gemini thinking: {response.strip()}")
            if "switch" in response.lower():
                if battle.available_switches:
                    return self.choose_random_move(battle)
                else:
                    return self.choose_max_damage(battle)
            if "attack" in response.lower():
                return self.choose_max_damage(battle)
        return self.choose_max_damage(battle)
    ```
---

***Solution***
- Turned off safety settings
    - Words like 'attack' may trigger AI safety filters.
- Changed prompt for passing to gemini
    - Added detailed explanation
    - Used *ACTION-ATTACK* and *ACTION-SWITCH*
    
    ```
     You're a pokemon trainer. Analyze the below information and determine the optimal actions to achieve victory in a pokemon battle.

        [Current situation]
        Your pokemon: {active.species} (HP: {active.current_hp_fraction * 100:.1f}%)
        Opponment pokemon: {opponent.species} (HP: {opponent.current_hp_fraction * 100:.1f}%)

        [Available moves]
        {available_moves_info}

        [Available switches]
        {available_switches_info}

        [Instructrion]
        1. Think step-by-step about the strategy.
        2. Then, respond your final decision in the exact format below:

        If you decide to attack: 
        ACTION-ATTACK

        If you decide to switch:
        ACTION-SWITCH
    ```
