# Rule set 1.5
Applicant writing feedback only. This measures visible signals, never hiring suitability. No calibrated probability, employer ATS prediction or LLM scoring. Edit backend/app/weights.json for weights and data/skills/aliases.txt for phrase groups. Use positive weights, preserve names, increment version in score.py and rerun tests before comparing scores.

Each active category is a percentage rounded to two decimals. The overall score is the nearest integer of sum(weight × percentage) / sum(active weights), with ties to even. A loss of 15 overall points is Critical, 5 is Important, less is Optional. Absent capabilities and inapplicable requirements leave the denominator. No credit for a disabled check.

| Check | General | Job | Evidence |
|---|---:|---:|---|
| Readability |25|15| Starts at 100, loses 25 percentage points per distinct layout warning (table or parallel text). Does not assess visual quality. |
| Completeness |15|5| One third each for skills, education and a contextual work example. |
| Skills |15|–| Distinct canonical skills detected across recognized resume sections (the same list shown in the report), capped at three. Dedicated Skills section evaluated separately by Completeness. |
| Work samples |20|–| Distinct non-skill English words of 3+ letters in contextual work, capped at 20. A detail proxy. |
| Impact |10|–| Half each for a listed action verb and a percentage or supported count unit. |
| Contact |5|–| Half each for email and phone pattern presence only. |
| Skill match |–|30| Fraction of distinct listed job skills present in recognized resume sections. Required and preferred groups weighted 3 to 1 when both exist. |
| Relevant work |–|20| Fraction of distinct requested skills appearing in positive action-based work examples. |
| Education |–|10| Exact overlap with at least one supported degree term when specified. |
| Grammar |10|5| Limited English rules below. |
| Semantic relevance |–|15| Optional local evidence only, excluded. |

Work includes internships, experience, projects and achievements. Each line needs two distinct non-skill words of at least two letters. No full-time tenure requirement. Matching is case insensitive with punctuation boundaries and longest phrase first. JD defaults to required until a preferred heading or cue. Required wins overlaps. Unsupported JDs trigger an error. The header is excluded from skill matching. Names, demographics, photos and parsed personal details are not scoring inputs. Broad word counts and ambiguous terms can still pick up incidental text. Verify extracted sections. Repetition cannot multiply distinct skill hits, but a list of different terms can still inflate coverage.

Grammar needs three distinct non-skill words of two or more letters across Summary, Experience, Projects and Achievements. Starting at 100, subtract 25 per triggered rule up to four. Each shows its first match. Checks cover selected repeated function words, pronoun agreement and four spelling corrections. No matches does not guarantee correct English.

For jobs with recognized skills, Relevant work also displays unscored lexical hints. A listed verb pairs with the first listed object within five following words before another action in the clause. Inflections and selected synonyms share a key. Compare distinct pairs against contextual work and show up to four gaps. See backend/app/language.py for vocabulary. Common negations suppress lexical duty clauses. Skill aliases remain literal; common explicit negative skill claims are skipped. This is conservative heuristic processing, not proof of proficiency. OCR notices carry no layout penalty. Compare scores within the same version.

Optional local comparison. Run .venv/Scripts/python -m backend.probe_embeddings from root with the official https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 files onnx/model_quint8_avx2.onnx and vocab.txt cached as .cache/minilm-probe.onnx and .cache/minilm-vocab.txt. SHA-256 checked before use. The API selects up to eight distinct work phrases from Experience, Projects and Achievements and four job phrases. Each side is limited to 12,000 characters. Skip lines over 400 characters, common negatives and contact patterns. Keep up to 24 allowlisted activity, object, technology and connecting words starting at a work verb. This loses context and may miss negation, ambiguous words or OCR errors.

A second disposable CPU process runs within the same request slot with a separate five-second deadline and 768 MiB memory ceiling. It verifies both file digests, applies uncased BERT WordPiece with CLS/SEP, truncates to 64 tokens, pads batches of four, averages token states using the attention mask and L2-normalizes. Show the nearest work phrase for each requested duty (up to four), including low similarity. Batch composition can affect quantized outputs. No match threshold or score contribution. Historical version 1.3 reports remain unchanged; version 1.4 aligns Skills evidence with the recognized skills list and detects more common Skills headings. Calibration requires independent labeled examples across occupations, hard negatives and OCR quality levels.


## Reference review and rule 1.5

Reviewed [the reference ATS project](https://github.com/shradha-khapra/ai-resume-ats) at its public main branch. Its README and Python services use spaCy, all-MiniLM-L6-v2 whole-text cosine, fuzzy skills, optional Groq parsing/suggestions, Supabase and WeasyPrint. No repository license was present; no reference code or notebooks were copied or executed. The reference's full-document cosine can hide skill gaps, so exact canonical matching and independent per-duty comparisons remain preferable. Local SkillLens already uses the official quantized MiniLM family; no demonstrated replacement advantage.

Rule 1.5 adds Unicode-normalized headings, conservative explicit-negative filtering, action-based evidence per skill with section labels, and tailored required/preferred and mentioned-only advice. Skills recognition and completeness remain distinct. Unscored evidence labels are not verification of experience. No new third-party data transfers or paid services. Archived saved scores retain their original version. The free hosted deployment still uses deterministic matching and does not run MiniLM, OCR or Groq; local MiniLM now reports closest evidence for each requested duty, not only the single highest match. Results are tested on synthetic cases, not a calibrated hiring dataset.
