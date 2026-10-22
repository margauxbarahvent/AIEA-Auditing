/*KB: 2014 Giants*/
/*Facts:*/
/*world_series_champ2014(team)*/
world_series_champ2014('SF Giants').

/*giant(player, team)*/
giant(pablo_sandoval, 'SF Giants').
giant(brandon_belt, 'SF Giants').
giant(tim_lincecum, 'SF Giants').
giant(joe_panik, 'SF Giants').
giant(buster_posey, 'SF Giants').
giant(hunter_pence, 'SF Giants').
giant(madison_bumgarner, 'SF Giants').

/*position(player, position)*/
position(pablo_sandoval, '3B').
position(brandon_belt, '1B').
position(tim_lincecum, 'P').
position(joe_panik, '2B').
position(buster_posey, 'C').
position(hunter_pence, 'RF').
position(madison_bumgarner, 'P').

/*field_location(position, field)*/
field_location('3B', infield).
field_location('2B', infield).
field_location('1B', infield).
field_location('P', battery).
field_location('RF', outfield).
field_location('C', battery).

/*nickname(nickname, player)*/
nickname(panda, pablo_sandoval).
nickname(the_freak, tim_lincecum).
nickname(madbum, madison_bumgarner).
nickname(panik_attack, joe_panik).
nickname(baby_giraffe, brandon_belt).

/*Rules:*/
batting(X) :- position(X, Y), Y \= 'P'.

pitching_to(X, Y) :- position(X, 'P'), position(Y, 'C').

fan_favorite_player_position(X, Z) :- nickname(X, Y), position(Y, Z).

world_series_champ_player(X, Y) :- world_series_champ2014(X), giant(Y, X).