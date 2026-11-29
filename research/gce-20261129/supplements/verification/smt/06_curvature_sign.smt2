; One Gaussian decision boundary. s=positive information; h=nonnegative crossover.
; Its defining equation is equivalent to h=2(sqrt(1+a^2)-1).
(set-logic QF_NRA)
(declare-const a Real)
(declare-const s Real)
(declare-const h Real)
(assert (and (> s 0) (>= h 0) (= (+ (* h h) (* 4 h)) (* 4 a a))))
(assert (not (= (- (* 4 a a) (* 4 s) (* s s)) (* (- h s) (+ h s 4)))))
(check-sat)
