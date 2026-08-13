# AIJobMatcher — On-chain AI-Powered Job Matching & Candidate Screening

A reusable **GenLayer Intelligent Contract** that matches job seekers with opportunities using AI analysis of portfolios and GitHub profiles, providing **multi-dimensional scoring** (skills, experience, culture fit) with **auto-shortlisting**, all gated by the **Equivalence Principle** so that the on-chain decision only lands after validators independently agree on it.

Real-world use cases: decentralized hiring platforms, talent marketplaces, DAO contributor screening, bounty hunter verification, and freelance matching — anything where employers publish requirements and candidates submit portfolio URLs that must be evaluated.

> This is a _primitive_, not a demo: the same contract can host many independent job postings, each with its own requirements, owner, and live shortlist.

---

## Why this is not a "thin LLM wrapper"

The failure mode the contest warns about is a contract that just asks an LLM "AI, decide X" and stores the answer. This contract does **not** blindly trust LLM output:

1. **Two-phase AI pipeline**: First, web content is fetched deterministically using `gl.eq_principle.strict_eq()`. Then, AI scoring uses `gl.eq_principle.prompt_non_comparative()` where validators judge output against explicit criteria — not word-for-word matching.

2. **Multi-dimensional scoring with criteria**: Instead of a single pass/fail, the contract evaluates candidates across three dimensions (skills 50%, experience 30%, culture fit 20%) with clear scoring criteria that validators can independently verify.

3. **Structured output validation**: AI responses must be valid JSON with scores in the 0-100 range. Malformed output is caught and handled gracefully with fallback values.

4. **State writes happen AFTER consensus**: All storage updates occur after the equivalence principle functions return, following GenLayer's non-determinism rules.

---

## Consensus design (the Equivalence Principle)

All non-deterministic work happens in two phases inside `screen_application()`:

### Phase 1: Web Content Fetching (Deterministic)

```python
def fetch_content() -> str:
    response = gl.nondet.web.get(portfolio_url)
    return response.body.decode("utf-8")[:1500]

fetched_content = gl.eq_principle.strict_eq(fetch_content)
```

- Uses `strict_eq` because web content should be identical across validators
- If content differs (network issues, etc.), consensus fails and the network handles it

### Phase 2: AI Scoring (Semantic Consensus)

```python
ai_result = gl.eq_principle.prompt_non_comparative(
    get_analysis_input,
    task="Evaluate this candidate and provide scores...",
    criteria="Response must be valid JSON with scores 0-100..."
)
```

- **Leader proposes**: Leader validator runs the LLM and generates scores
- **Validators judge**: Other validators don't re-generate — they verify the output meets the criteria (valid JSON, scores in range, etc.)
- **Semantic agreement**: Validators agree on whether output satisfies criteria, not on exact wording

---

## State design

```
JobPosting:    id, employer, title, description, required_skills, nice_to_have_skills,
               min_experience_years, salary_range, remote_ok, active, shortlist_threshold,
               total_applications, shortlisted_count

Application:   id, job_id, candidate, portfolio_url, github_url, cover_letter,
               status, overall_score, skill_match_score, experience_score,
               culture_fit_score, ai_summary, ai_feedback

CandidateProfile: owner, total_applications, shortlisted_count, hired_count

jobs:          TreeMap[str, JobPosting]
applications:  TreeMap[str, Application]
profiles:      TreeMap[Address, CandidateProfile]
job_applications: TreeMap[str, str]  # "{job_id}:{candidate}" -> application_id
```

- `TreeMap` / `u256` / `@allow_storage` dataclasses follow the GenLayer storage model.
- All writes happen **after** consensus (equivalence principle functions return), never inside the nondet block.

---

## Security

- **Prompt injection**: Web content and cover letters are clearly labeled as untrusted input in prompts. The AI task and criteria are separate from user-provided content.
- **Score validation**: All scores are clamped to 0-100 range. Invalid JSON responses fall back to neutral scores (50) rather than failing.
- **Access control**: Only employers can update their jobs and mark candidates as hired. Applications are tied to sender addresses.

---

## Project structure

```
contracts/ai_job_matcher.py   # the contract (single file)
README.md                     # this document
```

---

## Deploy & test in GenLayer Studio

The contract is self-contained (a single file with only the required `# { "Depends": ... }` header), so it needs no package install, build step, or local runtime.

1. Open [GenLayer Studio](https://studio.genlayer.ai) (or a local Studio).
2. Create a new Python project, then paste the contents of `contracts/ai_job_matcher.py` into the main contract file.
3. Check that the `Depends` header is preserved on the first line — it pins the SDK version so the contract validates and runs.
4. Deploy (no constructor arguments needed), then interact with the methods listed in the example flow below.
5. Optionally run the contract through the Studio's lint/validation panel to confirm it passes before submitting.

> The `Depends` header is intentionally the one used by the current official boilerplate (`py-genlayer:1jb45aa8...`) so the contract is compatible with the network as of this submission.

---

## Deployed contract (proof on explorer)

- **Contract address:** `0xCaD72d6a6fd90F28166BDF2a8B9483D4546B35e5`
- **Explorer:** https://explorer-studio.genlayer.com/address/0xCaD72d6a6fd90F28166BDF2a8B9483D4546B35e5

---

## Example flow

```python
# ══════════════════════════════════════════════════════════════
# EMPLOYER: Post a job
# ══════════════════════════════════════════════════════════════
post_job(
    "senior-dev-001",                           # job_id
    "Senior Python Developer",                   # title
    "Building AI-powered blockchain apps...",    # description
    '["Python", "FastAPI", "Machine Learning"]', # required_skills (JSON)
    '["GenLayer", "Solidity"]',                  # nice_to_have (JSON)
    3,                                           # min_exp_years
    "$120k-$160k",                               # salary_range
    True,                                        # remote_ok
    70                                           # shortlist_threshold (auto-shortlist if score >= 70)
)

# ══════════════════════════════════════════════════════════════
# CANDIDATE: Apply to the job
# ══════════════════════════════════════════════════════════════
apply_to_job(
    "senior-dev-001",                    # job_id
    "https://alice.dev",                 # portfolio_url
    "https://github.com/alice",          # github_url
    "I'm excited about AI + blockchain..." # cover_letter
)
# -> {"application_id": "APP-senior-dev-001-0xAlice...", "status": "PENDING"}

# ══════════════════════════════════════════════════════════════
# TRIGGER AI SCREENING (anyone can call)
# ══════════════════════════════════════════════════════════════
screen_application("APP-senior-dev-001-0xAlice...")
# -> {
#      "status": "SHORTLISTED",
#      "overall_score": 82,
#      "scores": {"skill_match": 85, "experience": 75, "culture_fit": 90},
#      "summary": "Strong Python background with ML experience...",
#      "feedback": "Consider adding more blockchain projects..."
#    }

# ══════════════════════════════════════════════════════════════
# READ RESULTS
# ══════════════════════════════════════════════════════════════
get_job("senior-dev-001")
get_job_shortlist("senior-dev-001")  # All shortlisted candidates, sorted by score
get_application("APP-senior-dev-001-0xAlice...")
get_candidate_profile("0xAlice...")
get_my_applications("0xAlice...")

# ══════════════════════════════════════════════════════════════
# EMPLOYER: Complete the hire
# ══════════════════════════════════════════════════════════════
mark_hired("APP-senior-dev-001-0xAlice...")
```

---

## Extension ideas

- **Payable applications**: Candidates stake tokens; rejected applications get partial refund, hired candidates get full refund.
- **Multi-stage interviews**: Add coding challenge phase or culture fit call scheduling.
- **Reputation system**: Track employer ratings from hired candidates.
- **Skill verification badges**: On-chain credentials that boost match scores.
- **DAO integration**: Allow DAOs to use this for contributor onboarding.
- **Cross-chain job posting**: Post jobs on multiple GenLayer-compatible chains.

---

## License

MIT
