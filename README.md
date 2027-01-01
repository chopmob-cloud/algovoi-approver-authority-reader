# Approver authority reader

A second reader for the approver authority candidate in
[aps-conformance-suite pull request 318](https://github.com/Agent-Authority-Conformance/aps-conformance-suite/pull/318),
with the probe and rule change scripts used to examine its example receiver.
It was discussed on public-agentprotocol@w3.org in the thread
"Worked example of approval during an agent handoff".

This is a test aid. It is not an authorisation component, a conformance claim
or a standard. It verifies no signatures and validates no input.

## Revision 3 (36 cases)

`reader_r3.py` covers revision 3 of the candidate at
`fdb819bbfd16a490378bbc3f2220b07151016f73`. Use it rather than `reader.py`.

```sh
git clone https://github.com/Agent-Authority-Conformance/aps-conformance-suite suite
git -C suite fetch origin fdb819bbfd16a490378bbc3f2220b07151016f73
git -C suite checkout fdb819bbfd16a490378bbc3f2220b07151016f73
python verify_r3.py suite/candidates/aeoess-approver-authority
python -m unittest discover -s tests
```

| Check | Result |
|---|---|
| Example receiver | 36 cases, 34 faults, 0 problems |
| `reader_r3.py` | 36 of 36 agree on decision, reason, covering approval and approver status |
| Junk in each field of each case, 21232 inputs | the reader returns a result for every one |
| Same inputs, example receiver | raises on 4092 |
| Inputs where the reader applies an approval and the example receiver returns another decision | none |
| Inputs where the example receiver applies and the reader does not | 421 |

The junk values are limited to the list in `break_r3.py`, one field at a time, so
this is not proof that no input can mislead the reader.

It was written from the revision 3 `CANDIDATE.md` before its `check.py` was
opened. The author had seen the case titles, the field names and the headline
fields of `vectors.json`. That first version
(sha256 `40d0b1cd4dad3a08633bc4420926bec81914d41eed6d96a105c054a6092aca97`)
agreed on all 36. It was then changed after `check.py` had been read: in two
situations it applied an approval where the example receiver held. A conflicting
approval at the same time with an unreadable amount, and a later one from an
account not on a list that may be incomplete, now both hold. The text of rule 4
names only who gave an approval or when, the example receiver holds for any
`not_established` approver, and none of the 36 cases separates the two.

The reader is also stricter than the candidate text in places: it rejects a
right with no readable account, and treats a time with more than six decimal
places as unreadable. The `malformed_input` reason is this reader's own.

## Revision 2 (15 cases), as first reported

### Run

Python 3.12, standard library only. These are the versions the results come from.

```sh
git clone https://github.com/Agent-Authority-Conformance/aps-conformance-suite suite
git -C suite fetch origin pull/318/head
git -C suite checkout d33151f23b17e4cd27ddc56e2bfbd933d0897988
python verify.py suite/candidates/aeoess-approver-authority
python -m unittest discover -s tests
```

`verify.py` runs the suite's own `check.py`, then `reader.py`, `probe.py` and
`mutate.py`. It checks the summary line of `check.py` and compares the output of
the other three with `results/`. It runs code from the
suite checkout, so read that code first or use a container.

To run the reader over another set of inputs, import `evaluate` from
`reader.py` and pass it one case input. The command line form expects the
15 cases of the pinned file and refuses any other count.

### Results at d33151f

| Check | Result |
|---|---|
| Example receiver | 15 cases, 16 faults, 0 problems |
| Reader | 15 of 15 agree on decision, covering approval and approver status |
| Rule changes with no scored case failing | end inclusive, start exclusive, amount from the action, same instant counted, time filter removed |
| Control change (amount limit ignored) | caught by AA-07 |

### How reader.py was written

`reader.py` was written from `CANDIDATE.md` before `check.py` was opened. The
author had already seen the inputs of AA-01 to AA-03, the expected results of
AA-01 and AA-02, and the top level fields of `vectors.json`, which include the
two open question inputs. The file here is unchanged since that run
(sha256 `752dbbd0c029a2565d036d0e77bd2acf891c4b8a1718f46065e7b6bcd72ca27f`).

### Choices reader.py made where the rules were silent

The reader treats a right's end as exclusive and its start as inclusive, reads
the amount from the approval, and counts an approval stamped at the same
instant as the action or after the check time. These are one reading, not a
proposed rule.

### Known limits of reader.py

* An approval with no amount, or a null amount, passes a right that has a limit.
* A NaN amount passes a limit, and Python's JSON reader accepts NaN.
* A right whose `max_amount` is absent or null has no spending limit, so any
  amount is accepted under it. A right whose `from` or `until` is absent or null
  has no bound on that side. None of these raises an error.
* A negative amount, `-Infinity` or `true` also passes a limit, and a NaN limit
  lets any amount through. Text in place of a number raises an exception.
* A timestamp without an offset raises an exception when compared with one that
  has an offset. Other malformed input may raise or may return a result.
* Where two entitled approvals carry the same time, the first in the input is
  the one compared with the action.
* Field types, duplicate identifiers and unexpected fields are not checked.

A receiver that acts on real approvals should not use it. Some of these gaps were found by
Xinghua Zhao running it.

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`.
