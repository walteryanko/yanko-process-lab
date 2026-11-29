; q = probability of revealing the bit; c in (0,1). Randomize no-probe output at will.
; Given no probe, the equal-prior conditional risk of any chosen u is 1+u^2.
(set-logic QF_NRA)
(declare-const q Real)
(declare-const c Real)
(declare-const u Real)
(assert (and (<= 0 q) (<= q 1) (> c 0) (< c 1)))
(assert (< (+ (* c q) (* (- 1 q) (+ 1 (* u u)))) c))
(check-sat)
