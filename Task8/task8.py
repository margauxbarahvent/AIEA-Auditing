"""Task 8: LangChain + logical inference engine on a 2017-18 Warriors KB.
Symbol-LLM: Symbol+Delegation (Task 5) rebuilt as a LangChain chain:
  question -> RAG over task8.pl -> LLM writes one Prolog query -> backward chaining -> true/false + trace
"""
import json, re, sys
from operator import itemgetter

KB = "task8.pl"
MODEL = "gpt-4o-mini"
K = 8  # KB clauses retrieved per question

TESTS = [  # (question, hand-written query, expected answer)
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
]


# Logical inference engine -- backward chaining
TOKEN = re.compile(r"\s*('[^']*'|:-|\\=|[A-Za-z_]\w*|[(),.])")

def parse_term(toks):
    t = toks.pop(0)
    if toks and toks[0] == "(":
        toks.pop(0)
        args = [parse_term(toks)]
        while toks.pop(0) == ",":
            args.append(parse_term(toks))
        return (t, args)
    return t

def parse_goal(toks):
    left = parse_term(toks)
    if toks and toks[0] == "\\=":
        toks.pop(0)
        return ("\\=", [left, parse_term(toks)])
    return left

def parse_clause(text):
    """'head :- g1, g2.' -> (head, [g1, g2]); a fact has an empty body."""
    toks = TOKEN.findall(text)
    head, body = parse_term(toks), []
    if toks and toks[0] == ":-":
        toks.pop(0)
        body.append(parse_goal(toks))
        while toks and toks[0] == ",":
            toks.pop(0)
            body.append(parse_goal(toks))
    return head, body

def load_kb(path):
    """Returns [(clause text, comment describing it)] in file order."""
    clauses, comment = [], ""
    for line in open(path):
        line = line.strip()
        if line.startswith("/*"):
            comment = line.strip("/* ")
        elif line:
            clauses.append((line, comment))
    return clauses

def is_var(t):
    return isinstance(t, str) and (t[0].isupper() or t[0] == "_")

def walk(t, s):
    while is_var(t) and t in s:
        t = s[t]
    return t

def unify(a, b, s):
    a, b = walk(a, s), walk(b, s)
    if a == b:
        return s
    if is_var(a):
        return {**s, a: b}
    if is_var(b):
        return {**s, b: a}
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] and len(a[1]) == len(b[1]):
        for x, y in zip(a[1], b[1]):
            s = unify(x, y, s)
            if s is None:
                return None
        return s
    return None

def show(t, s={}):
    t = walk(t, s)
    if isinstance(t, tuple):
        if t[0] == "\\=":
            return f"{show(t[1][0], s)} \\= {show(t[1][1], s)}"
        return f"{t[0]}({', '.join(show(a, s) for a in t[1])})"
    return re.sub(r"_\d+$", "", t)  # hide the renaming suffix on unbound variables

def rename(t, n):
    if isinstance(t, tuple):
        return (t[0], [rename(a, n) for a in t[1]])
    return f"{t}_{n}" if is_var(t) else t

class Engine:
    def __init__(self, path):
        self.kb = [parse_clause(text) for text, _ in load_kb(path)]
        self.n = 0

    def solve(self, goal, s, depth, log):
        """Backward chaining: yields (substitution, proof) for every way to prove goal.
        proof = (goal, how, [proofs of the subgoals]); log collects every goal tried."""
        pad = "  " * depth
        log.append(f"{pad}prove {show(goal, s)}")
        found = False
        if isinstance(goal, tuple) and goal[0] == "\\=":
            if unify(goal[1][0], goal[1][1], s) is None:
                found = True
                yield s, (goal, "holds", [])
        else:
            for head, body in self.kb:
                self.n += 1
                head, body = rename(head, self.n), [rename(g, self.n) for g in body]
                s1 = unify(goal, head, s)
                if s1 is None:
                    continue
                if body:
                    log.append(f"{pad}  try rule {show(head)} :- {', '.join(show(g) for g in body)}")
                for s2, proofs in self.solve_all(body, s1, depth + 2, log):
                    found = True
                    log.append(f"{pad}  proved {show(goal, s2)}")
                    yield s2, (goal, "rule" if body else "fact", proofs)
        if not found:
            log.append(f"{pad}  fail {show(goal, s)}")

    def solve_all(self, goals, s, depth, log):
        if not goals:
            yield s, []
            return
        for s1, proof in self.solve(goals[0], s, depth, log):
            for s2, rest in self.solve_all(goals[1:], s1, depth, log):
                yield s2, [proof] + rest

    def prove(self, query):
        """query string -> {"answer": bool, "trace": [lines]}.
        True: the deduction (facts used, then what each rule derived from them).
        False: every goal the engine tried before running out of facts and rules."""
        try:
            goal = parse_goal(TOKEN.findall(query.strip().rstrip(".")))
        except IndexError:
            return {"answer": False, "trace": [f"could not parse query: {query}"]}
        log = []
        for s, proof in self.solve(goal, {}, 0, log):
            return {"answer": True, "trace": deduction(proof, s, 0)}
        return {"answer": False, "trace": log}


def deduction(proof, s, depth):
    goal, how, subs = proof
    lines = []
    for p in subs:
        lines += deduction(p, s, depth + 1)
    label = {"fact": "fact:   ", "rule": "derived:", "holds": "check:  "}[how]
    return lines + [f"{'  ' * depth}{label} {show(goal, s)}"]


# LangChain: RAG + Symbol-LLM prompt + engine 
PROMPT = """[Instruction] Transform the natural language question into one SWI-Prolog query over the knowledge base below. Use only the predicates and constants that appear in it. Copy constants exactly as written. The question is yes/no, so do not use variables. Output only the query.

Knowledge base (retrieved clauses):
{context}
[Input] {question}
[Output]"""


def build_chain(engine, llm=None, embeddings=None):
    from langchain_core.documents import Document
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.runnables import RunnableLambda, RunnablePassthrough
    from langchain_core.vectorstores import InMemoryVectorStore
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings

    llm = llm or ChatOpenAI(model=MODEL, temperature=0)
    embeddings = embeddings or OpenAIEmbeddings(model="text-embedding-3-small")

    # RAG: one document per KB clause, embedded together with its comment
    docs = [Document(page_content=f"{text}  % {comment}") for text, comment in load_kb(KB)]
    retriever = InMemoryVectorStore.from_documents(docs, embeddings).as_retriever(search_kwargs={"k": K})

    def join(docs):
        return "\n".join(d.page_content for d in docs)

    def clean(q):
        return re.sub(r"```(prolog)?|\?-", "", q).strip().split("\n")[0].rstrip(".")

    return (
        RunnablePassthrough.assign(context=itemgetter("question") | retriever | join)
        | RunnablePassthrough.assign(query=ChatPromptTemplate.from_template(PROMPT) | llm | StrOutputParser() | clean)
        | RunnablePassthrough.assign(result=itemgetter("query") | RunnableLambda(engine.prove))
    )

def report(question, query, result, expected):
    ok = result["answer"] == expected
    print(f"{question}\n  query:  {query}\n  answer: {str(result['answer']).lower()}  {'OK' if ok else 'X'}\n  trace:")
    for line in result["trace"]:
        print("    " + line)
    print()
    return ok
if __name__ == "__main__":
    engine = Engine(KB)
    if sys.argv[1:] == ["gold"]:
        score = sum(report(q, gold, engine.prove(gold), exp) for q, gold, exp in TESTS)
        print(f"engine on hand-written queries: {score}/{len(TESTS)}")
    else:
        chain = build_chain(engine)
        results = []
        for question, gold, expected in TESTS:
            out = chain.invoke({"question": question})
            ok = report(question, out["query"], out["result"], expected)
            results.append({"question": question, "retrieved": out["context"].split("\n"), "query": out["query"],
                            "gold_query": gold, "answer": out["result"]["answer"], "expected": expected,
                            "correct": ok, "trace": out["result"]["trace"]})
        json.dump(results, open("results_gpt.json", "w"), indent=2)
        print(f"{MODEL} + RAG (k={K}): {sum(r['correct'] for r in results)}/{len(TESTS)}")
