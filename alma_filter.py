"""Screen an exported ALMA product manifest offline. Python 3.10+."""
import argparse
import csv
import re
import sys
from urllib.parse import unquote, urlsplit

DEFAULT_TOKENS = ("_sci", ".pbcor", "cont")


VARIANT_LABELS = {
    "tt0": "mtmfs_tt0",
    "tt1": "mtmfs_tt1",
    "alpha": "spectral_index_alpha",
    "contsub": "continuum_subtracted",
}
VARIANTS = (*VARIANT_LABELS.values(), "plain_continuum", "ambiguous", "unknown")
BAND = r"(?:band\s+)?(?:10|[1-9])(?:\.0+)?"
BAND_LIST = re.compile(rf"{BAND}(?:(?:\s*,\s*|\s+){BAND})*", re.I)


def parse_bands(value, *, strict=False):
    """Parse labels such as 'Band 6', '3 6' or '7.0'."""
    if strict:
        text = str(value).strip()
        if not BAND_LIST.fullmatch(text):
            return []
        return sorted({int(n) for n in re.findall(r"[1-9][0-9]?", text)})

    result = set()
    for token in re.findall(r"\d+(?:\.\d+)?", str(value)):
        number = float(token)
        if number.is_integer() and 1 <= number <= 10:
            result.add(int(number))
    return sorted(result)


def filename(url, *, direct_only=False):
    """Return the decoded last component, or an empty string for excluded paths."""
    parts = urlsplit(url.strip())
    name = unquote(parts.path.split("/")[-1])
    if direct_only:
        if "/" in name or "\\" in name:
            return ""
        if parts.netloc and "/datalink/" in unquote(parts.path).lower():
            return ""
    return name


def matches_filename(name, required_strings):
    lower = name.lower()
    return lower.endswith((".fits", ".fits.gz")) and all(
        token.lower() in lower for token in required_strings
    )


def url_passes_filters(url, required_strings=DEFAULT_TOKENS, *, direct_only=False):
    return matches_filename(filename(url, direct_only=direct_only), required_strings)


def classify_variant(name):
    """Classify a decoded candidate filename using complete, delimited labels."""
    labels = set(re.split(r"[._-]+", name.lower()))
    hits = labels.intersection(VARIANT_LABELS)
    if len(hits) > 1:
        return "ambiguous"
    if hits:
        return VARIANT_LABELS[hits.pop()]
    if "cont" in labels and not any(re.fullmatch(r"tt\d+|alpha\d+", x) for x in labels):
        return "plain_continuum"
    return "unknown"


def screen(stream, output, bands, tokens=DEFAULT_TOKENS, *, strict_bands=False,
           direct_only=False, classify=False, variants=None):
    requested = set(bands)
    rows = csv.DictReader(stream)
    required = {"member_ous_uid", "band_list", "access_url"}
    missing = required.difference(rows.fieldnames or [])
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    writer = csv.writer(output, lineterminator="\n")
    header = ["member_ous_uid", "matched_bands", "filename"]
    writer.writerow(header + (["variant"] if classify else []))
    for row in rows:
        uid = (row["member_ous_uid"] or "").strip()
        url = row["access_url"] or ""
        matched = sorted(requested.intersection(
            parse_bands(row["band_list"], strict=strict_bands)
        ))
        if not uid or not matched:
            continue
        name = filename(url, direct_only=direct_only)
        if not matches_filename(name, tokens):
            continue
        fields = [uid, " ".join(map(str, matched)), name]
        if classify or variants is not None:
            variant = classify_variant(name)
            if variants is not None and variant not in variants:
                continue
            if classify:
                fields.append(variant)
        writer.writerow(fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="UTF-8 CSV with one row per product")
    parser.add_argument("--bands", nargs="+", type=int, choices=range(1, 11),
                        default=[3, 6, 7])
    parser.add_argument("--tokens", nargs="+", default=DEFAULT_TOKENS,
                        help="Replace the default required filename substrings")
    parser.add_argument("--strict-bands", action="store_true",
                        help="Skip rows unless the entire band list is explicit and valid")
    parser.add_argument("--direct-only", action="store_true",
                        help="Skip DataLink URL paths and names containing decoded separators")
    parser.add_argument("--classify", action="store_true",
                        help="Append a filename-based variant column")
    parser.add_argument("--variants", nargs="+", choices=VARIANTS,
                        help="Keep only these variants after applying the filename filters")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8-sig", newline="") as stream:
            screen(stream, sys.stdout, args.bands, args.tokens,
                   strict_bands=args.strict_bands, direct_only=args.direct_only,
                   classify=args.classify, variants=args.variants)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
