# Design rationale — Release 2

## Cleaning decision: duplicate ids reject every copy
If the same `id` appears in more than one row (for example `T302` on lines 3 and 4 of
`data/transactions_invalid.csv`), **all** rows with that id are marked invalid, with the reason
`duplicate id 'T302': all rows with this id are rejected`. I did not keep the first copy,
because the program cannot know which row is the correct one, and choosing one would be a silent
correction of ambiguous data. In the same way, an empty `currency` is now rejected instead of
being changed to EUR as in Release 1. Invalid rows are only reported (line number, id, reason);
the original CSV file is never changed or shortened.
Trade-off: one wrong id removes more than one transaction from the analysis, so the user must
fix the file and run the analysis again.

## Architectural choice: one set of validation rules, a separate analysis layer
The project keeps