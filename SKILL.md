---
name: page-config-generator
description: Generate PageConfig JSON for the browser-overlay extension by analyzing e-commerce HTML pages. Use when given a path to an HTML file (product listing or product detail page) to create overlay configuration. Triggers on "generate page config", "create page config", "pageconfig from html", "analyze html for overlay", "configure overlay for site".
---

# Page Config Generator

Generate a `PageConfig` JSON configuration for the browser-overlay extension by analyzing e-commerce site HTML. Works in two phases: first analyzes the HTML to find products (report), then generates the configuration (with user input for non-extractable fields).

**Full PageConfig schema reference:** Read [references/page-config-reference.md](references/page-config-reference.md) for complete field documentation, types, and examples.

## Phase 1: HTML Analysis Report

Condense the HTML into a structural skeleton, then analyze it semantically to find products.

**CRITICAL EXECUTION RULES:**

**⛔ MOST IMPORTANT RULE — ZERO EXTRA SCRIPTS:**
Run `python scripts/extract_html.py <path>` ONCE. Read the condensed HTML output from it. Analyze the skeleton yourself to identify products. Do NOT run any additional `python3 -c` scripts, regex searches, HTMLParser calls, or Bash commands to explore the HTML further. No "let me check card bodies", no "let me extract titles", no "let me find prices". The condensed skeleton + your semantic analysis is all you need.

**Other rules:**
- **Silent analysis**: Do NOT output intermediate messages like "Let me read the file", "The file is large", "Let me check the iframe". Run the condenser silently, analyze the output, and only output the final HTML Analysis Report.
- **Iframe handling**: If the condenser reports iframes and companion files, analyze those condensed outputs too.
- **Too large**: If condensed output exceeds ~50KB, re-run with `--max-depth 3` to limit nesting depth.

### Step 1: Run the DOM Condenser

```bash
python scripts/extract_html.py <path-to-html>
```

The script outputs JSON with:
- `condensed_html` — Compact structural skeleton (~5-15KB) with noise stripped
- `site_hints` — SPA framework, infinite scroll, hash navigation, layout hints, domains, iframes
- `stats` — Original vs condensed byte counts
- `companion_files` — Condensed versions of iframe/companion HTML files (if any)

The skeleton preserves: tag names, `class`, `id`, `data-*` attributes, `<img>` src/alt, `<a>` href, text as `[text: ...]`, prices as `[price: $XX.XX]`. Repeated siblings are collapsed into first instance + `<!-- ×N more siblings with same structure -->`.

### Step 2: Analyze the Skeleton Semantically

Read the condensed HTML and identify:

**Product card containers (PLP):**
- Look for repeating sibling elements (indicated by `<!-- ×N more siblings -->` comments)
- Each product card typically contains: an `<img>` (product image) + an `<a>` (product link) + price text + name text
- The repeating container element is the `selector` in the overlay config
- Don't be fooled by navigation menus or footer links — product cards have images AND prices

**Product ID sources — check in this priority order:**
1. `data-*` attributes on the card container (e.g. `data-product-id`, `data-sku`, `data-item-id`)
2. URL path segments in `<a href>` links within cards (e.g. `/product/ABC123`, `/p/12345`)
3. Image filename patterns in `<img src>` (e.g. `product_1234_image.jpg`)
4. Any other `data-*` attributes on elements within the card

**Image elements:**
- `<img>` within product cards — note the `src` or `data-src` attribute
- If multiple images exist, the product image is usually the largest or first one

**Overlay anchor:**
- Prefer the card body/content area (a div wrapping text/price), NOT the image element
- If no clear content wrapper exists, use the card container itself

**Page type classification:**
- **PLP**: Multiple repeating product cards with `<!-- ×N more siblings -->` comment
- **PDP**: Single product with detailed structure (large image, variant selectors, add-to-cart)

### Step 3: Output the Report

Present findings in this format:

```
## HTML Analysis Report

**Page type:** PLP / PDP / Both
**Products found:** N (from ×N siblings comment + 1)

### Product Card Structure (PLP)
- Container: `div.product-card` (N instances found)
- Product ID: attribute `data-product-id` on container → pattern: `(.+)`
- Product image: `img.product-image` → attribute `src`
- Overlay anchor: `div.product-info`

### Product Detail Structure (PDP)
- Product ID: `input#product-sku` → attribute `value` → pattern: `(\d+)`
- Variant picker: `select#size-selector`

### Sample Products
| # | ID | Name | Price | Image |
|---|-----|------|-------|-------|
| 1 | ABC123 | Product Name | $19.99 | https://... |
| 2 | ... | ... | ... | ... |

### Site Hints (Auto-Detected)
- **SPA framework**: [framework name] — found `[evidence]` in HTML (or "None detected")
- **Infinite scroll/mutation**: [Likely/Not detected] — found `[class names]` on N elements (or "No indicators found")
- **Hash navigation**: [Hash routing detected/No hash routing] — N/M links use hash patterns
- **Sidebar shift recommendation**: [MARGIN/PADDING] — [reason based on absolute positioning count]
```

**Note on sample products:** Since the condenser shows only the first instance of repeated siblings, the sample table will have 1 fully detailed row. Extrapolate the count from the `×N more siblings` comment.

**If no recognizable product structure is found:** Stop here. Report what the skeleton contains and suggest the user verify the HTML has actual product elements (not just navigation/header/footer).

Wait for user confirmation before proceeding to Phase 2.

## Phase 2: Selectors Generation

Generate a JSON file containing only the selectors extracted from the HTML analysis. Do NOT ask the user any questions — all data comes from Phase 1.

### Output Format

Write a selectors JSON file **next to the input HTML file**, using the same base name with a `.selectors.json` suffix. For example, if the input was `/path/to/site-name.html`, write to `/path/to/site-name.selectors.json`.

```json
{
  "overlaySelectors": [ ... ],
  "productDetailPageSelectors": [ ... ]
}
```

This can be merged into a full PageConfig later using:
```bash
python scripts/pageconfig.py merge base-config.json --selectors selectors.json
```

### Selector Generation Rules

**⛔ CRITICAL — Regex patterns MUST have capture groups:**
Every `productIdPatterns` entry MUST contain a capture group `()`. The runtime uses `match[1]` — without parentheses, product ID extraction silently fails.
- Correct: `["(\\d{4}_\\d{4}_\\d{3})"]`
- Wrong: `["\\d{4}_\\d{4}_\\d{3}"]`
- Use plain strings by default, not objects `{"pattern": "..."}`

**Pattern substitution form (advanced):**
Patterns can also be objects: `{"pattern": "SKU_([A-Z0-9]+)", "substitution": "$1"}`. Use the string form by default — the object form is only needed when the extracted value needs transformation beyond simple capture group extraction.

**Overlay selector fields:**
- `selector`: Product card container from Phase 1
- `productIdSelector`: Element containing product ID (relative to selector)
- `productIdAttribute`: Attribute to read (`src`, `href`, `data-*`, `innerHTML`)
- `productIdPatterns`: Regex with capture group to extract ID
- `overlaySelector`: Element to attach overlay to (prefer card body, not image)
- `overlayMethod`: Default `"NEW_PARENT"`. Use `"ABSOLUTE"` if cards have complex positioning.
- `overlayOptions`: Always `{}` (not consumed by runtime, schema compatibility)
- `overlayContainerClasses`: `[]`
- `overlayContainerStyles`: Default `{}`. Use for inline CSS when overlays get hidden behind site elements (e.g., `{"z-index": "100"}`)
- `productImageSelector`, `productImageAttribute`, `productImagePatterns`: Image extraction
- `productImagePatterns`: Default `["(.*)"]` unless URL needs extraction from longer string
- `description`: (optional) Brief label for what this selector targets (e.g. "Product Grid", "Quick Shop")

**PDP selector fields:**
- `urlPattern`: URL regex to match PDP pages (from site URL structure)
- `productIdSelector`: Element with product ID
- `productIdAttribute`: Attribute to read
- `productIdPatterns`: Regex with capture group

**Reserved value `"_PDP_PRODUCT_ID_"`:** For overlay selectors on PDP pages where the product is already identified by `productDetailPageSelectors`, set `productIdSelector` to `"_PDP_PRODUCT_ID_"` — `productIdAttribute` and `productIdPatterns` should be omitted (they are not required by the validator when using this reserved value).

**`urlPatterns` in overlaySelectors:** Default `[".*"]`. These only test for URL match (no capture group needed).

### Output and Validate

Write the selectors JSON file, then validate:
```bash
python scripts/pageconfig.py validate <path-to-selectors.json>
```
