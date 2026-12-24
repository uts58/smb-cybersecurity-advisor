# Where the knowledge base comes from

Everything in `knowledge_base.jsonl` is NIST's own text. No other organization's framework is included.

| Content | Source | Version |
|---|---|---|
| CSF 2.0 Functions, Categories, Subcategories and Implementation Examples | [usnistgov/oscal-content](https://github.com/usnistgov/oscal-content), `nist.gov/CSF/v2.0` | Release v1.6.0, catalog version 1.2.1 |
| SP 800-53 families, controls and enhancements | Same repository, `nist.gov/SP800-53/rev5` | Release v1.6.0, SP 800-53 release 5.2.0 |
| CSF 2.0 introduction, Profiles, Tiers and glossary | [NIST CSWP 29](https://doi.org/10.6028/NIST.CSWP.29) (PDF) | February 26, 2024 |
| Plain-language advice for each CSF Function | [NIST SP 1299](https://doi.org/10.6028/NIST.SP.1299) (PDF) | February 2024 |
| SP 800-53 abstract and control structure | [NIST SP 800-53 Rev 5](https://doi.org/10.6028/NIST.SP.800-53r5) (PDF) | Includes updates as of December 10, 2020 |

The repository belongs to NIST: NIST's [SP 800-53 download page](https://csrc.nist.gov/projects/risk-management/sp800-53-controls/downloads) links to it. The exact commit and the checksums of both catalogs are in `build_knowledge_base.py`. The PDFs used for `nist_prose.jsonl` had these SHA-256 checksums:

- CSWP 29: `3c31f46fee98cac0c4323453e5109291a213b4de7fef8c058af9bf67f717433c`
- SP 1299: `5db59917d92013f06dfefdc62604230959ee34b93db1fd22de726f83d9345f09`
- SP 800-53 Rev 5: `fc63bcd61715d0181dd8e85998b1e6201ae3515fc6626102101cab1841e11ec6`

## Terms of use

- **Catalogs:** [public domain](https://github.com/usnistgov/oscal-content/blob/v1.6.0/LICENSE.md) in the United States, and released worldwide under CC0 1.0.
- **PDFs:** [NIST Technical Series publications](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications) by NIST employees have no copyright protection in the United States. Elsewhere, NIST grants a free worldwide right to reprint them and make derivative works. NIST asks for a citation followed by "Republished courtesy of the National Institute of Standards and Technology."

Republished courtesy of the National Institute of Standards and Technology. NIST does not endorse this product.

## How the text was prepared

- **One passage per item.** Each family, control, enhancement, Function, Category and Subcategory is one passage. The longest is about 1,400 tokens.
- **IDs** are the ones NIST prints, such as `AC-2(1)`, not the zero-padded `AC-02(01)`.
- **Subcategory names.** NIST gives Subcategories no short title, so the name is the outcome statement itself.
- **Blanks to fill in** are shown as the publication shows them: `[Assignment: organization-defined frequency]`. The catalog words some of these blanks more briefly than the PDF does.
- **Withdrawn items** have no passage. `nist_controls.json` lists them separately, with what replaced them.
- **Left out:** SP 800-53A assessment procedures (written for auditors), related-control lists, bibliographies, and the PDFs' front matter and change logs. The CSF catalog contains no mappings to other organizations' frameworks. SP 800-53 names a few ISO standards but does not quote them.
- **Intro passages** in `nist_prose.jsonl` were copied from the PDFs, with line breaks repaired. They have a section label instead of a control ID.

## Updating

1. Change the release, commit and checksums in `build_knowledge_base.py`.
2. Run `python data/build_knowledge_base.py`. It needs no packages.
3. Run `python data/validate_eval_dataset.py` and the tests. The tests hold the expected counts.

Any change to the passages makes each install send them all to its embedding vendor again on its next start.
