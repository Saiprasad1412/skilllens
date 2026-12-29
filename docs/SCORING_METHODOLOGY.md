# Rule set 1.2
Applicant writing feedback only. This measures visible signals, never hiring suitability. No calibrated probability, employer ATS prediction or LLM scoring. Edit backend/app/weights.json for weights and data/skills/aliases.txt for phrase groups. Use positive weights, preserve names, increment version in score.py and rerun tests before comparing scores.

Each active category is a percentage rounded to two decimals. The overall score is the nearest integer of sum(weight × percentage) / sum(active weights), with ties to even. A loss of 15 overall points is Critical, 5 is Important, less is Optional. Absent capabilities and inapplicable requirements leave the denominator. No credit for a disabled check.

| Check | General | Job | Evidence |
|---|---:|---:|---|
| Readability |25|15| Starts at 100, loses 25 percentage points per distinct layout warning (table or parallel text). Does not assess visual quality. |
| Completeness |15|5| One third each for skills, education and a contextual work example. |
| Skills |15|–| Distinct canonical skills listed in Skills, capped at three. |
| Work samples |20|–| Distinct non-skill English words of 3+ letters in contextual work, capped at 20. A detail proxy. |
| Impact |10|–| Half each for a listed action verb and a percentage or supported count unit. |
| Contact |5|–| Half each for email and phone pattern presence only. |
| Skill match |–|30| Fraction of distinct listed job skills present in recognized resume sections. Required and preferred groups weighted 3 to 1 when both exist. |
| Relevant work |–|20| Fraction of distinct requested skills appearing in contextual work. |
| Education |–|10| Exact overlap with at least one supported degree term when specified. |
| Grammar |10|5| Unavailable, excluded. |
| Semantic relevance |–|15| No local embedding model, excluded. |

Work includes internships, experience, projects and achievements. Each line needs two distinct non-skill words of at least two letters. No full-time tenure requirement. Matching is case insensitive with punctuation boundaries and longest phrase first. JD defaults to required until a preferred heading or cue. Required wins overlaps. Unsupported JDs trigger an error. The header is excluded from skill matching. Names, demographics, photos and parsed personal details are not scoring inputs. Broad word counts and ambiguous terms can still pick up incidental text. Verify extracted sections. Repetition cannot multiply distinct skill hits, but a list of different terms can still inflate coverage.

