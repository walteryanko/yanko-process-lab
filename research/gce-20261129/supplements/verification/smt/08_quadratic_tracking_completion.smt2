; Completion giving the optimal continuous small-horizon actuation shape.
; k denotes b*m*(H-s)^2, a known scalar at each time.
(set-logic QF_NRA)
(declare-const r Real)
(declare-const w Real)
(declare-const k Real)
(assert (> r 0))
(assert (not (= (+ (* 4 r (+ (* r w w) (* k w))) (* k k))
                (* (+ (* 2 r w) k) (+ (* 2 r w) k)))))
(check-sat)
