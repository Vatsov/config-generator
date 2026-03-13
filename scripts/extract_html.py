#!/usr/bin/env python3
from __future__ import annotations

"""Condense HTML pages into compact structural skeletons for Claude analysis.

Strips noise (scripts, styles, SVGs, comments) and deduplicates repeated siblings
to produce a ~5-15KB skeleton that preserves all structural info needed to identify
product cards, IDs, images, and overlay anchors.

Also extracts site hints (SPA detection, infinite scroll, hash navigation, layout).

Usage:
    python extract_html.py /path/to/page.html
    python extract_html.py --max-depth 4 /path/to/page.html
"""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class SiteHintsDetector(HTMLParser):
    """Detect SPA frameworks, infinite scroll, hash navigation, layout hints, and domains."""

    SPA_INDICATORS = {
        'react': ['data-reactroot', 'data-reactid', '__reactFiber', '__reactProps'],
        'react_nextjs': ['__NEXT_DATA__', '_next/static', '_next/image'],
        'react_remix': ['__remixContext', '__remix'],
        'angular': ['ng-version', '_nghost', '_ngcontent', 'ng-app'],
        'vue': ['data-v-', '__VUE__', 'data-server-rendered'],
        'vue_nuxt': ['__NUXT__', '_nuxt/'],
        'svelte': ['__svelte', '__SVELTEKIT_'],
        'ember': ['ember-view', 'data-ember'],
    }

    MUTATION_INDICATORS = re.compile(
        r'infinite[-_]?scroll|load[-_]?more|lazy[-_]?load|'
        r'infinite[-_]?list|virtual[-_]?scroll|endless[-_]?scroll|'
        r'data[-_]?infinite|scroll[-_]?loader|auto[-_]?load',
        re.IGNORECASE,
    )

    def __init__(self):
        super().__init__()
        self.iframes: list[dict] = []
        self._spa_signals: dict[str, list[str]] = {}
        self._mutation_signals: list[str] = []
        self._hash_nav_count = 0
        self._total_link_count = 0
        self._absolute_positioned = 0
        self._detected_domains: list[dict] = []

    def detect_from_raw(self, html: str) -> None:
        """Detect SPA frameworks from raw HTML content (script tags, inline scripts)."""
        for framework, markers in self.SPA_INDICATORS.items():
            for marker in markers:
                if marker in html:
                    if framework not in self._spa_signals:
                        self._spa_signals[framework] = []
                    self._spa_signals[framework].append(marker)

    def _extract_domain(self, url: str, source: str) -> None:
        if not url:
            return
        match = re.match(r'https?://([^/:]+)', url)
        if match:
            hostname = match.group(1)
            entry = {'domain': hostname, 'source': source}
            if entry not in self._detected_domains:
                self._detected_domains.append(entry)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict = dict(attrs)
        cls = attr_dict.get('class', '')

        if tag == 'iframe':
            self.iframes.append({
                'src': attr_dict.get('src', ''),
                'class': cls,
                'id': attr_dict.get('id', ''),
            })

        if tag == 'link' and attr_dict.get('rel') == 'canonical':
            self._extract_domain(attr_dict.get('href', ''), 'canonical')
        if tag == 'base':
            self._extract_domain(attr_dict.get('href', ''), 'base')
        if tag == 'meta' and attr_dict.get('property') == 'og:url':
            self._extract_domain(attr_dict.get('content', ''), 'og:url')

        if cls and self.MUTATION_INDICATORS.search(cls):
            self._mutation_signals.append(cls)
        for attr_name, attr_val in attrs:
            if attr_name.startswith('data-') and self.MUTATION_INDICATORS.search(attr_name):
                self._mutation_signals.append(attr_name)

        for framework, markers in self.SPA_INDICATORS.items():
            for marker in markers:
                for attr_name, attr_val in attrs:
                    if marker in attr_name or (attr_val and marker in attr_val):
                        if framework not in self._spa_signals:
                            self._spa_signals[framework] = []
                        evidence = f'{attr_name}={attr_val}' if attr_val else attr_name
                        if evidence not in self._spa_signals[framework]:
                            self._spa_signals[framework].append(evidence)

        if tag == 'a':
            href = attr_dict.get('href', '')
            if href:
                self._total_link_count += 1
                if href.startswith('#/') or href.startswith('#!/'):
                    self._hash_nav_count += 1

        style = attr_dict.get('style', '')
        if style and re.search(r'position\s*:\s*(absolute|fixed)', style, re.IGNORECASE):
            self._absolute_positioned += 1

    def get_site_hints(self) -> dict:
        spa_detected = len(self._spa_signals) > 0
        hash_ratio = (
            self._hash_nav_count / self._total_link_count
            if self._total_link_count > 0 else 0
        )
        hash_routing = hash_ratio > 0.3 and self._hash_nav_count >= 3

        if self._absolute_positioned >= 3:
            shift_rec = 'PADDING'
            shift_reason = (
                f'Found {self._absolute_positioned} absolute/fixed-positioned elements; '
                f'PADDING recommended to avoid layout glitches'
            )
        else:
            shift_rec = 'MARGIN'
            shift_reason = 'No significant absolute positioning detected; MARGIN is safe'

        return {
            'spa': {
                'detected': spa_detected,
                'frameworks': list(self._spa_signals.keys()),
                'evidence': self._spa_signals,
            },
            'infinite_mutation': {
                'detected': len(self._mutation_signals) > 0,
                'evidence': self._mutation_signals[:10],
            },
            'hash_navigation': {
                'detected': hash_routing,
                'hash_link_count': self._hash_nav_count,
                'total_link_count': self._total_link_count,
            },
            'layout': {
                'absolute_positioned_elements': self._absolute_positioned,
                'sidebar_shift_recommendation': shift_rec,
                'sidebar_shift_reason': shift_reason,
            },
            'domains': self._detected_domains,
            'iframes': self.iframes,
            'has_iframes': len(self.iframes) > 0,
        }


class DOMCondenser(HTMLParser):
    """Strip noise from HTML and output a compact structural skeleton.

    Keeps: tag names, class, id, data-* attributes, img src/alt, a href, text as [text].
    Strips: script, style, noscript, svg, comments, head (except meta/link/base), inline styles.
    Deduplicates: consecutive siblings with same tag+class collapsed into first + count.

    Design: Opening tags are output immediately. Sibling tracking per nesting level
    detects consecutive elements with the same tag+class key. The first instance is
    output in full; subsequent duplicates are skipped entirely (including children)
    and counted. The dedup comment is emitted when a different sibling starts or
    the parent element closes.
    """

    STRIP_TAGS = {'script', 'style', 'noscript', 'svg'}
    SELF_CLOSING_TAGS = {
        'img', 'br', 'hr', 'input', 'meta', 'link', 'base',
        'col', 'embed', 'source', 'track', 'wbr', 'area',
    }
    HEAD_KEEP_TAGS = {'meta', 'link', 'base'}
    MAX_ATTR_LEN = 80
    PRICE_PATTERN = re.compile(r'[\$€£¥₹]\s*\d[\d.,]*\d*')

    def __init__(self, max_depth: int = 0):
        super().__init__()
        self._max_depth = max_depth
        self._output: list[str] = []
        self._strip_depth = 0
        self._in_head = False
        self._depth = 0
        # Sibling dedup: stack of tracking state per nesting level
        # Each entry: {'last_key': str|None, 'dup_count': int}
        self._sibling_track: list[dict] = [{'last_key': None, 'dup_count': 0}]
        # When skipping a duplicate sibling's content
        self._skip_depth = 0

    def _emit_dedup_comment(self) -> None:
        """If duplicates have been counted, emit the ×N comment."""
        if self._sibling_track:
            track = self._sibling_track[-1]
            if track['dup_count'] > 0:
                self._output.append(
                    f'<!-- \u00d7{track["dup_count"]} more siblings with same structure -->\n'
                )
                track['dup_count'] = 0

    def _make_sibling_key(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        """Create a dedup key from tag + class + id.

        Includes id to prevent false dedup of structurally different elements
        that happen to share the same tag (e.g. <div id="root"> vs plain <div>).
        """
        cls = ''
        id_ = ''
        for name, val in attrs:
            if name == 'class' and val:
                cls = ' '.join(sorted(val.split()))
            elif name == 'id' and val:
                id_ = val
        key = tag
        if cls:
            key += f'.{cls}'
        if id_:
            key += f'#{id_}'
        return key

    def _filter_attrs(self, tag: str, attrs: list[tuple[str, str | None]]) -> list[tuple[str, str]]:
        """Filter attributes to keep only structural ones."""
        kept = []
        for name, val in attrs:
            if val is None:
                val = ''
            if name == 'style':
                continue
            if name in ('class', 'id'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if name.startswith('data-'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'img' and name in ('src', 'data-src', 'srcset', 'alt'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'a' and name in ('href', 'title'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'meta' and name in ('name', 'property', 'content', 'charset'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'link' and name in ('rel', 'href'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'base' and name == 'href':
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'input' and name in ('type', 'name', 'value', 'id'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
            if tag == 'iframe' and name in ('src', 'id'):
                kept.append((name, val[:self.MAX_ATTR_LEN]))
                continue
        return kept

    def _format_tag(self, tag: str, attrs: list[tuple[str, str]], self_closing: bool = False) -> str:
        if attrs:
            attr_str = ' '.join(f'{n}="{v}"' for n, v in attrs)
            closing = ' />' if self_closing else '>'
            return f'<{tag} {attr_str}{closing}'
        closing = ' />' if self_closing else '>'
        return f'<{tag}{closing}'

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Track head section
        if tag == 'head':
            self._in_head = True
            return
        if self._in_head:
            if tag in self.HEAD_KEEP_TAGS:
                filtered = self._filter_attrs(tag, attrs)
                self._output.append(self._format_tag(tag, filtered, self_closing=True) + '\n')
            return

        # Strip certain tags entirely
        if tag in self.STRIP_TAGS:
            self._strip_depth += 1
            return
        if self._strip_depth > 0:
            self._strip_depth += 1
            return

        # Skip content inside duplicate siblings
        if self._skip_depth > 0:
            if tag not in self.SELF_CLOSING_TAGS:
                self._skip_depth += 1
            return

        # Max depth enforcement
        self._depth += 1
        if self._max_depth > 0 and self._depth > self._max_depth:
            return

        is_self_closing = tag in self.SELF_CLOSING_TAGS
        sibling_key = self._make_sibling_key(tag, attrs)
        track = self._sibling_track[-1]

        # Check sibling dedup
        if track['last_key'] == sibling_key:
            # Duplicate sibling — skip it entirely
            track['dup_count'] += 1
            if not is_self_closing:
                self._skip_depth = 1
            # Undo the depth increment since we're skipping
            self._depth -= 1
            return

        # Different sibling (or first child) — emit any pending dedup comment
        self._emit_dedup_comment()
        track['last_key'] = sibling_key
        track['dup_count'] = 0

        # Output the opening tag
        filtered = self._filter_attrs(tag, attrs)
        tag_html = self._format_tag(tag, filtered, self_closing=is_self_closing)
        self._output.append(tag_html + '\n')

        # Push new sibling tracking for children
        if not is_self_closing:
            self._sibling_track.append({'last_key': None, 'dup_count': 0})

    def handle_endtag(self, tag: str) -> None:
        if tag == 'head':
            self._in_head = False
            return
        if self._in_head:
            return

        if tag in self.STRIP_TAGS:
            self._strip_depth = max(0, self._strip_depth - 1)
            return
        if self._strip_depth > 0:
            self._strip_depth = max(0, self._strip_depth - 1)
            return

        # Skip content inside duplicate siblings
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return

        was_over_depth = self._max_depth > 0 and self._depth > self._max_depth
        self._depth = max(0, self._depth - 1)
        if was_over_depth:
            return

        if tag in self.SELF_CLOSING_TAGS:
            return

        # Emit any pending dedup comment for children
        self._emit_dedup_comment()
        if len(self._sibling_track) > 1:
            self._sibling_track.pop()

        self._output.append(f'</{tag}>\n')

    def handle_data(self, data: str) -> None:
        if self._strip_depth > 0 or self._in_head or self._skip_depth > 0:
            return
        if self._max_depth > 0 and self._depth > self._max_depth:
            return

        text = data.strip()
        if not text:
            return

        # Check for price patterns
        price_match = self.PRICE_PATTERN.search(text)
        if price_match:
            self._output.append(f'[price: {price_match.group()}]\n')
            return

        # Collapse whitespace-only or very short text
        if len(text) <= 2:
            return

        # Truncate long text
        if len(text) > 60:
            self._output.append(f'[text: {text[:57]}...]\n')
        else:
            self._output.append(f'[text: {text}]\n')

    def handle_comment(self, data: str) -> None:
        pass

    def get_condensed(self) -> str:
        # Emit any remaining dedup comments
        for track in reversed(self._sibling_track):
            if track['dup_count'] > 0:
                self._output.append(
                    f'<!-- \u00d7{track["dup_count"]} more siblings with same structure -->\n'
                )
        return ''.join(self._output)


def condense_file(html_path: Path, max_depth: int = 0) -> dict:
    """Condense a single HTML file into a structural skeleton + site hints."""
    html = html_path.read_text(errors='replace')
    original_bytes = len(html.encode('utf-8', errors='replace'))

    # Detect site hints
    hints_detector = SiteHintsDetector()
    hints_detector.detect_from_raw(html)
    hints_detector.feed(html)
    site_hints = hints_detector.get_site_hints()

    # Condense DOM
    condenser = DOMCondenser(max_depth=max_depth)
    condenser.feed(html)
    condensed = condenser.get_condensed()
    condensed_bytes = len(condensed.encode('utf-8', errors='replace'))

    return {
        'file': str(html_path),
        'condensed_html': condensed,
        'site_hints': site_hints,
        'stats': {
            'original_bytes': original_bytes,
            'condensed_bytes': condensed_bytes,
        },
    }


def find_html_files(path: Path) -> list[Path]:
    """Find all HTML files in a path, including *_files/ subdirectories."""
    if path.is_file():
        parent = path.parent
        stem = path.stem
        files = [path]
        files_dir = parent / f'{stem}_files'
        if files_dir.is_dir():
            files.extend(sorted(files_dir.glob('*.html')))
            files.extend(sorted(files_dir.glob('*.htm')))
        return files

    if path.is_dir():
        files = sorted(path.glob('*.html'))
        files.extend(sorted(path.glob('*.htm')))
        for subdir in sorted(path.iterdir()):
            if subdir.is_dir() and subdir.name.endswith('_files'):
                files.extend(sorted(subdir.glob('*.html')))
                files.extend(sorted(subdir.glob('*.htm')))
        return files

    return []


def main() -> int:
    args = sys.argv[1:]
    max_depth = 0

    if '--max-depth' in args:
        idx = args.index('--max-depth')
        if idx + 1 < len(args):
            try:
                max_depth = int(args[idx + 1])
            except ValueError:
                print('\u2717 --max-depth requires an integer', file=sys.stderr)
                return 1
            args = args[:idx] + args[idx + 2:]
        else:
            print('\u2717 --max-depth requires a value', file=sys.stderr)
            return 1

    if not args:
        print('Usage: python extract_html.py [--max-depth N] <html-file-or-directory>', file=sys.stderr)
        return 1

    target = Path(args[0])
    if not target.exists():
        print(f'\u2717 Path not found: {target}', file=sys.stderr)
        return 1

    html_files = find_html_files(target)
    if not html_files:
        print(f'\u2717 No HTML files found at: {target}', file=sys.stderr)
        return 1

    results = []
    for f in html_files:
        result = condense_file(f, max_depth=max_depth)
        results.append(result)

    # Primary file is the first (main page); iframe files are the rest
    main_result = results[0]

    # If main file has iframes and companion files exist, note them
    iframe_files = []
    if main_result['site_hints']['has_iframes']:
        iframe_files = [
            {'file': r['file'], 'condensed_bytes': r['stats']['condensed_bytes']}
            for r in results[1:]
        ]

    output = {
        'condensed_html': main_result['condensed_html'],
        'site_hints': main_result['site_hints'],
        'stats': main_result['stats'],
        'file': main_result['file'],
    }

    if iframe_files:
        output['iframe_files'] = iframe_files

    if len(results) > 1:
        output['companion_files'] = [
            {
                'file': r['file'],
                'condensed_html': r['condensed_html'],
                'stats': r['stats'],
            }
            for r in results[1:]
        ]

    print(json.dumps(output, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
