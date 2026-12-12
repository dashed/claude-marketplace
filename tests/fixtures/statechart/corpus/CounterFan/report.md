# CounterFan

TLC reached 25 states and 36 steps. The chart draws 25 states and 36 arrows.

## Chart key
- Red text: “done=TRUE x=1”, “done=TRUE x=10”, “done=TRUE x=11”, “done=TRUE x=12”, “done=TRUE x=2”, “done=TRUE x=3”, “done=TRUE x=4”, “done=TRUE x=5”, “done=TRUE x=6”, “done=TRUE x=7”, “done=TRUE x=8” and “done=TRUE x=9” break NotDone.
- Blue border: On the shortest path to a rule that breaks.

## NotDone breaks
The shortest path has 2 steps:
0. done=FALSE x=0
1. Pick: done=FALSE x=1
2. Finish: done=TRUE x=1

## Rules that hold
NoDeadlock
