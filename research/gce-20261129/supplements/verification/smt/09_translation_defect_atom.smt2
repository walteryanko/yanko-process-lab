; Identity for the triangular discrimination between two shift families, per atom.
; The expression is cleared of the denominator a^2+b^2.
(set-logic QF_NRA)
(declare-const a Real)
(declare-const b Real)
(define-fun sq ((z Real)) Real (* z z))
(assert (not (= (sq (- (sq a) (sq b)))
                (- (* 2 (sq (- a b)) (+ (sq a) (sq b))) (sq (sq (- a b)))))))
(check-sat)
