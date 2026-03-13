# PageConfig Reference

Complete reference for the `PageConfig` interface used by the browser-overlay extension to identify products and render overlays on e-commerce sites.

**Source interface:** `src/_common/models/site-overlay.model.ts`
**API response:** Returned as `pageConfigs` array in the `PageConfigsResponse` object.

---

## Table of Contents

- [Top-Level Properties](#top-level-properties)
  - [domains](#domains)
  - [pathPatterns](#pathpatterns)
  - [productIdFormat](#productidformat)
  - [productIdMappings](#productidmappings)
  - [productIdType](#productidtype)
  - [validProductIdTypes](#validproductidtypes)
  - [sidebarShift](#sidebarshift)
  - [sidebarShiftSelector](#sidebarshiftselector)
  - [features](#features)
  - [iframeSelectors](#iframeselectors)
  - [gaLevel1PageSelectors](#galevel1pageselectors)
  - [styleDefinitions](#styledefinitions)
  - [overlaySelectors](#overlayselectors)
  - [productDetailPageSelectors](#productdetailpageselectors)
- [ProductDetailPageSelector Properties](#productdetailpageselector-properties)
  - [urlPattern](#pdp-urlpattern)
  - [productIdSelector](#pdp-productidselector)
  - [productIdAttribute](#pdp-productidattribute)
  - [productIdPatterns](#pdp-productidpatterns)
  - [productIdType (override)](#pdp-productidtype)
  - [productIdFormat (override)](#pdp-productidformat)
  - [modelPickerSelector](#pdp-modelpickerselector)
- [OverlaySelector Properties](#overlayselector-properties)
  - [urlPatterns](#overlay-urlpatterns)
  - [selectors](#overlay-selectors)
- [Selector Properties (overlay)](#selector-properties)
  - [selector](#sel-selector)
  - [productIdSelector](#sel-productidselector)
  - [productIdAttribute](#sel-productidattribute)
  - [productIdPatterns](#sel-productidpatterns)
  - [overlaySelector](#sel-overlayselector)
  - [overlayMethod](#sel-overlaymethod)
  - [overlayOptions](#sel-overlayoptions)
  - [overlayContainerStyles](#sel-overlaycontainerstyles)
  - [overlayContainerClasses](#sel-overlaycontainerclasses)
  - [productImageSelector](#sel-productimageselector)
  - [productImageAttribute](#sel-productimageattribute)
  - [productImagePatterns](#sel-productimagepatterns)
  - [productIdType (override)](#sel-productidtype)
  - [productIdFormat (override)](#sel-productidformat)
- [StyleDefinition Properties](#styledefinition-properties)
  - [selector](#style-selector)
  - [styles](#style-styles)
- [Supporting Types](#supporting-types)
- [Full Bloomreach Example](#full-bloomreach-example)

---

## Top-Level Properties

### `domains`

| | |
|---|---|
| **Path** | `pageConfig.domains` |
| **Type** | `Array<string>` |
| **Required** | Yes |
| **Source** | API config — set per client site during onboarding |
| **When provided** | Always. Every PageConfig must specify at least one domain. |
| **Purpose** | The extension checks the current tab's hostname against these domain patterns. For the config to apply, the hostname must match at least one entry in `domains` AND the path must match at least one entry in `pathPatterns`. Any page matching both is considered a "supported page" and the browser action button indicates this. |

**Bloomreach example:**
```json
"domains": ["bloomreach.com"]
```

---

### `pathPatterns`

| | |
|---|---|
| **Path** | `pageConfig.pathPatterns` |
| **Type** | `Array<string>` |
| **Required** | Yes |
| **Source** | API config — set per client site during onboarding |
| **When provided** | Always. Works together with `domains` to determine which pages the extension activates on. |
| **Purpose** | Regular expression patterns matched against the URL path (everything after the hostname). Together with `domains`, determines whether a page is "supported." Use `".*"` to match all paths on matching domains. |

**Bloomreach example:**
```json
"pathPatterns": [".*"]
```
*Matches all paths on bloomreach.com.*

---

### `productIdFormat`

| | |
|---|---|
| **Path** | `pageConfig.productIdFormat` |
| **Type** | `string` |
| **Required** | Yes |
| **Source** | API config — set per client site during onboarding |
| **When provided** | Always present. Most configs use `"{}"` (passthrough). |
| **Purpose** | A format string for converting product IDs extracted from the page into the IDs used to request data from the API. Contains a `{}` placeholder that gets replaced with the extracted product ID. This enables multiple client sites that use the same raw IDs to refer to different products — a prefix/suffix can be added to make them unique across sites. For forward compatibility, brackets containing content (e.g., `{prefix}`) should be ignored by older extension versions. |

**Bloomreach example:**
```json
"productIdFormat": "{}"
```
*Passthrough — the extracted ID is used as-is.*

> **Note:** Can be overridden at the `productDetailPageSelectors[]` or `overlaySelectors[].selectors[]` level.

---

### `productIdMappings`

| | |
|---|---|
| **Path** | `pageConfig.productIdMappings` |
| **Type** | `ObjectMap<string>` (key-value map of string → string) |
| **Required** | Yes (can be empty `{}`) |
| **Source** | API config — manually configured for demos/testing |
| **When provided** | Primarily for testing and sales demos. Should only contain mappings for a limited number of products (~20). |
| **Purpose** | Manual overrides that map product IDs extracted from the site (after `productIdFormat` is applied) to specific product IDs to request data for. If both `productIdFormat` and `productIdMappings` are defined, `productIdFormat` is applied first, so mappings should be from the formatted ID to the exact data ID. |

**Bloomreach example:**
```json
"productIdMappings": {}
```
*No manual overrides — all IDs are used as extracted.*

---

### `productIdType`

| | |
|---|---|
| **Path** | `pageConfig.productIdType` |
| **Type** | `ProductLevel` enum — `"parent_product_id"` \| `"product_id"` \| `"option_id"` |
| **Required** | Optional |
| **Source** | API config — set based on the client's product hierarchy |
| **When provided** | When the site has a default product level that applies globally. |
| **Purpose** | Specifies the default product hierarchy level for IDs extracted from this site. Determines how the extension categorizes and requests data for products. Can be overridden at the selector level. |

**Bloomreach example:**
```json
"productIdType": "option_id"
```
*Products are identified at the option (variant/SKU) level.*

---

### `validProductIdTypes`

| | |
|---|---|
| **Path** | `pageConfig.validProductIdTypes` |
| **Type** | `Array<ProductLevel>` |
| **Required** | Optional |
| **Source** | API config — set based on the client's product data |
| **When provided** | When the site supports multiple product levels and the user should be able to switch between them. |
| **Purpose** | Defines which product hierarchy levels are available for selection in the extension UI. The user can switch between these levels (e.g., viewing data at parent vs. option level). |

> **Note:** Used by `SiteOverlayService.getValidProductLevels()` to control which product levels appear in the sidebar toggle UI.

**Bloomreach example:**
```json
"validProductIdTypes": ["parent_product_id", "option_id"]
```
*Users can toggle between parent product and option (SKU) level views.*

---

### `sidebarShift`

| | |
|---|---|
| **Path** | `pageConfig.sidebarShift` |
| **Type** | `SidebarShift` — `"MARGIN"` \| `"PADDING"` \| `"NONE"` |
| **Required** | Yes |
| **Source** | API config — determined during site integration testing |
| **When provided** | Always. Controls how the extension avoids obscuring page content. |
| **Purpose** | Determines whether and how to push page content aside when the sidebar is open. **`"MARGIN"`** sets a margin on the target element equal to sidebar width. **`"PADDING"`** sets padding instead (useful when margin doesn't work due to layout). **`"NONE"`** does not shift — sidebar overlaps content. Note: `"MARGIN"` does not work when the page has absolute-positioned elements. If unset or unrecognized, defaults to `"NONE"`. |

**Bloomreach example:**
```json
"sidebarShift": "MARGIN"
```
*The page content is pushed aside using a margin when the sidebar opens.*

---

### `sidebarShiftSelector`

| | |
|---|---|
| **Path** | `pageConfig.sidebarShiftSelector` |
| **Type** | `string` |
| **Required** | Optional (runtime falls back to `document.body` when missing) |
| **Source** | API config — determined by inspecting the client site's DOM structure |
| **When provided** | When `sidebarShift` is `"MARGIN"` or `"PADDING"`. |
| **Purpose** | A jQuery/CSS selector identifying which DOM element receives the margin or padding when the sidebar opens. Typically targets the main page wrapper or body element. |

**Bloomreach example:** Not present in the example config (defaults apply).

---

### `features`

| | |
|---|---|
| **Path** | `pageConfig.features` |
| **Type** | `{ [key in Features]: boolean }` — keys: `"singlePageApp"`, `"infiniteMutation"`, `"ignoreHashChange"` |
| **Required** | Recommended (runtime returns `false` for all flags when absent) |
| **Source** | API config — set based on site behavior during integration |
| **When provided** | When site-specific behavior flags are needed. Some production configs omit this field entirely. |
| **Purpose** | Site-specific feature flags / behavior fixes. A fix could impact many clients and might break things, so each is behind a flag. |

| Feature | Purpose |
|---------|---------|
| `singlePageApp` | Enables SPA-aware navigation detection. The extension watches for route changes without full page reloads. |
| `infiniteMutation` | Enables continuous DOM mutation observation. For sites that constantly update their DOM (infinite scroll, live updates), the extension keeps re-scanning for new products. |
| `ignoreHashChange` | Prevents the extension from treating URL hash changes as navigation events. Useful for sites that use hash fragments for UI state rather than page navigation. |

**Bloomreach example:**
```json
"features": {
  "infiniteMutation": true
}
```
*Bloomreach continuously mutates the DOM, so the extension keeps watching for new product elements.*

---

### `iframeSelectors`

| | |
|---|---|
| **Path** | `pageConfig.iframeSelectors` |
| **Type** | `Array<string>` |
| **Required** | Optional |
| **Source** | API config — set when the client site renders products inside iframes |
| **When provided** | Only when the site renders product content inside iframes (e.g., BigCommerce console scenario). |
| **Purpose** | CSS selectors for iframes the extension should inject into and watch for changes. If there is no match, the extension uses `window.document` instead. The extension will inject overlay scripts into matching iframes to detect and overlay products rendered within them. |

**Bloomreach example:**
```json
"iframeSelectors": ["iframe[src*='tools.bloomreach.com/sm/commerce/tools']"]
```
*The extension injects into iframes containing Bloomreach's commerce tools.*

---

### `gaLevel1PageSelectors`

| | |
|---|---|
| **Path** | `pageConfig.gaLevel1PageSelectors` |
| **Type** | `{ search: { urlPattern: string }, category: { urlPattern: string }, pdp: { urlPattern: string } }` |
| **Required** | Recommended (runtime returns `"uncategorized"` when absent) |
| **Source** | API config — set based on the client site's URL structure |
| **When provided** | When analytics page type classification is needed. Some production configs omit this field. |
| **Purpose** | Google Analytics Level 1 page type classification. These URL pattern selectors categorize each page on the site as a search page, category page, or product detail page (PDP) for analytics reporting. Each key contains a `urlPattern` regex matched against the page URL. |

**Bloomreach example:**
```json
"gaLevel1PageSelectors": {
  "search": { "urlPattern": "/search" },
  "category": { "urlPattern": "/category" },
  "pdp": { "urlPattern": "/product/" }
}
```
*Standard keys map to GA tracking categories. Use URL regex patterns matching the site's routing. Always provide all 3 keys — use empty urlPattern strings when no categorization is needed.*

---

### `styleDefinitions`

| | |
|---|---|
| **Path** | `pageConfig.styleDefinitions` |
| **Type** | `Array<StyleDefinition>` |
| **Required** | Recommended (runtime safely removes style element when absent) |
| **Source** | API config — added during integration to fix visual issues |
| **When provided** | When the extension's default overlay styles need adjustment for a specific site. Some production configs omit this field. |
| **Purpose** | Custom CSS rules injected by the extension to fix visual conflicts or adjust overlay appearance on a per-site basis. Each entry targets elements with a CSS selector and applies inline styles. See [StyleDefinition Properties](#styledefinition-properties). |

**Bloomreach example:**
```json
"styleDefinitions": [
  {
    "selector": ".dna-custom-z-index .dna-metric, .dna-custom-z-index .dna-secondary-list, .dna-custom-z-index .dna-badges",
    "styles": {
      "z-index": "60",
      "--dna-metric-value-font-size": "13px !important"
    }
  },
  {
    "selector": ".dna-custom-z-index .dna-badge svg",
    "styles": {
      "height": "12px"
    }
  }
]
```
*Adjusts z-index so overlays appear above Bloomreach's UI, shrinks font size for metric values, and reduces badge icon height to fit the layout.*

---

### `overlaySelectors`

| | |
|---|---|
| **Path** | `pageConfig.overlaySelectors` |
| **Type** | `Array<OverlaySelector>` |
| **Required** | Yes |
| **Source** | API config — configured by inspecting the client site's DOM |
| **When provided** | Always. This is the primary mechanism for finding and overlaying products on listing/grid pages. |
| **Purpose** | Defines how the extension finds product elements on listing pages and where to render overlays. Each `OverlaySelector` contains URL patterns (to match which pages to apply to) and an array of `Selector` objects (the actual DOM selectors for finding products). All overlay selectors with matching URL patterns are used. See [OverlaySelector Properties](#overlayselector-properties) and [Selector Properties](#selector-properties). |

---

### `productDetailPageSelectors`

| | |
|---|---|
| **Path** | `pageConfig.productDetailPageSelectors` |
| **Type** | `Array<ProductDetailPageSelector>` |
| **Required** | Yes |
| **Source** | API config — configured by inspecting the client site's URL and DOM structure |
| **When provided** | Always. Used to detect when the user is on a product detail page (PDP). |
| **Purpose** | Determines if a page is a product detail page and identifies the primary product on it. Each selector tries to extract a product ID — the first one that succeeds is used. If no product ID is found by a selector, the next selector is tried. See [ProductDetailPageSelector Properties](#productdetailpageselector-properties). |

---

## ProductDetailPageSelector Properties

Each entry in the `productDetailPageSelectors` array has these properties:

### <a name="pdp-urlpattern"></a>`urlPattern`

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].urlPattern` |
| **Type** | `ProductIdPattern` — either a `string` (regex) or `{ pattern: string, substitution: string }` |
| **Required** | Yes |
| **Source** | API config — based on the site's URL structure for product pages |
| **When provided** | Always. Every PDP selector starts with URL matching. |
| **Purpose** | A regex matched against the page URL. If the regex contains a capturing group (`$1`), the captured value is used as the primary product ID on the page. If there's no capturing group or it doesn't match, `productIdSelector` is used as a fallback. If no `urlPattern` is specified, this selector applies to all pages. |

**Bloomreach example:**
```json
"urlPattern": ".*"
```
*Matches all URLs — product ID is extracted from the DOM instead of the URL.*

---

### <a name="pdp-productidselector"></a>`productIdSelector`

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].productIdSelector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Optional |
| **Source** | API config — determined by inspecting the site's PDP DOM structure |
| **When provided** | When the product ID cannot be extracted from the URL pattern alone. Used as a fallback when `urlPattern` doesn't produce a product ID. |
| **Purpose** | A jQuery selector to find a DOM element containing the product ID. Only used if `urlPattern` didn't extract an ID. The element's `productIdAttribute` is then read and matched against `productIdPatterns`. |

**Bloomreach example:**
```json
"productIdSelector": "div.br-pc-v1-img-src-container img"
```
*Targets the product card image element to extract the ID from its `src` attribute.*

---

### <a name="pdp-productidattribute"></a>`productIdAttribute`

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].productIdAttribute` |
| **Type** | `string` |
| **Required** | Optional (required when `productIdSelector` is used) |
| **Source** | API config — determined by inspecting which HTML attribute contains the ID |
| **When provided** | When using DOM-based product ID extraction via `productIdSelector`. |
| **Purpose** | The HTML attribute to read from the element matched by `productIdSelector`. Common values: `"href"`, `"src"`, `"innerHTML"`, `"outerHTML"`, `"data-product-id"`. The attribute value is then matched against `productIdPatterns`. |

**Bloomreach example:**
```json
"productIdAttribute": "src"
```
*Reads the `src` attribute of the image element (the image URL contains the product ID).*

---

### <a name="pdp-productidpatterns"></a>`productIdPatterns`

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].productIdPatterns` |
| **Type** | `Array<ProductIdPattern>` — each element is either a `string` (regex) or `{ pattern: string, substitution: string }` |
| **Required** | Optional (required when `productIdSelector` + `productIdAttribute` are used) |
| **Source** | API config — regex crafted based on the ID format in the attribute value |
| **When provided** | When the product ID needs to be extracted from a larger string (e.g., a URL or HTML content). |
| **Purpose** | Regular expressions matched against the value of `productIdAttribute`. When a string, `$1` (first capturing group) is the product ID. When an object with `pattern`/`substitution`, applies the substitution to the matched pattern. The first matching pattern is used. |

**Bloomreach example:**
```json
"productIdPatterns": ["(\\d{4}_\\d{4}_\\d{3})"]
```
*Extracts a product ID in the format `NNNN_NNNN_NNN` (e.g., `1234_5678_001`) from the image src URL. The capture group is required — the runtime uses `match[1]` (first capture group), not the full match.*

---

### <a name="pdp-productidtype"></a>`productIdType` (override)

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].productIdType` |
| **Type** | `ProductLevel` enum — `"parent_product_id"` \| `"product_id"` \| `"option_id"` |
| **Required** | Optional |
| **Source** | API config |
| **When provided** | When this specific PDP selector extracts IDs at a different product level than the top-level `productIdType`. |
| **Purpose** | Overrides the top-level `productIdType` for this specific PDP selector. Useful when a site has multiple PDP formats that expose different product levels. |

**Bloomreach example:** Not present (uses the top-level `productIdType: "option_id"`).

---

### <a name="pdp-productidformat"></a>`productIdFormat` (override)

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].productIdFormat` |
| **Type** | `string` |
| **Required** | Optional |
| **Source** | API config |
| **When provided** | When this specific PDP selector needs a different ID format than the top-level `productIdFormat`. |
| **Purpose** | Overrides the top-level `productIdFormat` for this specific PDP selector. Same `{}` placeholder format as the top-level property. |

**Bloomreach example:** Not present (uses the top-level `productIdFormat: "{}"`).

---

### <a name="pdp-modelpickerselector"></a>`modelPickerSelector`

| | |
|---|---|
| **Path** | `productDetailPageSelectors[].modelPickerSelector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Optional |
| **Source** | API config — set when the site has a model/variant picker on the PDP |
| **When provided** | When the PDP has a UI element for selecting product variants (color, size, etc.) and the extension should watch it for changes. |
| **Purpose** | A jQuery selector for the model/variant picker element on a product detail page. The extension monitors this element for changes to detect when the user switches between product variants, updating the overlay data accordingly. |

**Bloomreach example:** Not present.

---

## OverlaySelector Properties

Each entry in the `overlaySelectors` array has these properties:

### <a name="overlay-urlpatterns"></a>`urlPatterns`

| | |
|---|---|
| **Path** | `overlaySelectors[].urlPatterns` |
| **Type** | `Array<ProductIdPattern>` — each element is either a `string` (regex) or `{ pattern: string, substitution: string }` |
| **Required** | Yes |
| **Source** | API config — set based on which pages should show overlays |
| **When provided** | Always. Determines which pages this set of selectors applies to. |
| **Purpose** | URL patterns matched against the current page URL. All overlay selectors with matching URL patterns are used (unlike PDP selectors where only the first match wins). Use `".*"` to apply to all pages. |

**Bloomreach example:**
```json
"urlPatterns": [".*"]
```
*These selectors apply to all pages on the site.*

---

### <a name="overlay-selectors"></a>`selectors`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors` |
| **Type** | `Array<Selector>` |
| **Required** | Yes |
| **Source** | API config — configured by inspecting the site's product grid DOM |
| **When provided** | Always within an `OverlaySelector`. Each entry defines how to find and overlay products. |
| **Purpose** | The actual DOM selectors for finding product elements, extracting product IDs, and determining where to render overlays. See [Selector Properties](#selector-properties). |

---

## Selector Properties

Each entry in `overlaySelectors[].selectors[]` has these properties:

### <a name="sel-selector"></a>`selector`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].selector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Yes |
| **Source** | API config — set by inspecting the site's product listing DOM |
| **When provided** | Always. This is the primary selector for finding product elements. |
| **Purpose** | A jQuery selector to find outer elements that may contain overlayable products. This is the "root" selector — all other selectors in this `Selector` object are resolved relative to elements matched by this selector. |

**Bloomreach example:**
```json
"selector": "div.br-product-card-v1"
```
*Targets each product card container on the page.*

---

### <a name="sel-productidselector"></a>`productIdSelector`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productIdSelector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Yes |
| **Source** | API config — set by inspecting where the product ID is in the DOM |
| **When provided** | Always. Identifies which element within the product card contains the ID. |
| **Purpose** | A jQuery selector (relative to `selector`) to find elements to extract the product ID from. If this matches more than one element, the first one that matches a product ID pattern and has a supported overlay method is used. If not specified, the element matched by `selector` itself is used. |

**Reserved value `"_PDP_PRODUCT_ID_"`:** When set to `"_PDP_PRODUCT_ID_"`, the overlay skips jQuery find and pattern extraction entirely. Instead, it inherits the product ID already identified by `productDetailPageSelectors`. Use this for overlay selectors on PDP pages where the product is already identified. When using this reserved value, `productIdAttribute` and `productIdPatterns` are not needed and can be omitted.

**Bloomreach example:**
```json
"productIdSelector": "div.br-pc-v1-img-src-container img"
```
*Within each product card, finds the product image element to extract the ID from its `src`.*

---

### <a name="sel-productidattribute"></a>`productIdAttribute`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productIdAttribute` |
| **Type** | `string` |
| **Required** | Yes (not needed when `productIdSelector` is `"_PDP_PRODUCT_ID_"`) |
| **Source** | API config — determined by which HTML attribute contains the product ID |
| **When provided** | Always. Specifies which attribute of the matched element to read. |
| **Purpose** | The HTML attribute of the product ID element to read and match against `productIdPatterns`. Common values: `"href"`, `"src"`, `"innerHTML"`, `"outerHTML"`, `"data-product-id"`. |

**Bloomreach example:**
```json
"productIdAttribute": "src"
```
*Reads the image `src` URL, which contains the product ID pattern.*

---

### <a name="sel-productidpatterns"></a>`productIdPatterns`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productIdPatterns` |
| **Type** | `Array<ProductIdPattern>` — each element is either a `string` (regex) or `{ pattern: string, substitution: string }` |
| **Required** | Yes (not needed when `productIdSelector` is `"_PDP_PRODUCT_ID_"`) |
| **Source** | API config — regex crafted to extract the ID from the attribute value |
| **When provided** | Always. Defines how to extract the product ID from the attribute value. |
| **Purpose** | Regular expressions matched against the value of `productIdAttribute`. For string patterns, `$1` (first capturing group) is the product ID. For `PatternSubstitution` objects, the `substitution` is applied to the match. The first matching pattern is used. |

**Bloomreach example:**
```json
"productIdPatterns": [".*(\\d{4}_\\d{4}_\\d{3}).*"]
```
*Captures the `NNNN_NNNN_NNN` pattern from anywhere in the image URL. The `$1` group extracts just the ID portion.*

---

### <a name="sel-overlayselector"></a>`overlaySelector`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].overlaySelector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Yes |
| **Source** | API config — set by deciding where on the product card the overlay should appear |
| **When provided** | Always. Determines the overlay's anchor element. |
| **Purpose** | A jQuery selector (relative to `selector`) to find elements to apply the overlay to. All matching elements are used. If not specified, the element matched by `selector` itself is used. This is the element the overlay is visually attached to. |

**Bloomreach example:**
```json
"overlaySelector": "div.br-pc-v1-card-body"
```
*The overlay is rendered on the card body area of each product card.*

---

### <a name="sel-overlaymethod"></a>`overlayMethod`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].overlayMethod` |
| **Type** | `OverlayMethod` — `"NEW_PARENT"` \| `"ABSOLUTE"` |
| **Required** | Yes |
| **Source** | API config — determined during integration testing |
| **When provided** | Always. Selectors with unsupported overlay methods are skipped for backwards compatibility. |
| **Purpose** | Determines how the overlay is positioned relative to the target element. |

| Method | Description | Pros | Cons |
|--------|-------------|------|------|
| `NEW_PARENT` | Creates a new container element, replaces the original element in the DOM, adds both the original and the overlay as children of the container. Overlay uses `position: relative`. | Browser handles positioning automatically. Clean DOM structure. | Can break layouts when the original element isn't statically positioned, or when client JS expects the element at a specific DOM position. |
| `ABSOLUTE` | Adds overlays to `<body>` with `position: absolute`, positioned above the target elements. The content script handles positioning on resize/scroll. | Doesn't modify the DOM structure around the target element. | Can cause jerky scrolling/resizing. Problematic when elements are animated or dynamically moved. |

**Default:** `NEW_PARENT`

**Bloomreach example:**
```json
"overlayMethod": "NEW_PARENT"
```

---

### <a name="sel-overlayoptions"></a>`overlayOptions`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].overlayOptions` |
| **Type** | `{}` (object) |
| **Required** | Yes (can be empty `{}`) |
| **Source** | API config |
| **When provided** | Reserved for method-specific configuration options. |
| **Purpose** | Method-specific options for the overlay. Currently **not consumed by the runtime** (dead code) — always pass an empty object `{}`. Included for schema compatibility. |

**Bloomreach example:**
```json
"overlayOptions": {}
```

---

### <a name="sel-overlaycontainerstyles"></a>`overlayContainerStyles`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].overlayContainerStyles` |
| **Type** | `CSSStyleDeclaration` (object with CSS property names as keys) |
| **Required** | Yes (can be empty/omitted) |
| **Source** | API config — added when overlay positioning needs fine-tuning |
| **When provided** | When the overlay container needs additional inline styles (e.g., z-index adjustments). |
| **Purpose** | Additional inline CSS styles applied directly to the overlay container element. Useful for z-index, positioning tweaks, or other visual adjustments that need to be applied per-selector rather than globally via `styleDefinitions`. |

**Bloomreach example:** Not explicitly set in the selector (no special container styles needed).

---

### <a name="sel-overlaycontainerclasses"></a>`overlayContainerClasses`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].overlayContainerClasses` |
| **Type** | `Array<string>` |
| **Required** | Yes (can be empty `[]`) |
| **Source** | API config — added when overlay needs site-specific CSS class hooks |
| **When provided** | When `styleDefinitions` need a class-based hook to target overlays for this specific selector. |
| **Purpose** | CSS classes added to the overlay container element. Typically used in combination with `styleDefinitions` to apply targeted CSS rules. For example, adding `"dna-custom-z-index"` here and then using `.dna-custom-z-index .dna-metric` in `styleDefinitions` to adjust overlay styles. |

**Bloomreach example:**
```json
"overlayContainerClasses": ["dna-custom-z-index"]
```
*Adds a custom class used by `styleDefinitions` to target overlay metrics and badges with z-index and font-size overrides.*

---

### <a name="sel-productimageselector"></a>`productImageSelector`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productImageSelector` |
| **Type** | `string` (jQuery/CSS selector) |
| **Required** | Yes (can be empty — falls back to API-provided image) |
| **Source** | API config — set when the site has accessible product images in the DOM |
| **When provided** | When the product image URL should be extracted from the page DOM rather than from the API data. |
| **Purpose** | A jQuery selector (relative to `selector`) to find an element containing the product image URL. If not specified, the extension uses the product image URL from the API data instead. |

**Bloomreach example:**
```json
"productImageSelector": "div.br-pc-v1-img-src-container img"
```
*Extracts the product image from the same image element used for product ID extraction.*

---

### <a name="sel-productimageattribute"></a>`productImageAttribute`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productImageAttribute` |
| **Type** | `string` |
| **Required** | Yes (when `productImageSelector` is used) |
| **Source** | API config |
| **When provided** | When using DOM-based image extraction via `productImageSelector`. |
| **Purpose** | The HTML attribute from which to extract the product image URL. Common values: `"src"`, `"innerHTML"`. Only used in combination with `productImageSelector`. |

**Bloomreach example:**
```json
"productImageAttribute": "src"
```
*Reads the image URL directly from the `<img>` element's `src` attribute.*

---

### <a name="sel-productimagepatterns"></a>`productImagePatterns`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productImagePatterns` |
| **Type** | `Array<string>` (regex patterns) |
| **Required** | Yes (when `productImageSelector` is used; can use `["(.*)"]` for passthrough) |
| **Source** | API config |
| **When provided** | When using DOM-based image extraction. |
| **Purpose** | Regular expressions matched against the value of `productImageAttribute`. `$1` should capture the image URL. If not specified, the entire attribute value is used as the image URL. |

**Bloomreach example:**
```json
"productImagePatterns": ["(.*)"]
```
*Captures the entire attribute value as the image URL (passthrough).*

---

### <a name="sel-productidtype"></a>`productIdType` (override)

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productIdType` |
| **Type** | `ProductLevel` enum — `"parent_product_id"` \| `"product_id"` \| `"option_id"` |
| **Required** | Optional |
| **Source** | API config |
| **When provided** | When this specific overlay selector extracts IDs at a different product level than the top-level `productIdType`. |
| **Purpose** | Overrides the top-level `productIdType` for this specific overlay selector. |

**Bloomreach example:** Not present (uses the top-level `productIdType: "option_id"`).

---

### <a name="sel-productidformat"></a>`productIdFormat` (override)

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].productIdFormat` |
| **Type** | `string` |
| **Required** | Optional |
| **Source** | API config |
| **When provided** | When this specific overlay selector needs a different ID format than the top-level `productIdFormat`. |
| **Purpose** | Overrides the top-level `productIdFormat` for this specific overlay selector. Same `{}` placeholder format as the top-level property. |

**Bloomreach example:** Not present (uses the top-level `productIdFormat: "{}"`).

---

### <a name="sel-description"></a>`description`

| | |
|---|---|
| **Path** | `overlaySelectors[].selectors[].description` |
| **Type** | `string` |
| **Required** | Optional |
| **Source** | API config — added by config authors for documentation |
| **When provided** | Used in production configs to document what each selector targets. |
| **Purpose** | Informational field ignored by the runtime. Used as inline documentation for config maintainers (e.g., `"Category and Search Grids"`). |

---

## StyleDefinition Properties

Each entry in the `styleDefinitions` array has these properties:

### <a name="style-selector"></a>`selector`

| | |
|---|---|
| **Path** | `styleDefinitions[].selector` |
| **Type** | `string` (CSS selector) |
| **Required** | Yes |
| **Source** | API config — crafted to target specific overlay or page elements |
| **When provided** | When custom CSS rules are needed for the site. |
| **Purpose** | A CSS/jQuery selector targeting the elements to which the styles should be applied. Can target extension overlay elements (prefixed with `.dna-`), page elements, or combinations. |

**Bloomreach example:**
```json
"selector": ".dna-custom-z-index .dna-metric, .dna-custom-z-index .dna-secondary-list, .dna-custom-z-index .dna-badges"
```

---

### <a name="style-styles"></a>`styles`

| | |
|---|---|
| **Path** | `styleDefinitions[].styles` |
| **Type** | `ObjectMap<string>` (CSS property name → CSS value) |
| **Required** | Yes |
| **Source** | API config — CSS properties to fix visual issues |
| **When provided** | When custom CSS rules are needed for the site. |
| **Purpose** | A map of CSS properties and their values to apply to the matched elements. Supports standard CSS properties, CSS custom properties (variables), and `!important` declarations. |

**Bloomreach example:**
```json
"styles": {
  "z-index": "60",
  "--dna-metric-value-font-size": "13px !important"
}
```

---

## Supporting Types

### `ProductLevel` (enum)

```typescript
enum ProductLevel {
  Parent = 'parent_product_id',
  Product = 'product_id',
  Option = 'option_id',
}
```

Represents the hierarchy level of a product identifier:
- **`parent_product_id`** — The top-level product (e.g., "Nike Air Max 90")
- **`product_id`** — A specific product within a parent (e.g., "Nike Air Max 90 - White")
- **`option_id`** — A specific variant/SKU (e.g., "Nike Air Max 90 - White - Size 10")

### `ProductIdPattern` (type)

```typescript
type ProductIdPattern = string | PatternSubstitution;

interface PatternSubstitution {
  pattern: string;
  substitution: string;
}
```

Used wherever regex patterns appear. Two forms:
- **`string`** — A regex where `$1` captures the desired value
- **`{ pattern, substitution }`** — A regex with explicit substitution using `value.replace(regex, substitution)`. **Note:** The object form without `substitution` is technically valid but misleading — without substitution, `match[1]` (first capture group) is still returned, so a capture group is always required regardless of form.

### `SidebarShift` (type)

```typescript
type SidebarShift = 'MARGIN' | 'PADDING' | 'NONE';
```

### `OverlayMethod` (type)

```typescript
type OverlayMethod = 'NEW_PARENT' | 'ABSOLUTE';
```

### `Features` (enum)

```typescript
enum Features {
  singlePageApp = 'singlePageApp',
  infiniteMutation = 'infiniteMutation',
  ignoreHashChange = 'ignoreHashChange',
}
```

---

## Full Bloomreach Example

```json
{
  "pageConfigs": [
    {
      "domains": ["bloomreach.com"],
      "pathPatterns": [".*"],
      "productIdFormat": "{}",
      "productIdMappings": {},
      "productIdType": "option_id",
      "validProductIdTypes": ["parent_product_id", "option_id"],
      "sidebarShift": "MARGIN",
      "sidebarShiftSelector": "body",
      "features": {
        "singlePageApp": false,
        "infiniteMutation": true,
        "ignoreHashChange": false
      },
      "iframeSelectors": [
        "iframe[src*='tools.bloomreach.com/sm/commerce/tools']"
      ],
      "gaLevel1PageSelectors": {
        "search": { "urlPattern": "" },
        "category": { "urlPattern": "" },
        "pdp": { "urlPattern": "" }
      },
      "productDetailPageSelectors": [
        {
          "urlPattern": ".*",
          "productIdSelector": "div.br-pc-v1-img-src-container img",
          "productIdAttribute": "src",
          "productIdPatterns": ["(\\d{4}_\\d{4}_\\d{3})"]
        }
      ],
      "overlaySelectors": [
        {
          "urlPatterns": [".*"],
          "selectors": [
            {
              "selector": "div.br-product-card-v1",
              "productIdSelector": "div.br-pc-v1-img-src-container img",
              "productIdAttribute": "src",
              "productIdPatterns": [
                ".*(\\d{4}_\\d{4}_\\d{3}).*"
              ],
              "overlaySelector": "div.br-pc-v1-card-body",
              "overlayMethod": "NEW_PARENT",
              "overlayOptions": {},
              "overlayContainerClasses": ["dna-custom-z-index"],
              "productImageSelector": "div.br-pc-v1-img-src-container img",
              "productImageAttribute": "src",
              "productImagePatterns": ["(.*)"]
            }
          ]
        }
      ],
      "styleDefinitions": [
        {
          "selector": ".dna-custom-z-index .dna-metric, .dna-custom-z-index .dna-secondary-list, .dna-custom-z-index .dna-badges",
          "styles": {
            "z-index": "60",
            "--dna-metric-value-font-size": "13px !important"
          }
        },
        {
          "selector": ".dna-custom-z-index .dna-badge svg",
          "styles": {
            "height": "12px"
          }
        }
      ]
    }
  ]
}
```
