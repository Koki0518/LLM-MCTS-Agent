# Uncertainty-Aware and Adaptive Decision Making in Pokemon Battles: Integrating Dual-Layer LLM Reasoning with Monte Carlo Tree Search
![Python 3.13](https://img.shields.io/badge/Python-3.13%2B-blue.svg)
![Poke-env](https://img.shields.io/badge/Environment-Poke--env-orange.svg)
![MCTS](https://img.shields.io/badge/Algorithm-MCTS-green.svg)
![Gemma 4](https://img.shields.io/badge/LLM-Gemma%204-purple.svg)

***This is a hybrid agent architecture implemented within the poke-env framework that integrates the semantic reasoning of the Large Language Model (LLM) Gemma with the look-ahead search capabilities of Monte Carlo Tree Search (MCTS). The system features a dual-process cognitive architecture consisting of two components. The "Analyst" layer evaluates the current battle state and suggests promising actions based on available information, while the "Strategist" layer performs predictive planning against opponent behaviour. To improve adaptability, the agent also employs an In-Context Reinforcement Learning (ICRL)-inspired mechanism that generates post-battle self-reflection reports to refine future strategies without requiring explicit training. In addition, structured JSON prompting is used to ground the LLM's reasoning, ensuring interpretability and logical consistency.***

---
### Requirements
- Environment Details: Package Manager: pip 25.3 (Python 3.13) 
- Hardware Acceleration: CUDA 13.1 
- Requirements.txt path: https://cseegit.essex.ac.uk/25-26-ce301/25-26_CE301_kiriyama_koki/-/blob/master/Gemma%20and%20MCTS/requirements.txt
---
### How to Run
***How to run the agent simulation:*** 
1. **Download Node.js** (https://nodejs.org/en/download) 
2. **Setup the environment (for the first time only):**
```shell
git clone https://github.com/smogon/pokemon-showdown.git 
```
```shell
pip install -r requirements.txt
```
3. **Start the local server (Keep this terminal running):**
```shell
cd pokemon-showdown
``` 
```shell
node pokemon-showdown start --no-security
```
4. **Access the server in your browser**
(http://localhost:8000)
5. **Run the code (in a new terminal):** 
```shell
python main.py
```
---
