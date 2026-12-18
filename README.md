# ALMA Product Filter

[![DOI: 10.5281/zenodo.25339772](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25339772-blue)](https://doi.org/10.5281/zenodo.25339772)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](#quick-start)
[![Latest release](https://img.shields.io/github/v/release/nil-jara-buil/alma-product-filter?label=release)](https://github.com/nil-jara-buil/alma-product-filter/releases/latest)
[![Tests](https://github.com/nil-jara-buil/alma-product-filter/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/nil-jara-buil/alma-product-filter/actions/workflows/tests.yml)

Screen an existing CSV manifest for candidate primary-beam-corrected continuum FITS products. The filter uses band labels and filenames. It runs offline with the Python 3.10+ standard library.

## Quick start

From the directory containing `alma_filter.py`, run

```sh
python3 alma_filter.py examples/synthetic.csv
```

The example is fictional. The default run prints the following rows to standard output.

```csv
member_ous_uid,matched_bands,filename
demo-A,6,demo_sci.cont.pbcor.fits
demo-D,3,d_sci.cont.pbcor.fits.gz
```

The default bands are 3, 6 and 7. Both demo-A and demo-D pass. The band selection excludes demo-B, while demo-C lacks the required continuum token.

To select only Band 6, run

```sh
python3 alma_filter.py examples/synthetic.csv --bands 6
```

To select cube candidates in Bands 6 and 7, replace the entire list of required filename tokens. This example returns demo-C.

```sh
python3 alma_filter.py examples/synthetic.csv --bands 6 7 --tokens _sci .pbcor cube
```

## Input contract

Supply a UTF-8 CSV with a header and one row per product. A UTF-8 byte order mark is accepted. Join observation metadata to product URLs before running the filter. Extra columns are ignored.

| Required column | Meaning |
| --- | --- |
| `member_ous_uid` | Member observation unit identifier. Surrounding whitespace is trimmed. Blank identifiers are skipped. |
| `band_list` | Explicit band labels, such as `Band 6`, `3.0` or `"3,7"`. Quote fields containing commas. |
| `access_url` | Product URL or slash-separated path. Only the final path component is used for matching. |

## Selection and output

1. Extract numeric tokens representing whole bands from 1 through 10. Keep rows with at least one requested band. The parser is permissive. For example, `3-7` yields bands 3 and 7 only. Avoid ranges, frequencies and unrelated numbers.
2. Remove query strings and fragments, take the final path component and percent-decode it. Require a `.fits` or `.fits.gz` suffix and every requested substring. The defaults are `_sci`, `.pbcor` and `cont`. Matching ignores case.
3. Write the trimmed identifier, sorted space-separated intersection of bands and decoded filename. Input order and repeated rows are preserved. A successful run with zero matches writes just the header.

Redirect standard output to a fresh file to save the CSV. Keep inputs and outputs outside the repository. Identifiers and filenames can reveal targets. Check the exit status before using the output. A late input error can leave partial output.

## Optional screening rules

All four options are independent. Without them, the three output columns and
the permissive selection rules above are unchanged.

- `--strict-bands` skips the entire row if any part of the list is invalid.
  Use labels 1 through 10 without leading zeros, optionally followed by a
  decimal point and zeros. Each label may start with `Band ` (case insensitive).
  Separate labels with commas or whitespace. For example, `"Band 6, 7.0"`
  passes. Ranges, signs, units, empty lists and mixed lists such as `"6,11"`
  fail. Skipped rows do not produce an error.
- `--direct-only` skips URLs with a host and a decoded `/datalink/` path
  segment, ignoring case. A local directory with that name is allowed.
  It also skips filenames containing a slash or backslash after decoding.
  This heuristic cannot establish whether a URL serves a FITS file.
- `--classify` appends a `variant` column without removing any rows.
- `--variants` keeps only the listed classes after the existing band,
  suffix and substring checks. It does not add a column by itself.

For example, to keep plain continuum and Taylor term zero candidates and
show their inferred classes, run

```sh
python3 alma_filter.py examples/synthetic.csv --strict-bands --direct-only --classify --variants plain_continuum mtmfs_tt0
```

Both example matches receive the label `plain_continuum`. Classification
uses case-insensitive tokens separated by dots, underscores or hyphens.

| Filename evidence | Variant |
| --- | --- |
| Two or more distinct markers from the next four rows | `ambiguous` |
| `tt0` | `mtmfs_tt0` |
| `tt1` | `mtmfs_tt1` |
| `alpha` | `spectral_index_alpha` |
| `contsub` | `continuum_subtracted` |
| No marker, standalone `cont` and no other numbered `tt` or `alpha` token | `plain_continuum` |
| All other cases | `unknown` |

The default substring filter accepts `contsub` because it contains `cont`.
A variant filter can exclude it. A marker can also occur in a target name.
Treat these labels as hints and verify the data before drawing conclusions.

## Verification

Run the offline unit tests and compare the example output byte for byte with the fixture. The second command uses a POSIX shell and `diff`.

```sh
python3 -B -m unittest -v
python3 -B alma_filter.py examples/synthetic.csv | diff - examples/expected.csv
```

## Scientific scope

The filter never queries the archive, downloads products or inspects FITS headers. Substrings can generate false positives and false negatives. The band labels describe the supplied metadata and may cover multiple products. Verify each candidate against archive metadata and FITS headers before use. Selection establishes neither calibration quality nor sky coverage, sensitivity or a detection.

## Citation

Jara i Buil, N. *ALMA Product Filter: An Offline Python Tool for Screening and
Classifying ALMA FITS Product Candidates* (Version 1.0.0) [Software]. Zenodo.
[https://doi.org/10.5281/zenodo.25339772](https://doi.org/10.5281/zenodo.25339772)

## Contributing

Open an issue before starting work. Use synthetic examples and keep unpublished
data, credentials and local paths out of issues, commits and pull requests.

Work on a separate branch and open a pull request against `main`. Include a
line such as `Closes #123` in the description, replacing 123 with the number
of an open issue in this repository. GitHub closes the issue on merge.
The issue check and both Python test jobs must pass. If you reopen an issue,
edit the pull request description to rerun the check.

## Provenance

Adapted with AI assistance from the band parsing and product filtering logic in
Nil Jara i Buil’s ALMA archive workflow. The CSV interface, tests and optional screening rules were developed with AI assistance.
