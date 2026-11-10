"""Task 5: Symbol-LLM (Xu et al., 2024) Symbol + Delegation on my Task 4 KB.
The LLM turns each question into a Prolog query; SWI-Prolog answers it from task4.pl.

Set MODEL below, then run:  python task5.py
  1. Writes queries_<MODEL>.json (skipped if that file already exists)
  2. If SWI-Prolog/janus is installed, scores the queries and writes results_<MODEL>.json
"""
import json, os, re


MODEL = "symbol"  # "symbol" = Symbol-LLM-7B (paper's model), "gpt" = GPT-4o-mini baseline
KB = "../Task4/task4.pl"

SCHEMA = """world_series_champ2014(Team)            - Team won the 2014 World Series
giant(Player, Team)                     - Player played for Team
position(Player, Pos)                   - Pos is one of '1B','2B','3B','P','C','RF'
field_location(Pos, Field)              - Field is infield, outfield, or battery
nickname(Nickname, Player)              - Nickname of Player
batting(Player)                         - rule: Player is not a pitcher
pitching_to(Pitcher, Catcher)           - rule: Pitcher throws to Catcher
fan_favorite_player_position(Nick, Pos) - rule: position of the player with that nickname
world_series_champ_player(Team, Player) - rule: Player was on the 2014 champion Team
Team names are quoted atoms like 'SF Giants'. Players and nicknames are lowercase snake_case (e.g., buster_posey, panda)."""

# Paper's instruction format (Appendix D)
PROMPT = """[Instruction] Transform the natural language question into one SWI-Prolog query over the knowledge base below. Use only these predicates. Use capitalized variables for unknowns. Output only the query.

Predicates:
{schema}
[Input] {question}
[Output]"""

GIANTS = ["pablo_sandoval", "brandon_belt", "tim_lincecum", "joe_panik", "buster_posey", "hunter_pence", "madison_bumgarner"]
TESTS = [  # (question, list of acceptable answers); () = true, [] = false
    ("Is Buster Posey on the SF Giants?", [[()]]),
    ("Did the Dodgers win the 2014 World Series?", [[]]),
    ("What position does Hunter Pence play?", [[("RF",)]]),
    ("Which players bat?", [[(p,) for p in GIANTS if p not in ("tim_lincecum", "madison_bumgarner")]]),
    ("Who does Madison Bumgarner pitch to?", [[("buster_posey",)]]),
    ("What position does the player nicknamed Panda play?", [[("3B",)]]),
    ("Which positions are part of the battery?", [[("P",), ("C",)]]),
    ("Which players were on the 2014 World Series champion team?", [[(p,) for p in GIANTS], [("SF Giants", p) for p in GIANTS]]),
]


def translate(prompts):
    if MODEL == "gpt":
        from openai import OpenAI
        client = OpenAI()
        return [client.chat.completions.create(model="gpt-4o-mini", temperature=0, messages=[{"role": "user", "content": p}])
                .choices[0].message.content for p in prompts]
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM  # Symbol-LLM README Quick Start
    name = "Symbol-LLM/Symbol-LLM-7B-Instruct"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16).to("cuda" if torch.cuda.is_available() else "mps")
    out = []
    for p in prompts:
        ids = tok(p, return_tensors="pt").to(model.device)
        gen = model.generate(**ids, max_new_tokens=64, do_sample=False)  # greedy decoding, as in the paper
        out.append(tok.decode(gen[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0])
    return out


def kb_names():
    """Every constant used in a KB fact, keyed ignoring case/spaces/underscores ('SF Giants' <- SF_Giants)."""
    names = {}
    for line in open(KB):
        m = re.match(r"\w+\((.*)\)\.", line.strip())
        if m and ":-" not in line:
            for a in re.findall(r"'[^']*'|\b[a-z]\w*", m.group(1)):
                names[re.sub(r"[^a-z0-9]", "", a.lower())] = a
    return names


def normalize(q, names):
    """KB names -> their exact atom; any other argument -> a capitalized variable."""
    def fix(m):
        t = m.group(0)
        if t.startswith("'"):
            return t
        return names.get(re.sub(r"[^a-z0-9]", "", t.lower()), t if t[0].isupper() else t.capitalize())
    return re.sub(r"'[^']*'|\b[A-Za-z_]\w*\b(?!\s*\()", fix, q)


def correct(q, answers):
    try:
        got = sorted(tuple(sorted(str(v) for k, v in a.items() if k != "truth")) for a in janus.query(q))
    except Exception:
        return False
    return any(got == sorted(tuple(sorted(x)) for x in ans) for ans in answers)


qfile = f"queries_{MODEL}.json"
if os.path.exists(qfile):
    queries = json.load(open(qfile))
else:
    raw = translate([PROMPT.format(schema=SCHEMA, question=q) for q, _ in TESTS])
    queries = [re.sub(r"```(prolog)?|\?-", "", q).strip().rstrip(".") for q in raw]
    json.dump(queries, open(qfile, "w"), indent=2)

try:
    import janus_swi as janus
except ImportError:
    raise SystemExit(f"Saved {qfile}. No SWI-Prolog here, so copy it to the Mac and run again to score.")

janus.consult(KB)
names = kb_names()
results = []
for (question, answers), q in zip(TESTS, queries):
    nq = normalize(q, names)
    r = {"question": question, "query": q, "correct": correct(q, answers),
         "normalized_query": nq, "correct_normalized": correct(nq, answers)}
    results.append(r)
    print(f"{question}\n  {q}  {'OK' if r['correct'] else 'X'}\n  {nq}  {'OK' if r['correct_normalized'] else 'X'}")
json.dump(results, open(f"results_{MODEL}.json", "w"), indent=2)
print(f"\n{MODEL}: {sum(r['correct'] for r in results)}/8 as written, "
      f"{sum(r['correct_normalized'] for r in results)}/8 after normalizing names")
