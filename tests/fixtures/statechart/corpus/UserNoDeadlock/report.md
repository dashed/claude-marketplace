# UserNoDeadlock

TLC reached 4 states and 3 steps. The chart draws 4 states and 3 arrows.

## Chart key
- Red text: “1” breaks NoDeadlock.
- Red text: “3” breaks CHECK_DEADLOCK.
- Blue border: On the shortest path to a rule that breaks.

## NoDeadlock breaks
The shortest path has 1 step:
0. 0
1. Next: 1

## CHECK_DEADLOCK breaks
The shortest path has 3 steps:
0. 0
1. Next: 1
2. Next: 2
3. Next: 3
