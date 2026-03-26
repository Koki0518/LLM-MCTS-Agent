```
self.fallback_moves_map = {
                "NORMAL": ["doubleedge", "hypervoice"],
                "FIRE": ["flareblitz", "flamethrower"],
                "WATER": ["liquidation", "surf"],
                "ELECTRIC": ["wildcharge", "thunderbolt"],
                "GRASS": ["seedbomb", "energyball"],
                "ICE": ["iciclecrash", "icebeam"],
                "FIGHTING": ["closecombat", "focusblast"],
                "POISON": ["gunkshot", "sludgebomb"],
                "GROUND": ["earthquake", "earthpower"],
                "FLYING": ["bravebird", "hurricane"],
                "PSYCHIC": ["zenheadbutt", "psychic"],
                "BUG": ["lunge", "bugbuzz"],
                "ROCK": ["stoneedge", "powergem"],
                "GHOST": ["poltergeist", "shadowball"],
                "DRAGON": ["outrage", "dragonpulse"],
                "DARK": ["crunch", "darkpulse"],
                "STEEL": ["ironhead", "flashcannon"],
                "FAIRY": ["playrough", "moonblast"]
            }
```

Since the opponent's moves are hidden until executed (per the Showdown protocol), the agent utilises an "Enhanced STAB-based Fallback Mechanism" to avoid underestimating incoming damage. I defined a mapping of representative high-power both Physical and Special moves (e.g., Close Combat and Focus Blast for Fighting) for all 18 types.

When an opponent's move is unknown, the MCTS engine populates it with the primary physical and special STAB moves corresponding to their types. Furthermore, for the Pokemon which has only one type, the remaining move slots are padded with high-power Normal-type moves to simulate realistic coverage and complete a 4-move set. This ensures the simulation rigorously tests both the agent's Defense and Special Defense, accounting for the absolute worst-case damage scenarios and preventing reckless decisions based on incomplete data.