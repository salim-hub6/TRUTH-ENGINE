# Targeted Counter-Check Policy

## Purpose

Test the weakest material premise or inference without performing repetitive role-play or adding artificial disagreement. A counter-check is justified only when its outcome could change a material conclusion or its stated limitations.

## Operating rules

- FAST uses one primary response and no second review request.
- STANDARD may perform at most one targeted counter-check after the primary response.
- DEEP may perform additional checks only when each one tests a distinct material alternative, source conflict, falsifying observation or consequential uncertainty. The primary request plus all follow-ups must fit the same total call, token, timeout and cost budget.
- Ask the counter-check to identify the weakest necessary assumption, the strongest plausible alternative, or a concrete observation that would overturn the result.
- Reuse a compact evidence packet with stable provenance references; do not resend full context unless necessary.
- A simulated critic inside one context is not an independent reviewer. Separate calls require separate request budget. Separate agents require actually separate contexts and declared reviewer instances.
- Parallel review is disabled by default. It can be explicitly enabled for DEEP only when true concurrency, isolated contexts, separate reviewer instances and cost reservation are available.
- Do not repeat the same check after it fails to add new evidence or a discriminating test.
- A retry is reserved for a transient technical failure, not disagreement. It consumes one of the same remaining total model-call slots and also increments the retry counter; retry allowance does not create extra calls beyond the mode ceiling.
- Stop on budget exhaustion or deadline and report what remains unresolved.

## Required audit fields

Record why the counter-check was needed, what distinct uncertainty it targeted, its evidence inputs, the actual execution level, request/reservation identifiers, usage, result, and whether it changed the conclusion. Do not claim improvement merely because another role was invoked.