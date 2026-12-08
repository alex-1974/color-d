# Ray Trace optimized-unit investigation — 2026-12-08

## Disposition and isolation

A bounded **test-only correction** is justified. The failed exact comparison
confuses a historical R0.8 observation with an algorithmic equality contract.
No production mapping defect or compiler wrong-code defect was established.
Production source before `version (unittest)` is byte-identical to the base.

Base: `03ceab49fb00b577229f2bab9bde5c94dd45100c`.
Branch: `codex/color-optimized-unit-investigation`.
Owned worktree: `/home/alexander/Dokumente/ChatGPT/color-unit-investigation`.
The nine ignored `.workspace` documents are hardlinks to the supplied canonical
context. AGENTS, workspace numerical/quality/workflow/toolchain rules, repository
README/design/roadmap, numerical policy, gamut ADRs and compiler policy were read.
The main agent assigned this branch/base for isolation instead of the usual
develop base; it was not directly selected by the user.

The probe checkout was read for source identity, rules, and retained evidence;
its working files were not edited. The original dirty color checkout was not
accessed. CI/probe repair is a separate task. No workflow, dependency, API,
attribute, trust boundary, release metadata or production arithmetic changed.

## Correct failing pair and reduction

At the base, `source/color/gamut.d:2126` compares `referenceRayF` against
`productionRayF`, **not** the Local MINDE pair (which starts at line 2115).
DMD 2.113 optimized enabled units reproduce the failure. A `-g` reproduction
and GDB breakpoint on `_d_assertp` identify accepted sample index 10:

```text
OKLCH float = (0.31134533882141113, 0.39985591173171997, 239.57923889160156°)
reference RGB = (0, 0.034565351903438568, 0.083739139139652252)
production RGB = (0, 0.034565351903438568, 0.083739109337329865)
deltaEOK = 8.0245207811913133e-8
```

Only blue differs here, by four binary32 ULPs. Local MINDE outputs agree.
The actual first cube intersection yields Oklab a/b coordinates
`-0x1.1f16p-10f`, `-0x1.a9a0bcp-3f`. Chroma reconstruction differs:

- reference: `toOklch` → `oklabChromaMagnitude`, with a separately materialized
  squared magnitude;
- production: direct `sqrt(a*a + b*b)` in Ray Trace.

`tests/numerical/ray_trace_rounding_probe.d` reduces this to Phobos `sqrt` and
two scalar operands, without color-d/error-d imports. A non-inlined squared-sum
return makes the materialization explicit. Results on all three DMD versions:

| Mode | Direct | Materialized | Wider calculation |
| --- | --- | --- | --- |
| default | 0.20782898366451263 | 0.20782898366451263 | 0.20782899317264875 |
| optimized | 0.20782899856567383 | 0.20782898366451263 | 0.20782899317264875 |

LDC 1.42/1.43 use the materialized result in both modes. The optimized DMD
value is closer to the wider result. Disassembly shows the ordinary reference's
scalar SSE multiply/add and stored squared sum versus x87 extended expression
arithmetic on the direct route. As a causal integration control, materializing
**only** the production squared sum through a non-inlined helper makes the
original exact-comparison unit suite pass on all three optimized DMD versions.
This control is retained as evidence, not adopted as production overhead.

The [D floating-point specification](https://dlang.org/spec/float.html) permits
intermediate precision wider than the expression type. A cast does not establish
an exact cross-route equality contract. The reduction and control explain this
failure without asserting compiler blame or adding a compiler-specific workaround.

## Domain and observed outputs

The permanent corpus accepts 4,096 paired out-of-gamut inputs from LCG seed
`0xC010_D008_2026_0020`: L in 0.05..0.95, C in 0.22..0.46, hue in 0..360°,
with float values explicitly constructed from double candidates. A candidate is
accepted only when both scalar-width conversions are outside the target gamut.
Both output routes remain strictly finite/in `[0,1]`; classification is unchanged.

The instrumented full-context and separated audits agree at the first failure.
Instrumentation stores outputs before printing; GDB observes the unchanged
optimized binary. Local MINDE remains exact on all measured samples.

| Corpus / DMD optimized | Nonzero Ray pairs, float / double | Max deltaEOK, float / double | Max RGB component difference, float / double |
| --- | --- | --- | --- |
| original 4,096 | 330 / 330 | 4.2670433e-7 / 1.3732700e-15 | 1.7136335e-6 / 4.7739590e-15 |
| extended 65,536 | 4,885 / 4,916 | 3.3406800e-6 / 2.7133826e-15 | 2.8312206e-6 / 5.3290705e-15 |

All three DMD versions have the same measured distributions. Default DMD and
both LDC modes have zero paired differences in the extended corpus. This does
not imply cross-compiler bit identity: LDC and DMD can differ from one another.

## Independent bounds and retained fixtures

`tests/numerical/ray_trace_reference.py` evaluates the four-intersection
algorithm independently at 80 decimal digits with rational RGB/XYZ matrices and
published decimal Oklab matrices. It evaluates real arithmetic rather than
emulating production rounding and uses neither production binaries nor their
mapped outputs as expected values. The scalar-specific parallel/interior margins
remain algorithm controls in the reference; they do not supply test tolerances.

The complete original corpus was compared to this reference for each distinct
DMD/LDC route. DMD mode/version outputs match one of the two audited DMD routes;
LDC 1.42/1.43 default/optimized outputs coincide. The maxima below cover both
reference and production paths. Seven fixtures retain the first failure,
paired-error maxima and independent-error maxima in ordinary D units.

| Family / scalar | Max RGB error | Max Oklab error | Per-route RGB budget | Per-route Oklab budget |
| --- | --- | --- | --- | --- |
| DMD float | 2.6252015e-6 | 6.8493150e-7 | 4e-6 | 1e-6 |
| LDC float | 3.2185002e-6 | 8.9906269e-7 | 4e-6 | 1e-6 |
| DMD double | 5.6895908e-15 | 1.4250616e-15 | 8e-15 | 2e-15 |
| LDC double | 5.9766470e-15 | 1.6982315e-15 | 8e-15 | 2e-15 |

Budgets are explicit engineering regression guards above independently observed
error, not proven global mathematical error bounds. Pairwise limits are their
sums, using the triangle inequality: float RGB 8e-6 / deltaEOK 2e-6; double
RGB 1.6e-14 / deltaEOK 4e-15. Pairwise tolerance/observed-maximum ratios are
about 4.67/4.69 for float RGB/delta and 3.35/2.91 for double. Finite gamut
membership is still required independently; NaN cannot pass these comparisons.
No JND, convergence threshold or universal epsilon is repurposed.

The fixtures independently constrain RGB within the per-route budgets, so a
shared error in production and the slower reference cannot hide behind their
agreement. Re-evaluating the fixtures with 100 rather than 80 digits changes
components by at most 4.46e-80, far below even the double budget. Reference
fixture constants are rounded once to their public scalar type in the D unit.

The initial exploratory Python oracle omitted the no-finite-intersection
fallback when all ray direction components are below the parallel margin.
That harness defect was identified at sample 3352 and corrected **before**
qualifying bounds. Final `final-*-oracle-audit.json` files use the checked-in
reference, including the fallback; earlier exploratory output is not acceptance
evidence.

## Regression discrimination

Both optimized DMD 2.113 and LDC 1.43 reject these separately compiled mutations
of copied modules; tracked source remains unchanged by the mutations:

1. Production uses one intersection instead of four: compilation succeeds,
   execution exits 1 at the paired reference assertion.
2. Both production and reference return black for out-of-gamut rays: paired
   assertions pass, execution exits 1 at the new independent fixture assertion.

The unchanged original test fails, the corrected actual suites pass, and the
corrected suite still distinguishes bad mapping behavior. No production change
is needed merely to enforce a historical exact observation.

## Actual enabled-unit matrix

Controlled DUB 1.40.0, explicit `/home/alexander/.local/bin/` compiler paths,
Linux x86-64, registry error-d 0.4.2, worktree-local build cache. Verbose commands
contain `-unittest`; every successful cell reports **17 modules passed unittests**.

| Compiler | Default enabled units | Optimized enabled units |
| --- | --- | --- |
| DMD 2.111.0 diagnostic | pass | pass |
| DMD 2.112.1 supported | pass | pass |
| DMD 2.113.0 supported | pass | pass |
| LDC 1.41.0 diagnostic | compile failure: impure cbrt | compile failure: impure cbrt |
| LDC 1.42.0 supported | pass | pass |
| LDC 1.43.0 supported | pass | pass |

Commands (substitute the explicit compiler path):

```sh
/home/alexander/.local/bin/dub-dlang-baseline test --force --cache=local -v --compiler=COMPILER
DFLAGS='-O -release -inline -unittest' /home/alexander/.local/bin/dub-dlang-baseline test --build=release --force --cache=local -v --compiler=DMD
DFLAGS='-O3 -release -unittest' /home/alexander/.local/bin/dub-dlang-baseline test --build=release --force --cache=local -v --compiler=LDC
python3 tests/numerical/ray_trace_reference.py
python3 tests/numerical/ray_trace_reference.py --audit EVIDENCE/dmd-4096.csv
```

The literal CI `dub test --build=debug/release` invocations without enabled
units are not counted as tests here. That workflow coverage issue remains with
the separate CI work. No DDox, hosted CI, imagery consumer run, push, PR, merge
or release was performed.

## Patch paths and retained evidence

Patch paths:

- `source/color/gamut.d`: two Ray Trace comparisons, a corpus-specific comparison
  helper, and seven independent fixtures, all confined to unittest builds.
- `tests/numerical/ray_trace_reference.py`: reproducible independent fixture
  generation and optional CSV differential audit; mpmath is maintainer-only.
- `tests/numerical/ray_trace_rounding_probe.d`: standalone precision reduction.
- this report.

Raw evidence is retained under the owned worktree's ignored
`.dub/optimized-unit-evidence/`:

- `baseline-gamut.d`, `baseline-dmd-2.113.0-{default,optimized,optimized-g}.log`,
  `gdb-first-failure.log`, `baseline-disassembly.txt`;
- `audit_matrix.py`, `audit-matrix.{json,log}`, per-cell 65,536-case CSVs,
  `context-audit-dmd-2.113.0.csv`, `full-context.csv` and generation scripts;
- `first-intersection.log`, `reduction-matrix.log`, `causal-results.json` and logs;
- `final-{dmd,ldc}-oracle-audit.json`, `final-fixtures.json`;
- `final-unit-matrix.json` and twelve verbose `final-*.log` files;
- `mutation-results.json` and failing mutation logs;
- `SHA256SUMS` for retained source, commands, logs, JSON and CSV evidence.

The requested `/tmp/color-optimized-unit-investigation.md` additionally records
the final unsigned patch commit and final cleanliness verification.

## Explicit limits and unresolved facts

- These bounds qualify the fixed 4,096-case corpus on the measured Linux x86-64
  supported matrix. The 65,536-case float maximum exceeds the smaller corpus's
  delta gate. Extending the permanent corpus requires fresh independent error
  qualification; **do not promote these bounds to a full-domain guarantee**.
- No exhaustive rounding/conditioning proof, other architecture, other OS,
  new compiler generation or full finite input space is qualified here.
- The independent oracle uses the retained decimal Oklab model, not an external
  normative implementation executable. It is an independent high-precision
  evaluation route, not a standards conformance certification.
- LDC 1.41's existing cbrt purity failure and DMD 2.111's separate CTFE finite-edge
  diagnostic are not repaired. A passing DMD 2.111 unit suite does not resolve
  that separate special-value probe.
- The CI unit-enablement gap, known TC-0001 canary behavior, and unrelated
  compiler/integration investigations remain outside this patch.
- No upstream compiler issue is filed or claimed necessary for this specified
  precision difference. No compiler-version fork, forced rounding overhead or
  new `@trusted` code is introduced.
CI now invokes .github/scripts/run-unit-tests.sh for default and optimized modes.
It explicitly enables -unittest, uses compiler-appropriate optimization flags,
and requires nonempty actual runtime unittest discovery. A successful build
without a unittest marker is rejected (tested with a stub build tool).
The independently qualified Ray Trace correction is confined to unittest code;
production arithmetic and public API remain byte-identical. Local latest-DMD
and latest-LDC optimized runs through the actual CI runner pass 17 modules.
The retained final matrix covers all four supported compilers in both modes;
LDC 1.41 remains a diagnostic cbrt failure. Original precision reduction,
independent high-precision reference and mutation controls are described in
optimized-unit-investigation.md. Small matrix/oracle/mutation receipts are
tracked in optimized-unit-evidence-2026-12-08; broad raw CSVs remain at their
explicit historical local evidence path, not falsely claimed as Git content.
