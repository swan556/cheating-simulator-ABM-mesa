# Model specification (draft template)

Do not treat placeholders or illustrative scenarios as approved assumptions.

| Topic | Decision |
|---|---|
| Entities / attributes | <|agent and environment state|> |
| Space / topology / units | <|geometry, distance metric, movement rules|> |
| Relationships | <|link semantics, constraints, formation and removal|> |
| Initialization | <|distributions and initial conditions|> |
| Time | <|tick meaning and duration|> |
| Activation | <|sequential or simultaneous; order and visibility|> |
| Interactions | <|eligibility, probability rules, effects and resolution|> |
| Termination | <|stop condition|> |
| Metrics | <|observables, denominators and collection cadence|> |
| Experiments | <|seeds, parameter ranges, controls, repetitions|> |

## Invariants and tests
Record invariants such as valid coordinates, reciprocal links, bounded probabilities and no duplicate relationships where applicable. Specify fixed scenarios and expected transitions.

## Optional social-simulation considerations
For a model involving partners, distance and friend-group influences, explicitly decide graph semantics, relationship reciprocity, distance metric, risk interpretation, whether effects propagate immediately or next tick, and competing interactions. Keep all behavior rules labeled as hypotheses, not empirical human behavioral claims. No numeric coefficients or probabilities are preselected here.

## Decisions / limitations
Record approved decisions, their rationale, open questions and validation evidence.
