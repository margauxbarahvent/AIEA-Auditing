"""Task 6: Linear Temporal Logic (LTL) with Spot.
Part 1 checks LTL formulas with Spot (no LLM needed).
Part 2 asks GPT-4o-mini to translate English sentences into LTL, then Spot checks
each answer against my own formula. An answer is correct only if the two are equivalent.
"""
import json, os, re
import spot

print("Spot", spot.version())

# Part 1: the paper's examples in Spot
# Operators: G = always, F = eventually, X = next step, U = until, R = release
print("\n1. Paper Fig. 2: 'a is eventually true'")
fig2 = spot.formula("F a").translate()
for w in ["!a; !a; a; cycle{1}", "cycle{!a}"]:
    print(f"   {w:20} satisfies it: {fig2.intersects(spot.parse_word(w).as_automaton())}")

print("\n2. Paper Example III.1 as a Buchi automaton")
ex31 = spot.formula("G(a -> F(!a))").translate("buchi")
print(f"   {ex31.num_states()} states, {ex31.num_edges()} edges")

print("\n3. Paper Example V.3: 'p oscillates every time step'")
right = spot.formula("G((p & X(!p)) | (!p & X(p)))")
wrong = spot.formula("G((p & X(!p)) & (!p & X(p)))")
print("   right formula is always false:", spot.are_equivalent(right, spot.formula("false")))
print("   wrong formula is always false:", spot.are_equivalent(wrong, spot.formula("false")))

print("\n4. Check a trace against a formula")
aut = right.translate()
for w in ["cycle{p; !p}", "p; p; cycle{!p}"]:
    print(f"   {w:18} satisfies it: {aut.intersects(spot.parse_word(w).as_automaton())}")

print("\n5. Paper Example V.1 (air traffic control) as a Buchi automaton")
atc = spot.formula("G((a & b) -> X(!b))").translate("buchi")
print(f"   {atc.num_states()} states, {atc.num_edges()} edges")
open("atc.hoa", "w").write(atc.to_str("hoa"))

# Part 2: English -> LTL with an LLM 
PROPS = """pitching   - the Giants are pitching
batting    - the Giants are batting
on_base    - a Giants runner is on base
scores     - a Giants runner scores
out        - a Giants player is out
strike3    - the batter gets strike three
three_outs - the half-inning has three outs
game_over  - the game is over"""

PROMPT = """Translate the sentence into one Linear Temporal Logic (LTL) formula in Spot syntax.
Use only these atomic propositions and the operators ! & | -> G F X U R. Output only the formula.

Atomic propositions:
{props}
Sentence: {sentence}
Formula:"""

# Few-shot prompt: operator meanings (Remark II.1) and the paper's examples (Fig. 2, Ex V.1, Ex V.3)
PROMPT_FEWSHOT = """Translate the sentence into one Linear Temporal Logic (LTL) formula in Spot syntax.
Use only these atomic propositions and the operators ! & | -> G F X U R. Output only the formula.

Operators:
G p   - p is true at every step
F p   - p is true now or at some later step
X p   - p is true at the next step
p U q - p stays true until q becomes true, and q must happen
A formula is checked from the first step, so a rule that must hold at every step needs G around the whole formula.

Examples:
Sentence: a is eventually true.
Formula: F a
Sentence: Whenever a and b are both true, b is false at the next step.
Formula: G((a & b) -> X(!b))
Sentence: p oscillates every time step.
Formula: G((p & X(!p)) | (!p & X(p)))

Atomic propositions:
{props}
Sentence: {sentence}
Formula:"""

TESTS = [  # (English sentence, my LTL formula)
    ("The Giants are never pitching and batting at the same time.", "G !(pitching & batting)"),
    ("The game eventually ends.", "F game_over"),
    ("Once the game is over, it stays over.", "G(game_over -> G game_over)"),
    ("Whenever a runner gets on base, he eventually scores or is out.", "G(on_base -> F(scores | out))"),
    ("The Giants keep batting until there are three outs.", "batting U three_outs"),
    ("Right after strike three, the batter is out.", "G(strike3 -> X out)"),
    ("The Giants pitch again and again, forever.", "G F pitching"),
    ("The Giants never score while they are pitching.", "G(pitching -> !scores)"),
]

if not os.environ.get("OPENAI_API_KEY"):
    raise SystemExit("\nNo OPENAI_API_KEY, so Part 2 (LLM translation) was skipped.")

from openai import OpenAI
client = OpenAI()
results = {}
for name, prompt in [("zero-shot", PROMPT), ("few-shot", PROMPT_FEWSHOT)]:
    results[name] = []
    print(f"\nPart 2: GPT-4o-mini, English -> LTL ({name})")
    for sentence, gold in TESTS:
        raw = client.chat.completions.create(model="gpt-4o-mini", temperature=0, messages=[
            {"role": "user", "content": prompt.format(props=PROPS, sentence=sentence)}]).choices[0].message.content
        answer = re.sub(r"```\w*", "", raw).strip()
        try:
            ok = spot.are_equivalent(spot.formula(gold), spot.formula(answer))
        except Exception:
            ok = False  # Spot could not parse the answer
        results[name].append({"sentence": sentence, "gold": gold, "llm": answer, "equivalent": ok})
        print(f"{sentence}\n  gold: {gold}\n  llm:  {answer}  {'OK' if ok else 'X'}")
json.dump(results, open("results_gpt.json", "w"), indent=2)
print()
for name, rs in results.items():
    print(f"gpt {name}: {sum(r['equivalent'] for r in rs)}/{len(TESTS)} equivalent to my formula")