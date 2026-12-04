/*KB: 2017-18 Warriors*/
/*facts:*/
/*nba_champ2018(team)*/
nba_champ2018('SF Warriors').

/*warrior(player, team)*/
warrior(stephen_curry, 'SF Warriors').
warrior(klay_thompson, 'SF Warriors').
warrior(kevin_durant, 'SF Warriors').
warrior(draymond_green, 'SF Warriors').
warrior(zaza_pachulia, 'SF Warriors').

/*position(player, position)*/
position(stephen_curry, 'PG').
position(klay_thompson, 'SG').
position(kevin_durant, 'SF').
position(draymond_green, 'PF').
position(zaza_pachulia, 'C').

/*court_location(position, court)*/
court_location('PG', backcourt).
court_location('SG', backcourt).
court_location('SF', frontcourt).
court_location('PF', frontcourt).
court_location('C', frontcourt).

/*nickname(nickname, player)*/
nickname(the_chef, stephen_curry).
nickname(splash_bros, stephen_curry).
nickname(splash_bros, klay_thompson).
nickname(slim_reaper, kevin_durant).
nickname(zaza, zaza_pachulia).
nickname(dub_nation, 'SF Warriors').

/*rules:*/

/*off_ball(player): the player plays off the ball --> is not the point guard*/
off_ball(X) :- position(X, Y), Y \= 'PG'.

/*passing_to(passer, receiver): the point guard passes to the center*/
passing_to(X, Y) :- position(X, 'PG'), position(Y, 'C').

/*fan_favorite_player_position(nickname, position): the fan favorite with that nickname plays that position*/
fan_favorite_player_position(X, Z) :- nickname(X, Y), position(Y, Z).

/*nba_champ_player(team, player): the player was on the 2018 NBA champion team*/
nba_champ_player(X, Y) :- nba_champ2018(X), warrior(Y, X).

/*court_area(player, court): the player plays in the backcourt or frontcourt*/
court_area(X, Z) :- position(X, Y), court_location(Y, Z).

/*backcourt_mates(player, player): two different players who both play in the backcourt*/
backcourt_mates(X, Y) :- court_area(X, backcourt), court_area(Y, backcourt), X \= Y.
