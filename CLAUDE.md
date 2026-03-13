# Page Config Generator

A Claude Code skill that generates `PageConfig` JSON for the **browser-overlay** extension by analyzing e-commerce HTML pages.

## Project Structure

```
├── SKILL.md                      # Skill definition (used by Claude Code)
├── scripts/
│   ├── extract_html.py           # DOM condenser + site hints detection
│   └── pageconfig.py             # Init, validate, merge CLI tool
└── references/
    └── page-config-reference.md  # Full PageConfig schema documentation
```

## Key Commands

```bash
# Phase 1: Condense HTML for analysis
python scripts/extract_html.py <path-to-html>

# Phase 2: Validate generated selectors
python scripts/pageconfig.py validate selectors.json

# Merge selectors into a full config
python scripts/pageconfig.py merge base-config.json --selectors selectors.json
```

## Development Notes

- Python 3.10+ required
- The skill workflow is two-phase: HTML analysis report, then selectors generation
- All regex patterns in `productIdPatterns` MUST have capture groups `()`
- Refer to `references/page-config-reference.md` for the full PageConfig schema
