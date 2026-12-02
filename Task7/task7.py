from production import IF, AND, OR, NOT, THEN, DELETE, forward_chain
from data import *

"""
Write a one-rule system that finds all other combinations of which poker hands beat which, 
transitively, given some of the rankings already. 
For example, it should be able to deduce that a three-of-a-kind beats a pair, because a three-of-a-kind beats 
two-pair and a two-pair beats a pair. The rankings (data) are all provided in the form '(?x) beats (?y)'.
"""
def transitive_rule():
    # YOUR ANSWER HERE
    rule = IF( AND('(?x) beats (?y)', '(?y) beats (?z)'), THEN('(?x) beats (?z)') )
    return rule

# You can test your rule by uncommenting these print statements:
# print(forward_chain([transitive_rule()], abc_data))
# print(forward_chain([transitive_rule()], poker_data))
# print(forward_chain([transitive_rule()], minecraft_data))

def family_rules():
    # YOURANSWER HERE: Add your rules to this list:
    rules = [ IF( 'person (?x)',
                     THEN('self (?x) (?x)') ),

                 IF( AND('parent (?p) (?x)',
                         'parent (?p) (?y)',
                         NOT('self (?x) (?y)')),
                     THEN('sibling (?x) (?y)') ),

                 IF( 'parent (?x) (?y)',
                     THEN('child (?y) (?x)') ),

                 IF( AND('parent (?x) (?y)',
                         'parent (?y) (?z)'),
                     THEN('grandparent (?x) (?z)', 'grandchild (?z) (?x)') ),

                 IF( AND('parent (?a) (?x)',
                         'parent (?b) (?y)',
                         'sibling (?a) (?b)',
                         NOT('sibling (?x) (?y)'),
                         NOT('self (?x) (?y)')),
                     THEN('cousin (?x) (?y)') )
            ]
    return rules


# Uncomment this to test your data on the Simpsons family:
# print(forward_chain(family_rules(), simpsons_data, verbose=False))

# These smaller datasets might be helpful for debugging:
#print forward_chain(family_rules, sibling_test_data, verbose=True)
#print forward_chain(family_rules, grandparent_test_data, verbose=True)

# The following should generate 14 cousin relationships, representing 7 pairs
# of people who are cousins:
# black_family_cousins = [
#     relation for relation in
#     forward_chain(family_rules(), black_data, verbose=False)
#     if "cousin" in relation ]

# To see if you found them all, uncomment this line:
# print(black_family_cousins)

# Import additional methods for backchaining
from production import AND, OR, NOT, PASS, FAIL, IF, THEN, match, populate, simplify, variables
from data import zookeeper_rules

def backchain_to_goal_tree(rules, hypothesis):
    """
    Takes a hypothesis (string) and a list of rules (list
    of IF objects), returning an AND/OR tree representing the
    backchain of possible statements we may need to test
    to determine if this hypothesis is reachable or not.

    This method should return an AND/OR tree, that is, an
    AND or OR object, whose constituents are the subgoals that
    need to be tested. The leaves of this tree should be strings
    (possibly with unbound variables), *not* AND or OR objects.
    Make sure to use simplify(...) to flatten trees where appropriate.
    """
    # YOUR CODE HERE
    options = [hypothesis]  # the hypothesis might already be a fact
    for rule in rules:
        bindings = match(rule.consequent(), hypothesis)  # does this rule conclude the hypothesis?
        if bindings is None: continue
        antecedent = rule.antecedent()
        if isinstance(antecedent, str):  # one condition
            options.append(backchain_to_goal_tree(rules, populate(antecedent, bindings)))
        else:  # AND(...) or OR(...): keep the same type, backchain each condition
            options.append(antecedent.__class__(*[backchain_to_goal_tree(rules, populate(c, bindings))
                                                  for c in antecedent]))
    return simplify(OR(*options))


# Uncomment this to test out your backward chainer:
# print(backchain_to_goal_tree(zookeeper_rules, 'opus is a penguin'))


import re
from production import pretty_goal_tree

# My Giants KB from Task 4
GIANTS_KB = "../Task4/task4.pl"

def load_facts(path):
    """
    Read the facts in a Prolog KB (.pl file) and return them as
    assertions in the assignment's string format. Rules (lines
    with ':-') and /* comments */ are skipped.

    Values can't contain spaces in this rule system, so spaces
    become underscores.

    For example:
    >>> position(hunter_pence, 'RF').
    => 'position hunter_pence RF'
    >>> giant(buster_posey, 'SF Giants').
    => 'giant buster_posey SF_Giants'
    """
    facts = []
    text = re.sub(r"/\*.*?\*/", "", open(path).read(), flags=re.S) # Drop comments

    for line in text.splitlines():
        line = line.strip()
        m = re.fullmatch(r"(\w+)\((.*)\)\.", line)
        if not m or ":-" in line: continue # Not a fact

        # Split the arguments on commas, keeping 'quoted values' together
        args = [a.strip().strip("'").replace(" ", "_")
                for a in re.findall(r"'[^']*'|[^,]+", m.group(2))]
        facts.append(" ".join([m.group(1)] + args))

    return facts

def giants_rules():
    """
    The 4 rules from my Task 4 KB (task4.pl), rewritten as IF/THEN
    rules in the same style as family_rules(). The Prolog version
    of each rule is in the comment above it.
    """
    return [
        # batting(X) :- position(X, Y), Y \= 'P'.
        # The rule system has no "not equal", so Y \= 'P' becomes a NOT
        IF( AND( 'position (?x) (?y)',
                 NOT( 'position (?x) P' ) ),
            THEN( 'batting (?x)' ) ),

        # pitching_to(X, Y) :- position(X, 'P'), position(Y, 'C').
        IF( AND( 'position (?x) P',
                 'position (?y) C' ),
            THEN( 'pitching_to (?x) (?y)' ) ),

        # fan_favorite_player_position(X, Z) :- nickname(X, Y), position(Y, Z).
        IF( AND( 'nickname (?x) (?y)',
                 'position (?y) (?z)' ),
            THEN( 'fan_favorite_player_position (?x) (?z)' ) ),

        # world_series_champ_player(X, Y) :- world_series_champ2014(X), giant(Y, X).
        IF( AND( 'world_series_champ2014 (?x)',
                 'giant (?y) (?x)' ),
            THEN( 'world_series_champ_player (?x) (?y)' ) ),
        ]

# Problem 6 assumes rules have no NOT and no variables that appear only
# in the antecedent (no backtracking), so these are the Giants rules that fit:
giants_backchain_rules = [ r for r in giants_rules()
                           if r.consequent().split()[0] in
                           ('pitching_to', 'world_series_champ_player') ]

def giants():
    """Forward chain the Giants rules over the Giants KB."""
    return forward_chain(giants_rules(), load_facts(GIANTS_KB))

def ask(data, *patterns):
    """
    Given a set of assertions ('data') and one or more patterns
    with variables of the form '(?x)', return every set of variable
    bindings that makes all of the patterns assertions in data.
    Works like a Prolog query: [] means false, [{}] means true.

    For example:
    >>> ask(giants(), 'position hunter_pence (?x)')
    => [{'x': 'RF'}]
    >>> ask(giants(), 'nickname (?n) (?p)', 'position (?p) P')
    => [{'n': 'the_freak', 'p': 'tim_lincecum'},
        {'n': 'madbum', 'p': 'madison_bumgarner'}]
    """
    def solve(patterns, bindings):
        # No more patterns to match: pass the bindings back up
        if len(patterns) == 0:
            yield bindings
            return

        # Recursive case: fill in the variables we already know, then match
        for assertion in data:
            pattern = re.sub(r"\(\?(\w+)\)",
                             lambda m: bindings.get(m.group(1), m.group(0)),
                             patterns[0])
            new_bindings = match(pattern, assertion)
            if new_bindings is None: continue
            for b in solve(patterns[1:], dict(bindings, **new_bindings)):
                yield b

    answers = []
    for a in solve(list(patterns), {}):
        if a not in answers: answers.append(a)
    return answers

if __name__ == '__main__':
    print(forward_chain([transitive_rule()], poker_data))
    print([r for r in forward_chain(family_rules(), black_data) if "cousin" in r])
    pretty_goal_tree(backchain_to_goal_tree(zookeeper_rules, 'opus is a penguin'))

    print([a['x'] for a in ask(giants(), 'batting (?x)')])
    pretty_goal_tree(backchain_to_goal_tree(giants_backchain_rules,
                                            'pitching_to madison_bumgarner buster_posey'))
