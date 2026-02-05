# Knowledge Distillation

## Synthetic Data Generation
- I initially considered using ChatGPT and other models, 
but given the OpenAI terms and conditions that restrict use 
of competing models, I decided to use Google Gemini, 
which has a clean license and a highly compatible model 
structure, as the training model and will use it to distill 
knowledge into Gemma.

## Learn basic rules such as type compatibility, weather, and characteristics.
- Relying on AI learning for general rules like type compatibility and weather calculations leaves the risk of hallucination. 
Therefore, rather than forcing AI to learn these rules, we use internal functions in the poke-env environment library to perform programmatic calculations. 
The results of these calculations are passed to the prompt, providing a hybrid approach that assists Gemma's reasoning.