# CounterOrder

TLC reached 2 states and 1 steps. The chart draws 3 states and 2 arrows.
1 state outside the constraints ends a rule's path, and the chart includes it. TLC checks the rules in a state outside the constraints, but it does not explore past it.
The chart marks only the deadlock that TLC reports. Under a CONSTRAINT or an ACTION_CONSTRAINT, a state with no step in the chart can still have steps that the constraints leave out, and TLC does not count it as a deadlock.

## Chart key
- Red text: “1” breaks Even and NoDeadlock.
- Red text: “9” breaks Even.
- Blue border: On the shortest path to a rule that breaks.

## NoDeadlock breaks
The shortest path has 1 step:
0. 0
1. A: 1

## Even breaks
The shortest path has 1 step:
0. 0
1. B: 9
