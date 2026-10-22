import janus_swi as janus
janus.consult("task4.pl")
queries = [
    "giant(buster_posey, 'SF Giants')",
    "world_series_champ2014(dodgers)",
    "position(hunter_pence, X)",
    "batting(X)",
    "pitching_to(madison_bumgarner, X)",
    "fan_favorite_player_position(panda, X)",
    "field_location(X, battery)",
]

for i in queries:
    print(i)
    results = list(janus.query(i))
    if not results:
        print("    false")
    for j in results:
        print("   ", j)
    print()