Task 8: LangChain + logical inference engine

A yes/no question goes in. A true/false answer and an inference trace come out.
question -> RAG over task8.pl -> LLM writes a Prolog query -> backward chaining -> true/false + trace

Files
task8.pl: 2017-18 Warriors KB (22 facts, 6 rules), based on my Task 4 Giants KB
task8.py: LangChain chain, backward chaining engine, and tests
results_gpt.json: full-chain results

Setup
cd ~/llm-logic && source .venv/bin/activate
pip install langchain-core langchain-openai
source [API KEY]
cd Task8

Run
python task8.py gold   (engine only, 10/10)
python task8.py        (full chain with gpt-4o-mini, 10/10)

How it works
1. RAG: each KB clause and its comment is embedded; the 8 closest to the question are retrieved.
2. Symbol: gpt-4o-mini turns the question into one Prolog query using the Symbol-LLM prompt format.
3. Delegation: the backward chaining engine proves the query. True gives the deduction; false gives every goal tried.

Sources: Task 4 KB, Symbol-LLM paper (arxiv.org/abs/2311.09278) via Task 5, LangChain docs, Task 7.
