# Ledger architecture

AI Infra 与底层算法

## 功能模块

| ID | Responsibility | Contract | Core | Tests |
|---|---|---|---|---|
| M1 | Paired measurement input | Experiment and named report | `tailledger/paired_records/contracts.py` `tailledger/paired_records/pairing.py` `tailledger/paired_records/partitions.py` | `tests/test_records.py` `tests/test_pairing.py` |
| M2 | Exact finite assignment statistics | Tail and assignment counts | `tailledger/assignment_space/tails.py` `tailledger/assignment_space/distribution.py` `tailledger/assignment_space/joint.py` | `tests/test_tails.py` `tests/test_distributions.py` |
| M3 | Certification family publication | Certificate and snapshot | `tailledger/certificate_family/models.py` `tailledger/certificate_family/policy.py` `tailledger/certificate_family/ledger.py` `tailledger/certificate_family/inspection.py` | `tests/test_family.py` `tests/test_console.py` |

The session registers measurement terms before the command processes report requests. Statistical calculations expose exact marginal distributions and joint assignment counts. The certificate family owns the state of the published experiment and each report. The console routes reports, analysis and lifecycle requests.

## 回归边界

| ID | Behavior | Location | Tests |
|---|---|---|---|
| TRAP-52 | Named assignment positions are interpreted consistently for publicly ordered complete paired records. | `tailledger/paired_records/pairing.py` | `tests/test_pairing.py` |
| TRAP-43 | An all-zero paired report has a defined exact tail count and fraction. | `tailledger/assignment_space/tails.py` | `tests/test_tails.py` |
| TRAP-09 | Large signed measurement totals retain exact integer values. | `tailledger/paired_records/contracts.py` `tailledger/assignment_space/distribution.py` | `tests/test_distributions.py` |
| TRAP-14 | Report-ID collision fails without consuming a second report or revision. | `tailledger/certificate_family/ledger.py` | `tests/test_family.py` |
| TRAP-61 | Reports project onto registered subjects by name; missing subjects are zero at their own slot and row order never changes the assignment ensemble. | `tailledger/paired_records/pairing.py` | `tests/test_named_alignment.py` |
| TRAP-62 | Offer selection and later claims use the exact joint union mask against the cap, with stable submission-order fallback; failed publications leave no partial state. | `tailledger/certificate_family/policy.py` `tailledger/certificate_family/ledger.py` | `tests/test_joint_policy.py` `tests/test_console_joint.py` |
| TRAP-63 | Retiring a report frees only assignments no active report covers, and audit overlap counts match the stored integer masks. | `tailledger/certificate_family/inspection.py` | `tests/test_joint_policy.py` |
| TRAP-64 | 128 complete 10-subject experiments stream through the JSON Lines entry point inside the single-process time and memory envelope. | `tailledger/__main__.py` | `tests/test_throughput.py` |
