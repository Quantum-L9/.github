# Candidate: what a record store behind a port has to be told

Prepared 2026-12-30 on `Quantum-L9/.github` main `5d390a21`, for the Foundation session to judge, change or refuse. Nothing under
`semantics/` changes. It is not admitted and grants no authority. The implementation it describes runs, and labels
everything it writes `candidate_not_admitted`.

## Decision requested

Admit a declaration from which a compiler writes the adapter of a persistence port: [record_store.candidate.yaml](record_store.candidate.yaml).
It follows `l9.pattern/provider-neutral-persistence@1`: it names records, keys and revisions, and no table, statement or
driver. `l9.binding/python-http-service@1` stays as it is. The generated file is the bound `implementation_ref`, verified like any other.

## Why nothing admitted can say it

`l9.behavior-contract/v1` states a commit whole: its identity, the stored value it compares, the records it writes, what
every answer means. It does not state the key of a record, nor where a field of a read comes from. That is all this adds.

| Existing form | What is lost with it |
|---|---|
| `implementation_ref` to product source | Nothing is stated. Every product writes keys, revisions, transactions and the lost answer again, and nothing can check it against the port contract. |
| `composition` with a package | It has no commit (`composition_operation_not_read`), refuses a provider with a port or an effect (`composition_surface_not_composable`), and its class has no state, so no connection. |
| `provider_bindings` of the topology | Whether PostgreSQL can do what a port needs, and nothing about what the port keeps |

## What already runs, and why it does not carry

Read on 2026-12-30, as the Foundation session asked.

| Where | What it has | Why not reused |
|---|---|---|
| `Cognitive.Engine.Graphs@5853a4e0` `engine/packet/packet_store.py` | row security with the tenant local to the transaction, `ON CONFLICT` for duplicates | Typed to packets. No conditions and no kept answer. The pattern is the one used here. |
| `Cognitive.Engine.Graphs@5853a4e0` `chassis/auth/auth.py` | one shared key, tenants from a claim | The signature of the claim is not checked, by its own words. A development route. |
| `Constellation.Gate@2d337f2b` `resilience/idempotency.py` | a cached answer for each tenant, actor, action and key | In one process, "never durable idempotency" by its own words. No database driver in the repository. |
| `l9-graphiti-memory@edf6fece` `adapters/postgres_store.py` | record, receipt and outbox in one transaction | Typed to memory records, and synchronous |
| `l9-graphiti-memory@edf6fece` `authz/oauth.py` | the check of an access token | Its rules were taken over. It answers with a memory principal and its grants, which another product does not have. |

## Results

| | One real service (22 operations) | Synthetic register service (2) |
|---|---|---|
| Operations without product code | 17 | 1 |
| Operations that call one function of the product | 5 | 1 |
| Shown | its 46 witnesses, 135,130 calls answered like the ports in memory | 27 checks |

Both on PostgreSQL 16. The second one shares nothing with the first and was written to be small.

| Refusal or failure | Answer |
|---|---|
| a stale revision, also under 20 racing writers and two processes | not committed. One of them wins. |
| a key another scope has taken | not committed, and nothing about who has it |
| a value that could not be returned as given | not committed |
| a connection that dies while it commits, before or after the commit took effect | no answer. The repeat with the same identity decides. |
| a change of a shared row while a commit that read it is running | it waits. Without this, a tenant's commit overtook one that is for everyone. The review found it, not the tests. |

An independent reviewer attacked it three times: thirteen findings, then five, then one. All are repaired.

## Open, and the Foundation's

1. `l9.behavior-contract/v1` does not say what a repeat of an identity with other content is. The implementation answers
   with the kept answer and says in its manifest that whoever issues the identity binds it to the content.
2. Whether `shared_scope` belongs into the declaration or into the port contract. Only the first product needs it.
3. Whether `functions` is acceptable at all. It is a named handover to product code inside a transaction, and it is
   recorded in the package manifest. Without it, five operations of the first product would be written by hand whole.
4. The sign-in port is the same store with a verified token in front. It is not proposed here: only one product needs it.
