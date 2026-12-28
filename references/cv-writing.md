# Writing the CV

## Choose

- The top third of page 1 decides whether the reader continues. Put the strongest match there.
- Give the most space to the roles that match the job. Reduce old or unrelated roles to 1 line or 1 bullet. Keep the employer and dates, so that no gap appears in the timeline.
- Keep roles in reverse date order. Readers and parsers expect it.
- One page is a good limit below about 10 years of experience, and for many private sector roles. Two pages suit senior or technical roles. Follow the local norm and the post. Academic and public sector CVs have their own rules.

## Summary

Write 2 or 3 lines: years in a function that the bank supports, fields, and the angle from `analysis.md`. State facts. "8 years in supply chain operations across retail and pharma, most recently leading a 12-person planning team" is better than "Results-driven professional".

Do not join a new job title to total years. A person who became a product manager last year does not have "10 years as a product manager".

## Bullets

Pattern: verb, what you did, how or for whom, result.

Weak: "Responsible for improving the onboarding process."

Better: "Redesigned onboarding for 40 store managers with a checklist and paired shifts; cut time to first solo shift from 6 weeks to 4."

- Start with the verb that matches the real role: led, built, designed, contributed to.
- One main result per bullet. If there is no number, name the outcome: adopted, approved, launched.
- Mark estimates and projections: "estimated", "projected". Say "pilot" when it was a pilot.
- Use the post's word for the same thing. If the post says "vendors" and the bank says "suppliers", write "vendors". Do not change the meaning to match a word.
- Explain internal names. Outsiders do not know your project codes.
- Aim for 1 or 2 lines per bullet, and 35 words or fewer.
- Use the same term, tense and number format in the whole CV. Present tense for the current role, past tense for the rest.

## Same fact, different angle

The facts stay the same. The first words change:

| Job type | Put first |
|---|---|
| Operations, programme management | process, teams coordinated, delivery date, hours saved |
| Data, analytics | question answered, data used, decision that changed |
| Product, technical | what you built, users, trade-off |
| Commercial, accounts | revenue, clients, retention |
| Consulting, strategy | problem, recommendation, decision by the client |

If a new angle needs a fact that the bank does not have, ask for it.

## Make it fit the page

Cut in this order: repeated points, bullets that match no requirement, long lead-ins, old roles. After that, reduce spacing. Keep the body text at 10 points or more if possible, and never below 9.5.

## Layout

`build_cv.py` writes a single column with real Word headings and bullets, standard fonts, and contact details in the body. Keep that structure. Tables, text boxes, icons, skill bars and photos add parsing risk. Never add hidden text or white keywords: people see them when the text is extracted, and the application loses trust.

File name: `First_Last_CV.pdf`. Follow the post if it asks for a certain format.
