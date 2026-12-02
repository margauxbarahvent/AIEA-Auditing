# Task 7 tests on my Giants KB. Run: python tests.py

from production import AND, OR
from task7 import ask, giants, backchain_to_goal_tree, giants_backchain_rules

G = giants()
GIANTS = ["pablo_sandoval", "brandon_belt", "tim_lincecum", "joe_panik", "buster_posey", "hunter_pence",
          "madison_bumgarner"]


def values(data, pattern, var="x"):
    """Values of one query variable, e.g. {'RF'}."""
    return {a[var] for a in ask(data, pattern)}


TESTS = [
    # Problem 5: forward chaining
    ("giant(buster_posey, 'SF Giants')",
     ask(G, "giant buster_posey SF_Giants") == [{}]),
    ("world_series_champ2014(dodgers) is false",
     ask(G, "world_series_champ2014 dodgers") == []),
    ("position(hunter_pence, X)",
     values(G, "position hunter_pence (?x)") == {"RF"}),
    ("batting(X)",
     values(G, "batting (?x)") == set(GIANTS) - {"tim_lincecum", "madison_bumgarner"}),
    ("pitching_to(madison_bumgarner, X)",
     values(G, "pitching_to madison_bumgarner (?x)") == {"buster_posey"}),
    ("fan_favorite_player_position(panda, X)",
     values(G, "fan_favorite_player_position panda (?x)") == {"3B"}),
    ("field_location(X, battery)",
     values(G, "field_location (?x) battery") == {"P", "C"}),
    ("world_series_champ_player(T, P)",
     {(a["x"], a["y"]) for a in ask(G, "world_series_champ_player (?x) (?y)")}
     == {("SF_Giants", p) for p in GIANTS}),
    ("nickname(N, P), position(P, 'P')",
     {(a["n"], a["p"]) for a in ask(G, "nickname (?n) (?p)", "position (?p) P")}
     == {("the_freak", "tim_lincecum"), ("madbum", "madison_bumgarner")}),

    # Problem 6: backward chaining
    ("goal tree: pitching_to madison_bumgarner buster_posey",
     backchain_to_goal_tree(giants_backchain_rules, "pitching_to madison_bumgarner buster_posey") ==
     OR("pitching_to madison_bumgarner buster_posey",
        AND("position madison_bumgarner P", "position buster_posey C"))),
    ("goal tree: no rule for the goal -> just the goal",
     backchain_to_goal_tree(giants_backchain_rules, "mvp buster_posey") == "mvp buster_posey"),
]

passed = 0
for name, ok in TESTS:
    passed += ok
    print(f"{'OK' if ok else 'X '}  {name}")
print(f"\n{passed}/{len(TESTS)} passed")
