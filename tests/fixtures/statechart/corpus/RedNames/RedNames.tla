---- MODULE RedNames ----
\* The view draws x = 1 and x = 2 as one state. StillZero breaks in both,
\* NotTwo only in x = 2, so the Chart key names only StillZero on the red line.
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x < 2 /\ x' = x + 1
Spec == Init /\ [][Next]_x
StillZero == x = 0
NotTwo == x # 2
====
