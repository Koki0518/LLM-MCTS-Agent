```
self.fallback_moves = {
                "NORMAL": "doubleedge", "FIRE": "flamethrower", "WATER": "surf",
                "ELECTRIC": "thunderbolt", "GRASS": "energyball", "ICE": "icebeam",
                "FIGHTING": "closecombat", "POISON": "sludgebomb", "GROUND": "earthquake",
                "FLYING": "bravebird", "PSYCHIC": "psychic", "BUG": "bugbuzz",
                "ROCK": "stoneedge", "GHOST": "shadowball", "DRAGON": "dragonpulse",
                "DARK": "darkpulse", "STEEL": "ironhead", "FAIRY": "moonblast"
            }
```

Since the opponent's moves are hidden until executed (per the Showdown protocol), the agent utilises a "STAB-based Fallback Mechanism" to avoid underestimating incoming damage.

I defined a mapping of representative high-power moves (e.g., Close Combat for Fighting, Earthquake for Ground) for all 18 types. When a move is unknown, the MCTS engine assumes the opponent possesses the primary STAB move corresponding to its type. This ensures the simulation accounts for the worst-case damage scenario, preventing the agent from making reckless decisions based on incomplete data.