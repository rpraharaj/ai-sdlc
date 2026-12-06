---
type: requirements
title: "Broken qualified requirements fixture"
description: "Negative eval fixture with duplicate active ID and reused withdrawn ID."
status: draft
x-sdlc-strict: true
---

<!-- eval-fail: duplicate-and-reused-withdrawn-id -->

# Requirements: Broken Auth

## Functional requirements

| Id | Statement | Priority | Status |
| --- | --- | --- | --- |
| R-AUTH-001 | First login rule | Must | active |
| R-AUTH-001 | Duplicate active ID | Must | active |
| R-AUTH-004 | Reused withdrawn ID | Must | active |

## Withdrawn requirements

| Id | Reason |
| --- | --- |
| R-AUTH-004 | Retired legacy flow |
