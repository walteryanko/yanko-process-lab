; Per-atom identity behind the quadratic-loss/triangular-discrimination formula.
(set-logic QF_NRA)
(declare-const x Real)
(declare-const y Real)
(assert (not (= (+ (* (- x y) (- x y)) (* 4 x y)) (* (+ x y) (+ x y)))))
(check-sat)
