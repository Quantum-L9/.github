# FND-L2d: CNV-17 product-authored provenance candidate

Campaign `foundation-12-10`, lane FND-L2d (CTO ASSIGN FND-A11). This is a docs-only candidate pack
under `docs/candidates/cnv17-product-authored-provenance/`. Nothing under `semantics/` or
`docs/semantic-foundation/` changes, and nothing is registered or admitted.

## Requirement (State K1 = GAP; consumer acceptance spec)

| Requirement | Where the candidate meets it |
| --- | --- |
| An admitted `product_authored_source` provenance class with roles implementation / semantic_contract / verification, carrying no authority and never compiler-generated | `artifact_model.yaml#artifacts.product_authored_source`, `authority_class: evidence`; rules `a_path_attested_by_a_compiled_artifact_record_is_never_product_authored_source` and `product_authored_source_grants_no_authority_and_admits_nothing` |
| Maps from owner-declared typed nested grammar for `repository_structure.{semantic,implementation,validation}_roots` | `roles` mapping. The grammar stays the engine's (`repository_spec.schema.yaml:49-56`) and is not declared by Foundation. |
| Per-file evidence = repository-relative path + raw-byte sha256 at the exact commit bound to the topology digest | Required `repository`, `commit`, `product_topology_digest`, `path`, `digest`; digest basis `fixture_ir` `product_authored_file` |
| `_attested_paths` adds these paths; unattested files still fail | Engine change after admission (README §5); witnesses show unattested, modified and mismatched files stay unprovenanced |

## Operator bar (CNV-17)

- **Reuse:** RepositorySpec roots and authoritative surfaces, `provenance-and-coordinate@1` and the
  `fixture_ir` digest basis are reused unchanged.
- **Smallest correction:** two additive records.
- **No new manifest architecture:** none added.
- **No duplicate ownership:** the root grammar stays with its owner.
- **No fabricated provenance:** repository-authored claims are never provenance.
- **`repository_structure_realized`:** its other failure reasons are unchanged.

## Decisions recorded

- No `repository_spec.schema` successor and no contract successor (README §2).
- `authority_class: evidence`, the admitted class for a record that attests and grants nothing.
- The release number in the scratch record (`v3.56.0`) is a prediction; registration assigns the
  real number.

## Acceptance

- Gap proof, minimal delta, predicted subject with declared closure `pass`, and the scratch
  validator `pass`.
- Synthetic and real (`l9-state@3ec2157`) witnesses decided as required.
- CI checks green on the pull request.
