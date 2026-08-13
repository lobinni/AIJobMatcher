# AIJobMatcher — On-chain AI-Powered Job Matching & Screening

A **GenLayer Intelligent Contract** that revolutionizes hiring by using AI to match candidates with jobs, extract skills from portfolios, and provide detailed feedback — all on-chain with consensus-guaranteed fairness.

---

## 🎯 Why This Contract is Unique

Unlike simple "submit and verify" contracts, AIJobMatcher introduces:

| Feature | Description |
|---------|-------------|
| **Multi-dimensional Scoring** | Skills (50%), Experience (30%), Culture Fit (20%) — not just pass/fail |
| **Skill Extraction** | AI analyzes GitHub/Portfolio to automatically extract skills |
| **Bidirectional Value** | Both employers AND candidates get actionable insights |
| **Staking Mechanism** | Candidates stake ETH to signal seriousness, get refunds based on outcome |
| **Auto-shortlisting** | Configurable threshold for automatic shortlisting |
| **Privacy-preserving** | Initial screening is anonymous until shortlisted |
| **Constructive Feedback** | Even rejected candidates get improvement suggestions |

---

## 🔄 Flow Diagram

```
┌─────────────┐     ┌─────────────┐     ┌─────────────────┐
│  EMPLOYER   │     │  CANDIDATE  │     │   AI SCREENER   │
└──────┬──────┘     └──────┬──────┘     └────────┬────────┘
       │                   │                     │
       │ post_job()        │                     │
       ├──────────────────►│                     │
       │                   │                     │
       │                   │ apply_to_job()      │
       │                   │ + stake ETH         │
       │                   ├────────────────────►│
       │                   │                     │
       │                   │ screen_application()│
       │                   ├────────────────────►│
       │                   │                     │
       │                   │    ┌────────────────┤
       │                   │    │ 1. Fetch URLs  │
       │                   │    │ 2. Extract     │
       │                   │    │    Skills      │
       │                   │    │ 3. Score Match │
       │                   │    │ 4. Generate    │
       │                   │    │    Feedback    │
       │                   │    └────────────────┤
       │                   │                     │
       │                   │◄────────────────────┤
       │                   │  scores + feedback  │
       │                   │                     │
       │   if score >= threshold                 │
       │   ───────────────────────────           │
       │   auto-SHORTLIST                        │
       │                   │                     │
       │ get_job_shortlist()                     │
       ├──────────────────►│                     │
       │                   │                     │
       │ mark_hired()      │                     │
       ├───────────────────┤                     │
       │                   │                     │
       │          stake refunded                 │
       │                   │◄────────────────────┤
       └───────────────────┴─────────────────────┘
```

---

## 🧠 AI Screening Pipeline

### Phase 1: Skill Extraction
```python
# Fetches portfolio + GitHub, extracts:
{
    "skills": ["Python", "React", "Solidity", "GenLayer"],
    "experience_years": 4,
    "summary": "Full-stack developer with blockchain focus...",
    "notable_projects": ["DEX", "NFT Marketplace"],
    "languages": ["Python", "TypeScript", "Rust"]
}
```

### Phase 2: Match Scoring
```python
# Compares against job requirements:
{
    "skill_match_score": 85,      # 50% weight
    "experience_score": 70,       # 30% weight  
    "culture_fit_score": 90,      # 20% weight
    "overall_score": 82,          # weighted average
    "summary": "Strong technical match with...",
    "feedback": "Consider adding more Web3 projects to...",
    "recommendation": "SHORTLIST",
    "key_strengths": ["Solidity expertise", "Clean code"],
    "gaps": ["Limited experience with L2s"]
}
```

---

## 🔐 Consensus Design

Unlike simple equality checks, we use **tolerance-based consensus**:

```python
def validator_fn(leader_result):
    my_result = leader_fn()
    leader_score = leader_result.calldata["overall_score"]
    my_score = my_result["overall_score"]
    
    # Accept if scores within ±5 points
    return abs(leader_score - my_score) <= 5
```

**Why?** AI scoring is inherently variable. Two models may score 82 vs 85 — both are valid assessments. We care about the hiring decision, not exact scores.

---

## 💰 Staking Economics

| Event | Stake Outcome |
|-------|---------------|
| **Shortlisted + Hired** | 100% refund minus platform fee |
| **Shortlisted, not hired** | 100% refund minus platform fee |
| **Rejected** | 80% refund (20% spam deterrent) |
| **Withdrawn** | 100% minus platform fee |

This creates skin-in-the-game while not penalizing good candidates who simply weren't the best fit.

---

## 📋 API Reference

### Employer Methods

| Method | Description |
|--------|-------------|
| `post_job(...)` | Create job listing with requirements and auto-shortlist threshold |
| `update_job(job_id, active, threshold)` | Toggle job or adjust threshold |
| `mark_hired(application_id)` | Mark candidate as hired, trigger stake refund |
| `get_job_shortlist(job_id)` | View all shortlisted candidates ranked by score |

### Candidate Methods

| Method | Description |
|--------|-------------|
| `apply_to_job(job_id, portfolio, github, cover)` | Apply with stake (payable) |
| `screen_application(app_id)` | Trigger AI screening (also callable by employer) |
| `withdraw_application(app_id)` | Withdraw and get partial stake back |
| `get_my_applications(candidate)` | View all your applications + feedback |

### View Methods

| Method | Description |
|--------|-------------|
| `get_job(job_id)` | Full job details + stats |
| `get_application(app_id)` | Application with all scores and feedback |
| `get_candidate_profile(addr)` | Candidate stats and success rate |

---

## 🚀 Example Usage

```python
# 1. Employer posts a job
post_job(
    job_id="senior-solidity-dev",
    title="Senior Solidity Developer",
    description="Building next-gen DeFi protocols...",
    required_skills='["Solidity", "Hardhat", "DeFi"]',
    nice_to_have='["Rust", "GenLayer", "ZK"]',
    min_exp_years=3,
    salary_range="$150k-$200k",
    remote_ok=True,
    shortlist_threshold=75  # Auto-shortlist if score >= 75
)

# 2. Candidate applies with stake
apply_to_job(
    job_id="senior-solidity-dev",
    portfolio_url="https://alice.dev",
    github_url="https://github.com/alice",
    cover_letter="I'm passionate about DeFi and have built...",
    value=0.01 ETH  # stake
)

# 3. Trigger screening (anyone can call)
screen_application("APP-senior-solidity-dev-0xAlice...")
# Returns:
# {
#     "status": "SHORTLISTED",
#     "overall_score": 82,
#     "scores": {"skill_match": 85, "experience": 70, "culture_fit": 90},
#     "summary": "Strong candidate with solid DeFi background...",
#     "feedback": "Consider contributing to open-source L2 projects..."
# }

# 4. Employer reviews shortlist
get_job_shortlist("senior-solidity-dev")
# Returns ranked list of candidates

# 5. Employer hires
mark_hired("APP-senior-solidity-dev-0xAlice...")
# Candidate gets stake back!
```

---

## 🔒 Security Considerations

1. **Prompt Injection**: Candidate content is marked as untrusted in prompts
2. **Score Manipulation**: Consensus ensures no single validator can bias results
3. **Spam Prevention**: Minimum stake + partial loss on rejection
4. **Privacy**: GitHub/portfolio URLs aren't stored permanently (just processed)

---

## 📈 Future Extensions

- [ ] Multi-stage interviews (coding challenge, culture fit call)
- [ ] Reputation system for employers (candidate reviews)
- [ ] Skill verification badges (on-chain credentials)
- [ ] Referral rewards
- [ ] Cross-chain job postings

---

## 🏗️ Deploy

```bash
# In GenLayer Studio:
# 1. Paste contracts/ai_job_matcher.py
# 2. Deploy with constructor args:
#    - min_stake_wei: 10000000000000000 (0.01 ETH)
#    - fee_bps: 250 (2.5% platform fee)
```

---

## License

MIT
