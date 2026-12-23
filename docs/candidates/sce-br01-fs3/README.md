# SCE-BR01 FS-3: specimens, falsifying cases and drafts for v3.67.0

Not canonical, and not a release record. The change is in `semantics/`; the decision record is ADR-057. Everything here is synthetic: no product owns `slot`, `order`, `coverage` or `item`.

## Comparing another implementation with the reference check

`scripts/behavior_contract.py` is the reference. `check_text(text, schema, generable=...)` returns a list of `Problem(rule, path, value)`, empty when the document is valid. `rule` is the exact `semantic_rules` string, or `structural` for a wrong shape or an unreadable text.

`falsifying/cases.yaml` lists the cases. `scripts/behavior_contract_cases.py` turns each one into its document text; it needs only PyYAML and can be vendored unchanged with the `falsifying` directory (`materialized(directory)` yields every case and its text).

- `edits` change the `base` document, in order; `change` says the same in words.
- `rule` is the only rule the document breaks. Compare the set of rules; paths and values are not part of the verdict.
- `generable: true` asks whether the document's own content may support a generable disposition. Those documents are valid without the question.
- Judge the text, not a parsed copy. A file is UTF-8 without a byte order mark; `check_bytes` decides that too, and a case with an `encoding` is judged on `encoded(case, text)`. Read the text with PyYAML's pure Python `SafeLoader`, never the C loader; a text that reader refuses is `structural`. A repeated mapping key, an ambiguous plain scalar, an explicit tag and a raw U+0085, U+2028 or U+2029 are decided on the text alone, and a text that fails there is not read further.

`accepted/cases.yaml` lists valid documents that a reader could wrongly refuse, in the same form without a `rule`. `materialized` reads that directory too. An implementation accepts each of them, with `generable` asked.

`specimens/index.yaml` lists the six specimens with both digests. `semantic_digest` is recorded in ImplementationIR provenance, `file_digest` in a topology's `contracts.behavior`.

## The examples

`specimens/<operation>.examples.yaml` holds one example or more for every outcome, and one or more unanswered call for every effect (`unanswered_effect`). Each is written by hand from the schema and the specimen. No implementation computed one.

- `calls` is every port call in order. `arguments` and `writes` are exact, and an absent one is left out. A call either has an `answer` or `raises`.
- `expect` is the outcome, field by field as `l9.binding/python-behavior@1` returns it. `value_json`, where present, is the value as compact JSON, so the order of its members can be compared too.
- `digests` gives the canonical text by hand and the sha256 of its bytes. `if_canonicalizations_are_swapped` is what the wrong canonicalization would give, so a swap is caught.

The reference check tests that each example fits its document: declared calls, sorts, reason codes and coverage. It computes no expected result.

## Release drafts

`docs/semantic-foundation/v3.67.0/` is the release record. It is cut from `README.release-draft.md` and `RELEASE_VALIDATION.release-draft.md`: the leading comment is dropped and every `<measure>` is filled at the subject commit. The two files stay here only as that source, because the record is cut again after each change below it. Where they differ, the record states what was measured. SC-008 says whether it is current: it fails while a file it lists has other bytes.
