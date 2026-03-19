# Research Paper Format

1. ***Abstract***  
    The one I submitted
2.  ***Introduction***
    - **Background** (What's new about this research amd Why I need this)
        - Other techniques. Why does my architecture work well.
        - Why is this important. Why other ppl try to solve these kind of things.
    - **Objective**
        - Why is mine superior than others
3. ***Methology***
    - **3.1 Initial Model (bot agent)**
        - **3.1.1 Limitations**
    - **3.2 Agent with Gemini**
        - **3.2.1 Auditing Gemini for Pokémon Universe Knowledge**
        - **3.2.2 Limitations**
        - **3.2.3 Model Migration** (Gemini -> Gemma)
    - **3.3 Gemma** 
        - **3.3.1 About the Model**
            - The Vesrion I used and Licensing (MIT License)
            - Reproducibility : How did I set seeds and control nondeterminism
        - **3.3.2 Hallucination**
        - **3.3.3 Model Training**
            - **Data Preprocessing**: e.g, mappling multipliers to text labels like [Excellent]
            - **Json Propmting**
    - **3.4 MCTS**
        - **3.4.1 Overview of the MCTS Architecture**
            - The reason I needed MCTS not only LLM 
            - The library I used
        - **3.4.2 Main feature**
            - Logics of the code
            - How does it give the decision to LLM
            - Reward Fuction
            - Search Optimization
    - **3.5 Self-Improvement via In-Context Reiforcement Learning**
    - **3.6 Internal Dialogue Model**
        - **3.6.1** Analyst
        - **3.6.2** Strategist
        - **3.6.3** Contribution of the Architecture (Theory of Mind)
4. ***Results***  
    LLM-MCTS Agent Performance compared with Bot Agent, MCTS-only agent, Gemini-only agent, and Gemma-only agent 
5. ***Ethics and Safety***
6. ***Project planning and management*** 
    - **gitlab**
    - **tuleap**
7. ***Conclusions***
8. ***Reference***

---
***Should I incluide?***
- Pokemon Environment (Yes) (How did I use it) (Like Explaining to someone don't know about that)
- Package Manager: pip 25.3 (Python 3.13)
- Hardware Acceleration: CUDA 13.1
- Hardware: NVIDIA RTX 5060 (8GB VRAM) and 16GB of RAM
- Should I use Latex? Preferences Overleaf(subscription)