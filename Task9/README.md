Task 9: LangGraph + logical inference engine

A yes/no question goes in. A true/false/unknown answer and an inference trace come out.
question -> retrieve -> grade -> translate -> prove -> true/false/unknown + trace (grade or prove can loop back through rewrite)

Files
task9.py: LangGraph graph and tests (uses the Task 8 engine and KB)
results_plain.json, results_full.json: graph results

Setup
cd ~/llm-logic && source .venv/bin/activate
pip install langgraph langchain-core langchain-openai
source [API KEY]
cd Task9

Run
python task9.py gold    (engine only, 10/10)
python task9.py plain   (Task 8 chain as a graph, 10/11)
python task9.py         (full graph with grading and refinement, 11/11)

How it works
1. retrieve: RAG over task8.pl, the 8 clauses closest to the question (same as Task 8).
2. grade: gpt-4o-mini keeps only the relevant clauses. None relevant -> rewrite; none after 2 rewrites -> unknown.
3. translate: the Task 8 Symbol-LLM prompt with chain of thought, ending in one Prolog query.
4. prove: the backward chaining engine proves the query. A query with a predicate or constant not in the KB is sent to rewrite.
5. rewrite: gpt-4o-mini writes a new search phrase for an additional retrieval, then the graph tries again.

Sources: Task 8, LangGraph docs (langchain-ai.github.io/langgraph/concepts/why-langgraph/), Symbol-LLM paper (arxiv.org/abs/2311.09278) via Task 5, Task 7.
