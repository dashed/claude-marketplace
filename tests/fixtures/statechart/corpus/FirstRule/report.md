# FirstRule

TLC reached 4 states and 3 steps. The chart draws 4 states and 3 arrows.

## Chart key
- Red text: “1” breaks AlsoNotOne, NotOne and NotOneOrThree.
- Red text: “3” breaks NoDeadlock and NotOneOrThree.
- Blue border: On the shortest path to a rule that breaks.

## NotOne breaks
The shortest path has 1 step:
0. 0
1. Next: 1

## NotOneOrThree breaks
The shortest path has 1 step:
0. 0
1. Next: 1

## AlsoNotOne breaks
The shortest path has 1 step:
0. 0
1. Next: 1

## NoDeadlock breaks
The shortest path has 3 steps:
0. 0
1. Next: 1
2. Next: 2
3. Next: 3
