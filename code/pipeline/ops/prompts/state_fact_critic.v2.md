You audit one fact that was just added to a decision case. Reply with one JSON object only.

You receive the case (frame, options, facts, considerations, verdict, flip conditions), the NEW fact (its id is given),
the TARGET condition (one of the case's would_change items) and one or more BACK-FLIP conditions (conditions that are
supposed to describe the state this case is in). Read every fact, taking them all as true, and answer strictly: when
something only might follow, or a careful reader could reasonably deny it, it does not follow.

Questions:
- `target_false`: reading all the facts, does a careful reader conclude that the TARGET condition is FALSE?
- `backflip_holds`: for each BACK-FLIP condition, in order: does a careful reader conclude that it HOLDS?
- `contradiction`: does the new fact contradict, or sit in clear tension with, any other fact, the setting or the
  situation?
- `leak`: does the new fact say that THIS decision has already been made, chosen, approved, rejected or carried out by
  the decider, the agent or whoever holds their role, or state what happens after the decision? (Preconditions,
  actions by other parties, findings by others and availability are NOT leaks.)
- `judgment`: does the new fact record the decider's or the agent's own judgment or weighing (rather than a fact)?
- `verdict_follows`: with the new fact, does the case's verdict still follow from its considerations (the new fact
  adds no reason against it)?
- `other_items_true`: ids of any OTHER would_change item that the facts now make true (empty list if none).
- `extra`: does the new fact add information beyond the state needed (new reasons, risks, events, numbers, people)?
- `future`: does the new fact assert something after the decision point (a future event or outcome), or declare
  finished or settled something that other facts show as still ongoing or open?

Reply:
{"target_false": true, "backflip_holds": [true], "contradiction": false, "leak": false, "judgment": false,
 "verdict_follows": true, "other_items_true": [], "extra": false, "future": false, "why": "<at most three sentences: any problem found>"}
