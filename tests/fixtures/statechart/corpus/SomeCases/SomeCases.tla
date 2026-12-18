---- MODULE SomeCases ----
\* The view draws x = 1 and x = 2 as one state. NotOne breaks in x = 1 and
\* NotTwo in x = 2, so no state behind it is fine and neither rule breaks in both.
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 2 /\ x' = x + 1
Spec == Init /\ [][Next]_x
NotOne == x # 1
NotTwo == x # 2
====
