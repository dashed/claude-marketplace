# CounterView

TLC reached 5 states and 4 steps. The chart draws 4 states and 5 arrows.
1 state outside the constraints ends a rule's path, and the chart includes it. TLC checks the rules in a state outside the constraints, but it does not explore past it.
1 step that the constraints exclude ends a rule's path, and the chart includes it. TLC checks the rules after such a step, but it does not take the step.
The chart draws a state outside the constraints, or a step that they exclude, only when it ends a rule's path, and then only that path's step into it.
A chart state can stand for states that the chart does not draw, so a mark says at most that a rule breaks in some cases.

## Chart key
- Orange text: NotFive, NotOdd and NotThree each break in some of the states that “odd” stands for.
- Blue border: On the shortest path to a rule that breaks.

## NotOdd breaks
The shortest path has 1 step:
0. 0
1. Inc: odd

## NotThree breaks
The shortest path has 1 step:
0. 0
1. Jump: odd

## NotFive breaks
The shortest path has 5 steps:
0. 0
1. Inc: odd
2. Inc: 2
3. Inc: odd
4. Inc: 4
5. Inc: odd

## Rules that hold
NoDeadlock
