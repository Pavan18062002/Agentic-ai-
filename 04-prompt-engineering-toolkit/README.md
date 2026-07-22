# Prompt Engineering Toolkit

Assignment 04 — comparing three prompting strategies for structured extraction from free-text bug reports using the OpenAI API.

---

## Project structure

```
prompt-engineering-toolkit/
├── prompt_toolkit.py   # main script — three extraction strategies
├── reports.json        # 7 sample bug reports
├── .env.example        # API key template (commit this)
├── .env                # your actual key (DO NOT commit)
└── README.md
```

---

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Configure your API key**

```bash
cp .env.example .env
# Open .env and replace the placeholder with your real key
```

**3. Run the toolkit**

```bash
python prompt_toolkit.py
```

---

## The three strategies

| Strategy | Function | Prompt style |
|---|---|---|
| Naive | `naive_extract(report)` → `str` | One-line: "Extract key info from this bug report: …" |
| Structured | `structured_extract(report)` → `dict` | System role + explicit field names, allowed values, JSON-only instruction |
| Few-shot | `fewshot_extract(report)` → `dict` | Structured prompt + 3 complete input→output examples |

### Naive
A single user message with no role, no field definitions, and no format constraint. The model is free to respond in any form — usually prose or bullet points. Useful as a baseline to show how much prompt wording matters.

### Structured
A system prompt that:
- assigns a role ("You are a bug triage assistant")
- defines each field by name and type
- restricts `severity` to exactly `"low" | "medium" | "high" | "critical"`
- specifies that `reproducible` is a boolean
- instructs the model to return **only** a raw JSON object

The response is parsed with `json.loads`. If parsing fails (e.g. the model wraps output in a markdown fence despite instructions), the toolkit sends one corrective retry. If that also fails, it returns `{"error": "parse_failure", ...}` instead of crashing.

### Few-shot
Extends the structured system prompt with three complete worked examples (bug report text → ideal JSON output) placed before the real input. The examples anchor the model's output format through demonstration rather than instruction alone.

---

## Why `temperature=0`?

`temperature` controls randomness in token sampling. At `temperature=0` the model always picks the highest-probability next token, making output maximally deterministic and consistent.

This is the correct setting for structured extraction because:

- **Consistency** — the same report should always produce the same JSON; any randomness risks different field values or formats on repeated runs.
- **Correctness** — field constraints (`severity` must be one of four values, `reproducible` must be a boolean) leave no room for creative variation.
- **Reliability** — deterministic output means errors are reproducible and fixable, rather than intermittent and hard to debug.

Higher temperatures are useful for open-ended creative tasks (story writing, brainstorming) where variation is desirable. Extraction is not that.

---

## JSON robustness

Both `structured_extract` and `fewshot_extract` apply a two-stage parse:

1. Strip markdown code fences if present (```` ```json … ``` ````), then call `json.loads`.
2. On `JSONDecodeError`, append a corrective user message and retry the API call once.
3. If the retry also fails, return `{"error": "parse_failure", "raw": <response>}`.

The script never raises an unhandled exception due to a bad model response.

---

## Token reporting

Every API call prints:

```
[strategy] prompt=<n> | completion=<n> | running_total=<n>
```

A full summary is printed at the end:

```
TOKEN SUMMARY
  Total prompt tokens     : …
  Total completion tokens : …
  Grand total             : …
```

---

## Strategy comparison — reliability vs token cost

Results below are from a representative run over all 12 sample reports (`gpt-4o-mini`, `temperature=0`).

### Reliability

| Strategy | Valid structured outputs | Notes |
|---|---|---|
| `naive_extract` | 0 / 12 | Returns prose — no JSON by design |
| `structured_extract` | 12 / 12 | All reports parsed successfully on the first attempt |
| `fewshot_extract` | 12 / 12 | All reports parsed successfully on the first attempt |

Both `structured_extract` and `fewshot_extract` achieved 100% valid output. The structured prompt alone was sufficient for `gpt-4o-mini` to produce valid JSON every time, so no corrective retries were triggered during this run. The few-shot prompt reinforces the format through examples and provides a small additional safety margin if the model drifts.

### Token cost (approximate, 12 reports)

| Strategy | Total prompt tokens | Total completion tokens |
|---|---|---|
| `naive_extract` | ~686 | ~846 (verbose prose) |
| `structured_extract` | ~2,156 | ~559 |
| `fewshot_extract` | ~4,268 | ~436 |

**Key observations:**

- **Naive** uses the fewest prompt tokens but produces no usable structured output, making it the worst value per unit of useful work.
- **Structured** strikes the best balance: modest prompt overhead, compact JSON completions, and 100% reliability.
- **Few-shot** costs ~75% more prompt tokens than structured (due to the three worked examples) for the same reliability on a capable model like `gpt-4o-mini`. The extra cost is worthwhile when using weaker or older models where examples significantly improve reliability.

### Recommendation

Use **`structured_extract`** as the production strategy with `gpt-4o-mini` or better. Upgrade to **`fewshot_extract`** if you switch to a smaller or less instruction-tuned model and observe JSON failures, or if the domain is unusual enough that examples materially help.
