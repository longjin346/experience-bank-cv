# Job post analysis

## Read the post

Separate these parts, because they weigh differently:

- **Minimum requirements.** A recruiter can reject on one of these.
- **Preferred requirements.** They rank people who pass the minimum.
- **Responsibilities.** They show what the interviews will test.
- **Repeated themes.** A topic that appears 3 times matters more than its place in the list suggests.

Note what the post leaves unclear, and say that it is unclear. Do not present a guess about the team as a fact.

## analysis.md

```markdown
# Company, role title

Source: link or file, read on DATE.

## What the job needs
2 or 3 sentences: the problem this person is hired to solve.

## Requirements and evidence
| Requirement | Type | Evidence in the bank | Grade |
|---|---|---|---|
| 5+ years in operations | minimum | Role A, Role B: 6 years | strong |

## Recommendation
Apply, apply with a known gap, or skip. Give the reason.

## Angle
One sentence: who this candidate is for this job.

## Projects to use
In order, with the reason. List what you leave out, and why.
```

Grades:

- **Strong:** the same kind of work, with a result.
- **Partial:** related work, a smaller scale, or a different field. Name the difference.
- **Gap:** no evidence. Being near a skill is not the skill. "Worked with engineers" is not software development.

Count years only in the function that the post asks for. If the post asks for 7 years as a product manager and the candidate has 2, write 2.

A missing minimum requirement is a real risk. Say so. The candidate can still decide to apply.

## keywords.txt

One line per term. Put other accepted forms after `|`.

```
# Senior Operations Manager, Example Ltd
must: operations management | operations manager
must: SQL
must: stakeholder management | stakeholders
nice: Tableau | Power BI
```

- Choose 8 to 15 `must` terms and up to 10 `nice` terms.
- Take terms from the post's own wording: skills, tools, methods, certificates, the job title.
- Include the short and the long form: `key performance indicator | KPI`.
- Add a form only if it means the same thing. `Power BI` for `Tableau` is correct only when the post accepts either one.
- Leave out general traits such as "motivated".

Full coverage is not the goal. A true CV with 2 honest gaps is better than a false one without gaps.
