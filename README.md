andwhat

andwhat answers one question:

Given what actually runs, what must exist to explain it — and does it?

This is not a deployment tool.
It does not enforce policy.
It does not repair systems.

It observes, proves closure, and—when asked—packages evidence.

Why this exists

In long-lived systems, intent drifts.

Documentation becomes aspirational.
Health checks become symbolic.
“What runs” turns into an assumption.

andwhat treats assumption as a failure mode.

It replaces belief with evidence by following three independent truth surfaces:

Runtime truth — what the process actually imports

Declared execution truth — what the system claims it will execute

Explicit inclusion truth — what the operator says shapes behavior

From these, it answers a narrower, harder question:

Is the system still explainable?

Operating posture

andwhat has two modes, intentionally sharing the same interface.

Scan-only

Observes runtime and declared execution

Produces closure and provenance artifacts

Copies nothing

Safe to run repeatedly, even on production systems

Pack

Everything in scan-only, plus:

Copies the discovered closure set into a dedicated pool

Each run produces an immutable snapshot

The difference is not what is observed — only whether it is preserved.

Dedicated pools are not an optimization

Each pack run writes to a unique output directory.

Nothing is overwritten.
Nothing is merged.
Silence is meaningful.

This makes drift detectable without copying, and snapshots deliberate rather than habitual.

If nothing changed, there is nothing to package.

What this tool refuses to do

andwhat will not:

infer intent

synthesize missing files

“heal” configuration

restart services

guess what you meant

If something is missing, that absence is recorded.

Missing is evidence.

What you get

Each run produces artifacts that can be audited without trust:

explicit closure lists

missing execution references

provenance tags (why a file was included)

a bounded, deterministic snapshot when requested

Everything is reconstructable.
Nothing is hidden.

Design lineage

andwhat is built in the same discipline as Whitchway:

observation precedes action

evidence outranks memory

silence carries information

refusal is a valid outcome

It exists to answer “and what, exactly?” — and then stop.

Repository structure

andwhatprobe.py — runtime observation (import surface, optional routes)

andwhat.py — closure analysis and optional packaging

section8.15/ — design lineage reference

The tool is intentionally small.
Its power comes from what it refuses to assume.

MIT License

Copyright (c) 2026 abugarr

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

