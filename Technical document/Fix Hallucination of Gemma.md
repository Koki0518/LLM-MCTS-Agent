# Knowledge Distillation

## Synthetic Data Generation
- I initially considered using ChatGPT and other models, 
but given the OpenAI terms and conditions that restrict use 
of competing models, I decided to use Google Gemini, 
which has a clean license and a highly compatible model 
structure, as the training model and will use it to distill 
knowledge into Gemma.

## Learn basic rules such as type compatibility, weather, and characteristics.
- Since the Poke env already contains data on type compatibility, weather, 
and characteristics, we will use that. Based on that, we will calculate type compatibility and have Gemma learn it.