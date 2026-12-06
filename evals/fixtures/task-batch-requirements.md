---
type: requirements
title: "Hub requirements (fixture)"
description: "Fixture requirements for the task-batch eval."
status: draft
---

<!-- eval: fixture — not a live program -->

# Hub requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | Record an expense | Must | G-1 | row stored | owner |
| R-2 | Split an expense between members | Must | G-1 | shares sum to total | owner |

```gherkin
@SC-01 @R-1
Scenario: Record
  Given a household
```
