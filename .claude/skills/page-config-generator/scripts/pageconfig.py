#!/usr/bin/env python3
"""PageConfig generator, validator, and merger for the browser-overlay extension.

Commands:
  init      Generate a PageConfig JSON template with defaults and TODO placeholders
  validate  Validate an existing PageConfig JSON against the schema
  merge     Merge selector data into an existing PageConfig JSON
"""

import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Schema constants
# ---------------------------------------------------------------------------

REQUIRED_FIELDS = [
    'domains', 'pathPatterns', 'productIdFormat', 'productIdMappings',
    'sidebarShift', 'overlaySelectors', 'productDetailPageSelectors',
]

RECOMMENDED_FIELDS = [
    'features', 'gaLevel1PageSelectors', 'styleDefinitions',
]

SIDEBAR_SHIFT_VALUES = ['MARGIN', 'PADDING', 'NONE']
OVERLAY_METHODS = ['NEW_PARENT', 'ABSOLUTE']
PRODUCT_LEVELS = ['parent_product_id', 'product_id', 'option_id']
FEATURE_FLAGS = ['singlePageApp', 'infiniteMutation', 'ignoreHashChange']
GA_PAGE_SELECTOR_KEYS = ['search', 'category', 'pdp']

REQUIRED_SELECTOR_FIELDS = [
    'selector', 'productIdSelector',
    'overlaySelector', 'overlayMethod', 'overlayOptions',
]

PDP_ID_SELECTOR = '_PDP_PRODUCT_ID_'

REQUIRED_PDP_FIELDS = ['urlPattern']

# ---------------------------------------------------------------------------
# Template generation
# ---------------------------------------------------------------------------


def build_template(domains: list[str], spa: bool, infinite_scroll: bool,
                   ignore_hash_change: bool, sidebar_shift: str) -> dict:
    """Build a PageConfig template with sensible defaults and TODO placeholders."""
    features = {
        'singlePageApp': spa,
        'infiniteMutation': infinite_scroll,
        'ignoreHashChange': ignore_hash_change,
    }

    config = {
        'domains': domains,
        'pathPatterns': ['.*'],
        'productIdFormat': '{}',
        'productIdMappings': {},
        'sidebarShift': sidebar_shift,
        'features': features,
        'gaLevel1PageSelectors': {
            'search': {'urlPattern': ''},
            'category': {'urlPattern': ''},
            'pdp': {'urlPattern': ''},
        },
        'styleDefinitions': [],
        'overlaySelectors': [
            {
                'urlPatterns': ['.*'],
                'selectors': [
                    {
                        'selector': 'TODO',
                        'productIdSelector': 'TODO',
                        'productIdAttribute': 'TODO',
                        'productIdPatterns': ['TODO'],
                        'overlaySelector': 'TODO',
                        'overlayMethod': 'NEW_PARENT',
                        'overlayOptions': {},
                        'overlayContainerClasses': [],
                        'overlayContainerStyles': {},
                        'productImageSelector': 'TODO',
                        'productImageAttribute': 'TODO',
                        'productImagePatterns': ['(.*)'],
                    }
                ],
            }
        ],
        'productDetailPageSelectors': [
            {
                'urlPattern': 'TODO',
                'productIdSelector': 'TODO',
                'productIdAttribute': 'TODO',
                'productIdPatterns': ['TODO'],
            }
        ],
    }

    config['sidebarShiftSelector'] = 'body' if sidebar_shift != 'NONE' else ''

    return {'pageConfigs': [config]}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _is_selectors_only(config: dict) -> bool:
    """Detect a selectors-only file (has selector arrays but no API-config fields)."""
    has_selectors = ('overlaySelectors' in config
                     or 'productDetailPageSelectors' in config)
    has_api_fields = any(f in config for f in
                         ('domains', 'pathPatterns', 'productIdFormat',
                          'sidebarShift'))
    return has_selectors and not has_api_fields


def validate_config(config: dict) -> tuple[list[str], list[str]]:
    """Validate a PageConfig dict. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    selectors_only = _is_selectors_only(config)

    # -- Required top-level fields --
    for field in REQUIRED_FIELDS:
        if field not in config:
            if selectors_only:
                pass  # skip — selectors-only files omit API-config fields
            else:
                errors.append(f'Missing required field: {field}')

    # -- Recommended top-level fields --
    for field in RECOMMENDED_FIELDS:
        if field not in config:
            if not selectors_only:
                warnings.append(f'Recommended field missing: {field}')

    # -- domains --
    domains = config.get('domains')
    if isinstance(domains, list):
        if not domains:
            errors.append('domains: must contain at least one entry')
        for d in domains:
            if d == 'TODO':
                warnings.append('domains: contains TODO placeholder')
    elif domains is not None:
        errors.append('domains: must be an array')

    # -- pathPatterns --
    path_patterns = config.get('pathPatterns')
    if isinstance(path_patterns, list):
        for p in path_patterns:
            _validate_pattern_entry(p, 'pathPatterns', errors)
    elif path_patterns is not None:
        errors.append('pathPatterns: must be an array')

    # -- sidebarShift --
    sidebar = config.get('sidebarShift')
    if sidebar is not None and sidebar not in SIDEBAR_SHIFT_VALUES:
        errors.append(
            f'sidebarShift: invalid value "{sidebar}" '
            f'(must be one of {SIDEBAR_SHIFT_VALUES})'
        )

    if 'sidebarShiftSelector' not in config:
        if sidebar in ('MARGIN', 'PADDING'):
            warnings.append(
                f'sidebarShiftSelector: missing — runtime falls back to '
                f'document.body when sidebarShift is "{sidebar}"')
    else:
        shift_sel = config.get('sidebarShiftSelector')
        if sidebar in ('MARGIN', 'PADDING') and not shift_sel:
            warnings.append(
                f'sidebarShiftSelector: empty — runtime falls back to '
                f'document.body when sidebarShift is "{sidebar}"')
        elif shift_sel == 'TODO':
            warnings.append('sidebarShiftSelector: contains TODO placeholder')

    # -- features --
    features = config.get('features')
    if isinstance(features, dict):
        for key in features:
            if key not in FEATURE_FLAGS:
                warnings.append(f'features: unknown flag "{key}"')
        for flag in FEATURE_FLAGS:
            if flag not in features:
                warnings.append(
                    f'features: missing "{flag}" — all three flags should be '
                    f'explicitly set (defaults to false at runtime)')
    elif features is not None:
        errors.append('features: must be an object')

    # -- productIdFormat --
    pid_fmt = config.get('productIdFormat')
    if isinstance(pid_fmt, str):
        if '{}' not in pid_fmt:
            warnings.append(
                'productIdFormat: missing {{}} placeholder'
            )
    elif pid_fmt is not None:
        errors.append('productIdFormat: must be a string')

    # -- productIdMappings --
    pid_map = config.get('productIdMappings')
    if pid_map is not None and not isinstance(pid_map, dict):
        errors.append('productIdMappings: must be an object')

    # -- productIdType --
    pid_type = config.get('productIdType')
    if pid_type is not None and pid_type not in PRODUCT_LEVELS:
        errors.append(
            f'productIdType: invalid value "{pid_type}" '
            f'(must be one of {PRODUCT_LEVELS})'
        )

    # -- iframeSelectors --
    iframe_sels = config.get('iframeSelectors')
    if iframe_sels is not None:
        if not isinstance(iframe_sels, list):
            errors.append('iframeSelectors: must be an array')
        else:
            for i, s in enumerate(iframe_sels):
                if not isinstance(s, str):
                    errors.append(f'iframeSelectors[{i}]: must be a string')

    # -- gaLevel1PageSelectors --
    ga_sels = config.get('gaLevel1PageSelectors')
    if isinstance(ga_sels, dict):
        missing_keys = [k for k in GA_PAGE_SELECTOR_KEYS if k not in ga_sels]
        if missing_keys:
            warnings.append(
                f'gaLevel1PageSelectors: missing standard key(s) '
                f'{missing_keys} — all 3 keys ({GA_PAGE_SELECTOR_KEYS}) should '
                f'be present. Use empty urlPattern strings when no '
                f'categorization is needed.')
        non_standard = [k for k in ga_sels if k not in GA_PAGE_SELECTOR_KEYS]
        if non_standard:
            warnings.append(
                f'gaLevel1PageSelectors: non-standard key(s) '
                f'{non_standard} — expected keys are {GA_PAGE_SELECTOR_KEYS}. '
                f'GA page type classification may not work.')
        for key, val in ga_sels.items():
            if not isinstance(val, dict):
                errors.append(
                    f'gaLevel1PageSelectors.{key}: must be an object')
            elif 'urlPattern' not in val:
                warnings.append(
                    f'gaLevel1PageSelectors.{key}: missing "urlPattern"')
            elif isinstance(val['urlPattern'], str):
                _validate_regex(val['urlPattern'],
                                f'gaLevel1PageSelectors.{key}.urlPattern', errors)
    elif ga_sels is not None:
        errors.append('gaLevel1PageSelectors: must be an object')

    # -- overlaySelectors --
    overlay_sels = config.get('overlaySelectors')
    if isinstance(overlay_sels, list):
        for i, entry in enumerate(overlay_sels):
            _validate_overlay_selector(entry, i, errors, warnings)
    elif overlay_sels is not None:
        errors.append('overlaySelectors: must be an array')

    # -- productDetailPageSelectors --
    pdp_sels = config.get('productDetailPageSelectors')
    if isinstance(pdp_sels, list):
        for i, entry in enumerate(pdp_sels):
            _validate_pdp_selector(entry, i, errors, warnings)
    elif pdp_sels is not None:
        errors.append('productDetailPageSelectors: must be an array')

    # -- styleDefinitions --
    style_defs = config.get('styleDefinitions')
    if isinstance(style_defs, list):
        for i, entry in enumerate(style_defs):
            if not isinstance(entry, dict):
                errors.append(f'styleDefinitions[{i}]: must be an object')
                continue
            if 'selector' not in entry:
                errors.append(f'styleDefinitions[{i}]: missing "selector"')
            if 'styles' not in entry:
                errors.append(f'styleDefinitions[{i}]: missing "styles"')
    elif style_defs is not None:
        errors.append('styleDefinitions: must be an array')

    return errors, warnings


def _validate_overlay_selector(entry: dict, idx: int,
                                errors: list[str], warnings: list[str]) -> None:
    prefix = f'overlaySelectors[{idx}]'
    if not isinstance(entry, dict):
        errors.append(f'{prefix}: must be an object')
        return

    if 'urlPatterns' not in entry:
        errors.append(f'{prefix}: missing "urlPatterns"')
    elif isinstance(entry['urlPatterns'], list):
        for p in entry['urlPatterns']:
            _validate_pattern_entry(p, f'{prefix}.urlPatterns', errors)

    selectors = entry.get('selectors')
    if selectors is None:
        errors.append(f'{prefix}: missing "selectors"')
    elif isinstance(selectors, list):
        for j, sel in enumerate(selectors):
            _validate_selector(sel, f'{prefix}.selectors[{j}]', errors, warnings)
    else:
        errors.append(f'{prefix}.selectors: must be an array')


def _validate_selector(sel: dict, prefix: str,
                       errors: list[str], warnings: list[str]) -> None:
    if not isinstance(sel, dict):
        errors.append(f'{prefix}: must be an object')
        return

    for field in REQUIRED_SELECTOR_FIELDS:
        if field not in sel:
            errors.append(f'{prefix}: missing "{field}"')

    # Conditionally require productIdAttribute/productIdPatterns
    if sel.get('productIdSelector') != PDP_ID_SELECTOR:
        for field in ['productIdAttribute', 'productIdPatterns']:
            if field not in sel:
                errors.append(f'{prefix}: missing "{field}"')

    # Check for TODO placeholders
    for field in ['selector', 'productIdSelector', 'productIdAttribute',
                  'overlaySelector', 'productImageSelector',
                  'productImageAttribute']:
        val = sel.get(field)
        if val == 'TODO':
            warnings.append(f'{prefix}.{field}: contains TODO placeholder')

    # Validate overlayMethod
    method = sel.get('overlayMethod')
    if method is not None and method not in OVERLAY_METHODS:
        errors.append(
            f'{prefix}.overlayMethod: invalid value "{method}" '
            f'(must be one of {OVERLAY_METHODS})'
        )

    # Validate productIdPatterns regexes and capture groups
    patterns = sel.get('productIdPatterns')
    if isinstance(patterns, list):
        for p in patterns:
            _validate_product_id_pattern_entry(
                p, f'{prefix}.productIdPatterns', errors, warnings)

    # Validate productImagePatterns regexes and capture groups
    img_patterns = sel.get('productImagePatterns')
    if isinstance(img_patterns, list):
        for p in img_patterns:
            _validate_product_id_pattern_entry(
                p, f'{prefix}.productImagePatterns', errors, warnings)

    # Validate paired fields: productImageSelector requires productImageAttribute
    if sel.get('productImageSelector') and not sel.get('productImageAttribute'):
        errors.append(
            f'{prefix}.productImageAttribute: required when '
            f'productImageSelector is set')

    # Validate overlayContainerClasses type
    classes = sel.get('overlayContainerClasses')
    if classes is not None and not isinstance(classes, list):
        errors.append(f'{prefix}.overlayContainerClasses: must be an array')

    # Validate overlayContainerStyles type
    styles = sel.get('overlayContainerStyles')
    if styles is not None and not isinstance(styles, dict):
        errors.append(f'{prefix}.overlayContainerStyles: must be an object')

    # Validate productIdType override
    pid_type = sel.get('productIdType')
    if pid_type is not None and pid_type not in PRODUCT_LEVELS:
        errors.append(
            f'{prefix}.productIdType: invalid value "{pid_type}" '
            f'(must be one of {PRODUCT_LEVELS})'
        )


def _validate_pdp_selector(entry: dict, idx: int,
                            errors: list[str], warnings: list[str]) -> None:
    prefix = f'productDetailPageSelectors[{idx}]'
    if not isinstance(entry, dict):
        errors.append(f'{prefix}: must be an object')
        return

    for field in REQUIRED_PDP_FIELDS:
        if field not in entry:
            errors.append(f'{prefix}: missing "{field}"')

    url_pattern = entry.get('urlPattern')
    if isinstance(url_pattern, str):
        if url_pattern == 'TODO':
            warnings.append(f'{prefix}.urlPattern: contains TODO placeholder')
        else:
            _validate_regex(url_pattern, f'{prefix}.urlPattern', errors)
    elif isinstance(url_pattern, dict):
        _validate_pattern_object(url_pattern, f'{prefix}.urlPattern', errors)

    for field in ['productIdSelector', 'productIdAttribute']:
        val = entry.get(field)
        if val == 'TODO':
            warnings.append(f'{prefix}.{field}: contains TODO placeholder')

    # Paired fields: productIdSelector requires productIdAttribute
    if entry.get('productIdSelector') and not entry.get('productIdAttribute'):
        errors.append(
            f'{prefix}.productIdAttribute: required when '
            f'productIdSelector is set')

    patterns = entry.get('productIdPatterns')
    if isinstance(patterns, list):
        for p in patterns:
            _validate_product_id_pattern_entry(
                p, f'{prefix}.productIdPatterns', errors, warnings)

    pid_type = entry.get('productIdType')
    if pid_type is not None and pid_type not in PRODUCT_LEVELS:
        errors.append(
            f'{prefix}.productIdType: invalid value "{pid_type}" '
            f'(must be one of {PRODUCT_LEVELS})'
        )


def _validate_regex(pattern: str, context: str, errors: list[str]) -> None:
    try:
        re.compile(pattern)
    except re.error as exc:
        errors.append(f'{context}: invalid regex "{pattern}" ({exc})')


def _validate_pattern_object(obj: dict, context: str,
                              errors: list[str]) -> None:
    """Validate a PatternSubstitution object ({pattern, substitution})."""
    if 'pattern' not in obj:
        errors.append(f'{context}: pattern object missing "pattern" field')
    else:
        _validate_regex(obj['pattern'], context, errors)


def _has_capture_group(pattern: str) -> bool:
    """Check if a regex pattern contains a capture group (not a non-capturing group)."""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2  # skip escaped character
            continue
        if pattern[i] == '(' and i + 1 < len(pattern) and pattern[i + 1] != '?':
            return True
        i += 1
    return False


def _validate_product_id_pattern_entry(entry, context: str,
                                        errors: list[str],
                                        warnings: list[str]) -> None:
    """Validate a ProductIdPattern entry and warn if missing capture group."""
    _validate_pattern_entry(entry, context, errors)
    pattern = None
    if isinstance(entry, str) and entry != 'TODO':
        pattern = entry
    elif isinstance(entry, dict) and 'pattern' in entry:
        pattern = entry['pattern']
    if pattern and not _has_capture_group(pattern):
        warnings.append(
            f'{context}: pattern "{pattern}" has no capture group — '
            f'runtime uses match[1], so a capturing group () is required')


def _validate_pattern_entry(entry, context: str, errors: list[str]) -> None:
    """Validate a ProductIdPattern entry (string regex or pattern object)."""
    if isinstance(entry, str):
        if entry != 'TODO':
            _validate_regex(entry, context, errors)
    elif isinstance(entry, dict):
        _validate_pattern_object(entry, context, errors)
    else:
        errors.append(f'{context}: must be a string or pattern object')


# ---------------------------------------------------------------------------
# Merge
# ---------------------------------------------------------------------------


def deep_merge(base: dict, overlay: dict) -> dict:
    """Recursively merge overlay into base. Lists are replaced, not appended."""
    merged = dict(base)
    for key, value in overlay.items():
        if (key in merged and isinstance(merged[key], dict)
                and isinstance(value, dict)):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    sidebar = args.sidebar_shift or 'NONE'
    config = build_template(
        domains=args.domain,
        spa=args.spa,
        infinite_scroll=args.infinite_scroll,
        ignore_hash_change=args.ignore_hash_change,
        sidebar_shift=sidebar,
    )

    output = json.dumps(config, indent=2) + '\n'

    if args.output:
        Path(args.output).write_text(output)
        print(f'\u2713 PageConfig template written to {args.output}')
    else:
        print(output, end='')

    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.config)
    if not path.exists():
        print(f'\u2717 File not found: {path}', file=sys.stderr)
        return 1

    try:
        config = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        print(f'\u2717 Invalid JSON: {exc}', file=sys.stderr)
        return 1

    # Support both flat config and { "pageConfigs": [...] } wrapper
    if 'pageConfigs' in config and isinstance(config['pageConfigs'], list):
        configs = config['pageConfigs']
        if not configs:
            print('\u2717 pageConfigs array is empty', file=sys.stderr)
            return 1
        all_errors = []
        all_warnings = []
        for i, cfg in enumerate(configs):
            prefix = f'pageConfigs[{i}]: ' if len(configs) > 1 else ''
            errs, warns = validate_config(cfg)
            all_errors.extend(f'{prefix}{e}' for e in errs)
            all_warnings.extend(f'{prefix}{w}' for w in warns)
        errors, warnings = all_errors, all_warnings
    else:
        errors, warnings = validate_config(config)

    for w in warnings:
        print(f'\u26a0 {w}')

    for e in errors:
        print(f'\u2717 {e}')

    todo_count = sum(1 for w in warnings if 'TODO placeholder' in w)

    if errors:
        print(f'\n\u2717 Validation failed: {len(errors)} error(s), '
              f'{len(warnings)} warning(s)')
        if todo_count:
            print(f'  {todo_count} TODO field(s) remaining')
        return 1

    if warnings:
        print(f'\n\u2713 Valid with {len(warnings)} warning(s)')
        if todo_count:
            print(f'  {todo_count} TODO field(s) remaining')
    else:
        print('\u2713 Valid')

    return 0


def cmd_merge(args: argparse.Namespace) -> int:
    config_path = Path(args.config)
    selectors_path = Path(args.selectors)

    if not config_path.exists():
        print(f'\u2717 Config file not found: {config_path}', file=sys.stderr)
        return 1
    if not selectors_path.exists():
        print(f'\u2717 Selectors file not found: {selectors_path}', file=sys.stderr)
        return 1

    try:
        config = json.loads(config_path.read_text())
    except json.JSONDecodeError as exc:
        print(f'\u2717 Invalid JSON in config: {exc}', file=sys.stderr)
        return 1

    try:
        selectors = json.loads(selectors_path.read_text())
    except json.JSONDecodeError as exc:
        print(f'\u2717 Invalid JSON in selectors: {exc}', file=sys.stderr)
        return 1

    # Unwrap if needed for merging
    wrapped = 'pageConfigs' in config and isinstance(config['pageConfigs'], list)
    if wrapped:
        if not config['pageConfigs']:
            print('\u2717 pageConfigs array is empty', file=sys.stderr)
            return 1
        inner = config['pageConfigs'][0]
    else:
        inner = config

    merged = deep_merge(inner, selectors)

    errors, warnings = validate_config(merged)
    for w in warnings:
        print(f'\u26a0 {w}')
    for e in errors:
        print(f'\u2717 {e}')

    if errors:
        print(f'\n\u2717 Merge produced invalid config: {len(errors)} error(s)')
        return 1

    # Re-wrap if input was wrapped
    final = {'pageConfigs': [merged]} if wrapped else merged
    output = json.dumps(final, indent=2) + '\n'

    if args.output:
        Path(args.output).write_text(output)
        print(f'\u2713 Merged config written to {args.output}')
    else:
        config_path.write_text(output)
        print(f'\u2713 Merged config written back to {config_path}')

    return 0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description='PageConfig generator, validator, and merger',
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    # -- init --
    p_init = subparsers.add_parser('init', help='Generate a PageConfig template')
    p_init.add_argument('--domain', required=True, nargs='+',
                        help='Domain(s) (e.g. example.com shop.example.com)')
    p_init.add_argument('--output', '-o',
                        help='Output file path (default: stdout)')
    p_init.add_argument('--spa', action='store_true',
                        help='Enable singlePageApp feature flag')
    p_init.add_argument('--infinite-scroll', action='store_true',
                        help='Enable infiniteMutation feature flag')
    p_init.add_argument('--ignore-hash-change', action='store_true',
                        help='Enable ignoreHashChange feature flag')
    p_init.add_argument('--sidebar-shift', choices=SIDEBAR_SHIFT_VALUES,
                        help='Sidebar shift method (default: NONE)')

    # -- validate --
    p_validate = subparsers.add_parser('validate',
                                        help='Validate a PageConfig JSON file')
    p_validate.add_argument('config', help='Path to the PageConfig JSON file')

    # -- merge --
    p_merge = subparsers.add_parser('merge',
                                    help='Merge selectors into a PageConfig')
    p_merge.add_argument('config', help='Path to the base PageConfig JSON file')
    p_merge.add_argument('--selectors', '-s', required=True,
                         help='Path to the selectors JSON file to merge')
    p_merge.add_argument('--output', '-o',
                         help='Output file path (default: overwrite config)')

    args = parser.parse_args()

    commands = {
        'init': cmd_init,
        'validate': cmd_validate,
        'merge': cmd_merge,
    }

    return commands[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
