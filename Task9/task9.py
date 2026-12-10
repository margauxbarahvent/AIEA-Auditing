"""Task 9: LangGraph + logical inference engine on the 2017-18 Warriors KB (Task 8).
Task 8 LangChain chain migrated to a LangGraph graph, with relevancy grading and self refinement:
  question -> retrieve -> grade -> translate (chain of thought) -> prove -> true/false/unknown + trace
  (grade or prove can loop back through rewrite -> retrieve for an additional retrieval)
"""
import json, re, sys
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

sys.path.insert(0, "../Task8")
from task8 import Engine, TOKEN, is_var, load_kb, parse_goal  # Task 8 backward chaining engine

KB = "../Task8/task8.pl"
MODEL = "gpt-4o-mini"
K = 8  # KB clauses retrieved per search
MAX_REWRITES = 2  # extra retrievals before giving up

TESTS = [  # (question, hand-written query, expected answer); None = unknown (not in the KB)
    ("Is Stephen Curry on the SF Warriors?", "warrior(stephen_curry, 'SF Warriors')", True),
    ("Did the Cavaliers win the 2018 NBA championship?", "nba_champ2018('Cleveland Cavaliers')", False),
    ("Is Klay Thompson one of the Splash Bros?", "nickname(splash_bros, klay_thompson)", True),
    ("Does Klay Thompson play off the ball?", "off_ball(klay_thompson)", True),
    ("Does Stephen Curry play off the ball?", "off_ball(stephen_curry)", False),
    ("Does Stephen Curry pass to Zaza Pachulia?", "passing_to(stephen_curry, zaza_pachulia)", True),
    ("Does the fan favorite Slim Reaper play small forward?", "fan_favorite_player_position(slim_reaper, 'SF')", True),
    ("Was Draymond Green on the 2018 NBA champion team?", "nba_champ_player('SF Warriors', draymond_green)", True),
    ("Are Stephen Curry and Klay Thompson backcourt mates?", "backcourt_mates(stephen_curry, klay_thompson)", True),
    ("Are Stephen Curry and Draymond Green backcourt mates?", "backcourt_mates(stephen_curry, draymond_green)", False),
    ("Is Santa Cruz in California?", None, None),
]


# Query check -- is the query written in the KB's vocabulary?
def terms(t):
    """(predicates as name/arity, constants) used in a term."""
    if not isinstance(t, tuple):
        return set(), set() if is_var(t) else {t}
    preds, consts = (set() if t[0] == "\\=" else {f"{t[0]}/{len(t[1])}"}), set()
    for a in t[1]:
        consts |= terms(a)[1]
    return preds, consts

engine = Engine(KB)
KB_PREDS = {f"{head[0]}/{len(head[1])}" for head, _ in engine.kb}
KB_CONSTS = set().union(*(terms(g)[1] for head, body in engine.kb for g in [head] + body))


# LangGraph state: shared by every node
class State(TypedDict):
    question: str
    full: bool       # False = plain (Task 8 chain as a graph), True = grading + refinement
    search: str      # current search phrase, starts as the question
    docs: list       # clauses from the latest retrieval, not graded yet
    context: list    # clauses the LLM sees when it writes the query
    rewrites: int    # additional retrievals used
    feedback: str    # why the last query was rejected ("" = accepted)
    checked: bool    # already sent back a constant that is not in the KB
    query: str
    result: dict     # {"answer": True/False/None, "trace": [lines]}
    path: list       # nodes visited


# Prompts: Symbol-LLM format from Task 8 + grading, chain of thought, and rewrite
GRADE = """Question: {question}

Clauses retrieved from a Prolog knowledge base (the text after % describes the clause):
{clauses}

Which clauses are relevant to answering the question? A clause is relevant if it mentions a person, team, or
thing the question asks about, or is a fact or rule the answer could depend on.
Reply with only their numbers separated by commas, or "none"."""

PROMPT = """[Instruction] Transform the natural language question into one SWI-Prolog query over the knowledge base below. Use only the predicates and constants that appear in it. Copy constants exactly as written. The question is yes/no, so do not use variables.
First think step by step: which fact or rule decides the answer, and what are the exact names of the constants in the knowledge base? Then finish with a last line in the form
QUERY: <query>

Knowledge base (retrieved clauses):
{context}
{feedback}[Input] {question}
[Output]"""

REWRITE = """I am searching a Prolog knowledge base to answer the question: "{question}"
The search phrase "{search}" did not work. {problem}
Write one better search phrase (names, predicates, or keywords likely to appear in the knowledge base).
Output only the phrase."""


# LangGraph: nodes (return only the keys they change) + conditional edges (pick the next node)
def build_graph(llm=None, embeddings=None):
    from langchain_core.vectorstores import InMemoryVectorStore
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings

    llm = llm or ChatOpenAI(model=MODEL, temperature=0)
    embeddings = embeddings or OpenAIEmbeddings(model="text-embedding-3-small")

    # RAG: one document per KB clause, embedded together with its comment (same as Task 8)
    store = InMemoryVectorStore(embeddings)
    store.add_texts([f"{text}  % {comment}" for text, comment in load_kb(KB)])

    def ask(prompt):
        return llm.invoke(prompt).content.strip()

    def retrieve(st):
        docs = [d.page_content for d in store.similarity_search(st["search"], k=K)]
        docs = [d for d in docs if d not in st["context"]]
        if st["full"]:
            return {"docs": docs, "path": st["path"] + ["retrieve"]}
        return {"context": docs, "path": st["path"] + ["retrieve"]}  # plain: no grading, use all 8

    def grade(st):
        """Relevancy: the LLM keeps only the retrieved clauses that matter for the question."""
        listing = "\n".join(f"{i}. {d}" for i, d in enumerate(st["docs"], 1))
        reply = ask(GRADE.format(question=st["question"], clauses=listing)) if st["docs"] else "none"
        keep = {int(n) for n in re.findall(r"\d+", reply)}
        return {"context": st["context"] + [d for i, d in enumerate(st["docs"], 1) if i in keep],
                "path": st["path"] + ["grade"]}

    def translate(st):
        """Symbol + chain of thought: reason step by step, then one query on the last line."""
        feedback = f"Your last query was {st['query']}. {st['feedback']}\n" if st["feedback"] else ""
        if not st["full"]:
            feedback = ""
        out = ask(PROMPT.format(context="\n".join(st["context"]), feedback=feedback, question=st["question"]))
        query = re.sub(r"```(prolog)?|`|\?-", "", out.split("QUERY:")[-1]).strip().split("\n")[0].rstrip(".")
        return {"query": query, "path": st["path"] + ["translate"]}

    def prove(st):
        """Delegation: the engine proves the query. In full mode the query is then checked against the KB."""
        result = engine.prove(st["query"])
        out = {"result": result, "feedback": "", "path": st["path"] + ["prove"]}
        if not st["full"]:
            return out
        unknown = {"answer": None, "trace": result["trace"]}
        if result["trace"][:1] == [f"could not parse query: {st['query']}"]:
            return {**out, "result": unknown, "feedback": "It is not a valid Prolog query."}
        preds, consts = terms(parse_goal(TOKEN.findall(st["query"])))
        if preds - KB_PREDS:
            return {**out, "result": unknown,
                    "feedback": f"{', '.join(sorted(preds - KB_PREDS))} is not a predicate in the knowledge base."}
        if not result["answer"] and consts - KB_CONSTS and not st["checked"]:
            return {**out, "checked": True,
                    "feedback": f"It was false, but {', '.join(sorted(consts - KB_CONSTS))} does not appear in the "
                                "knowledge base. If that is a misspelling, use the exact name from the knowledge base. "
                                "If the question really is about something that is not in it, repeat the same query."}
        return out

    def rewrite(st):
        """Refinement: a new search phrase -> additional retrieval."""
        problem = f"Problem with the query it led to: {st['feedback']}" if st["feedback"] else "It found nothing relevant."
        return {"search": ask(REWRITE.format(question=st["question"], search=st["search"], problem=problem)),
                "rewrites": st["rewrites"] + 1, "path": st["path"] + ["rewrite"]}

    def after_retrieve(st):
        return "grade" if st["full"] else "translate"

    def after_grade(st):
        if st["context"]:
            return "translate"
        return "rewrite" if st["rewrites"] < MAX_REWRITES else END  # nothing relevant -> unknown

    def after_prove(st):
        return "rewrite" if st["feedback"] and st["rewrites"] < MAX_REWRITES else END

    g = StateGraph(State)
    for name, node in [("retrieve", retrieve), ("grade", grade), ("translate", translate),
                       ("prove", prove), ("rewrite", rewrite)]:
        g.add_node(name, node)
    g.add_edge(START, "retrieve")
    g.add_conditional_edges("retrieve", after_retrieve, ["grade", "translate"])
    g.add_conditional_edges("grade", after_grade, ["translate", "rewrite", END])
    g.add_edge("translate", "prove")
    g.add_conditional_edges("prove", after_prove, ["rewrite", END])
    g.add_edge("rewrite", "retrieve")
    return g.compile()

def run(graph, question, full=True):
    return graph.invoke({"question": question, "full": full, "search": question, "docs": [], "context": [],
                         "rewrites": 0, "feedback": "", "checked": False, "query": "",
                         "result": {"answer": None, "trace": []}, "path": []})

def show_answer(a):
    return "unknown" if a is None else str(a).lower()

def report(question, query, result, expected, path=None):
    ok = result["answer"] == expected
    print(f"{question}\n  query:  {query}\n  answer: {show_answer(result['answer'])}  {'OK' if ok else 'X'}")
    if path:
        print(f"  path:   {' > '.join(path)}")
    print("  trace:")
    for line in result["trace"]:
        print("    " + line)
    print()
    return ok

if __name__ == "__main__":
    mode = sys.argv[1] if sys.argv[1:] else "full"
    if mode == "gold":
        tests = [t for t in TESTS if t[1]]
        score = sum(report(q, gold, engine.prove(gold), exp) for q, gold, exp in tests)
        print(f"engine on hand-written queries: {score}/{len(tests)}")
    else:
        graph = build_graph()
        results = []
        for question, gold, expected in TESTS:
            out = run(graph, question, full=(mode == "full"))
            ok = report(question, out["query"], out["result"], expected, out["path"])
            results.append({"question": question, "context": out["context"], "query": out["query"],
                            "gold_query": gold, "answer": show_answer(out["result"]["answer"]),
                            "expected": show_answer(expected), "correct": ok, "path": out["path"],
                            "trace": out["result"]["trace"]})
        json.dump(results, open(f"results_{mode}.json", "w"), indent=2)
        print(f"{MODEL} + RAG (k={K}), {mode}: {sum(r['correct'] for r in results)}/{len(TESTS)}")
