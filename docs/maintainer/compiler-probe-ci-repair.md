# Dependency-aware compiler probes — 2026-12-08

Bounded color-d CI repair for imagery-d #16, based on
`555fdf4e46677ae27ee374c0a3667d72ea53c205`, branch
`codex/workspace-compiler-probes`. Work was confined to the owned
`/home/alexander/Dokumente/ChatGPT/color-compiler-probes` checkout. Its nine
ignored `.workspace` documents were hardlinked from the canonical workspace
and the relevant engineering contracts read before implementation.

## Repair and workflow audit

The original source-only named-argument probe fails on DMD 2.113.0 because
`color.result` publicly imports `error_d`, whose source directory is absent
from the direct compiler command. `run-compiler-probe.sh` obtains import paths
from `dub describe --compiler=<actual-selected-compiler> --data=import-paths
--data-list` in the repository root. It quotes each path independently,
propagates resolver/compiler failures, and accepts `DUB` to select a controlled
executable. Caller-supplied compilation flags remain unchanged. No global
`dub add-local`, dependency pin change or source/API change is involved.

The six-version Linux matrix pins DUB 1.40.0. Its supported/diagnostic flags,
job-level `continue-on-error`, and TC-0001 canary block are unchanged.
DMD 2.111.0 and LDC 1.41.0 remain diagnostic. The portability code is untouched.

The same source-only assumption was repaired in the rolling compiler canary,
Release Gate positive/negative contracts, and five production performance
probes. The performance workflow also watches runner changes. Its standalone
gamut-inline benchmark does not import color-d and needs no resolver. Fast CI
already queries DUB import paths for direct probes; its other consumers and
the remaining workflows build through DUB and require no corresponding change.
Only the controlled six-version matrix receives the DUB pin.

## Actual local compiler results

Host: Linux 6.17.0-22-generic, x86-64, glibc 2.44. Commands used explicit
`/home/alexander/.local/bin/dmd-*` / `ldc-*` compiler paths and
`dub-dlang-baseline`: DUB 1.40.0, built March 31, 2025. All six resolve the
checkout's `source/` and registry-installed error-d 0.4.2 `source/` paths.

| Compiler | Frontend / LLVM | Public compile probes | Special values, default + optimized | Actual debug units | Actual optimized units | Release library |
| --- | --- | --- | --- | --- | --- | --- |
| DMD 2.111.0 (diagnostic) | 2.111.0 / — | pass | CTFE assertion fails | 17 modules pass | gamut assertion fails | pass |
| DMD 2.112.1 | 2.112.1 / — | pass | pass | 17 modules pass | gamut assertion fails | pass |
| DMD 2.113.0 | 2.113.0 / — | pass | pass | 17 modules pass | gamut assertion fails | pass |
| LDC 1.41.0 (diagnostic) | 2.111.0 / 20.1.5 | impure `cbrt` errors | impure `cbrt` errors | compile fails: `cbrt` | compile fails: `cbrt` | pass |
| LDC 1.42.0 | 2.112.1 / 21.1.8 | pass | pass | 17 modules pass | 17 modules pass | pass |
| LDC 1.43.0 | 2.113.0 / 22.1.8 | pass | pass | 17 modules pass | 17 modules pass | pass |

Public compile probes comprise `named_arguments`, `public_api_root_surface`
and `public_api_direct_modules`, with `-c -i`. The additional
`linear_schedule_qualifier_probe` passes on all six. Special-value executables
use `-i`, once with default flags and once with DMD `-O -release -inline` or
LDC `-O3 -release`. Each successful executable reports both float/double
finite-edge and non-finite checks true.

Unmodified TC-0001 binaries compile on all six: all three DMD versions return
1 (the known wrong-code result); all three LDC versions return 0. These are
the existing canary outcomes, not repaired or suppressed here.

The Release Gate's actual extracted positive/negative shell contracts pass on
all three DMDs and LDC 1.42/1.43; LDC 1.41 fails its positive contract on
`cbrt`. All five modified performance probes compile with the workflow's
unchanged LDC 1.43 flags; benchmark timing was not run.

## Remaining failures and coverage limits

- DMD 2.111 fails `special_value_semantics.d:1250`, the existing
  `auditFiniteEdges!float()` CTFE assertion, with either flag set. This is a
  semantic diagnostic after dependency resolution, not a missing import.
  Its underlying numerical/compiler cause was not reduced in this CI repair.
- LDC 1.41's Phobos `cbrt` is impure; the existing `version (LDC)` routes in
  `color.oklab` and `color.cielab` violate the caller's `pure` contract there.
  This is the known TC-0005 toolchain boundary. Public attributes and
  portability implementation were preserved; no trust wrapper was added.
- With units explicitly enabled, optimized DMD runs fail the existing
  `verifyR08OptimizedMappings` assertion at `source/color/gamut.d:2126`:
  DUB exits 2 after the test executable exits 1 (1/17 modules failed).
  No independent compiler-defect reduction is claimed for that failure.
- The workflows' literal `dub test --build=debug` and `--build=release`
  commands pass on all six, but DUB 1.40's verbose commands show no
  `-unittest`. They are build/run smoke evidence. Actual debug units above
  use `dub test --force -v` with its default unittest build. Actual optimized
  units use `DFLAGS="-O -release -inline -unittest"` (DMD) or
  `DFLAGS="-O3 -release -unittest"` (LDC), plus `dub test --build=release
  --force -v`. This pre-existing workflow coverage issue is outside the
  dependency-path repair.
- An initial supplementary LDC optimized command incorrectly used DMD's
  `-inline` flag. Those invocation errors remain logged; corrected LDC runs
  use the flags above and supply the table's results.

## Retained evidence

Raw logs, exact command arrays, versions, JSON outcomes and reproducible local
validation drivers remain in ignored `.dub/compiler-probe-evidence/2026-12-08/`
in the owned checkout (`results.json`, `extra-results.json`, `infrastructure.log`,
`inputs.sha256`, `SHA256SUMS`). They are outside the consumer archive; this
concise report is under export-ignored `docs/maintainer/`.

Runner checks cover resolver failure without compiler invocation, empty
resolution, compiler exit propagation and paths/arguments containing spaces.
All workflow YAML parses and shell run blocks pass `bash -n`; the matrix
support policy and complete TC-0001 block compare identical to the base.
`git diff --check` passes. No DDox, hosted CI, consumer integration, push, PR,
merge or release was run; this is not full release qualification.
