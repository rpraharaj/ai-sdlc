# Independent visual review

Award integer points from zero through each maximum. Zero means absent or unusable, half means usable with substantial friction and full points require demonstrated evidence. Use these keys in the ratings object.

| Key | Max | Question |
| --- | ---: | --- |
| task | 15 | Can the intended user complete the task, correct errors and return? |
| hierarchy | 15 | Is the first action clear and priority information easy to scan? |
| typography | 10 | Does the rendered type scale clarify labels, numbers and long text? |
| spacing | 10 | Does grouping, alignment and density support the task? |
| identity | 10 | Which domain-specific decision differentiates this view? |
| consistency | 10 | Are shared components and semantic tokens used coherently? |
| responsive | 10 | Do supported layouts retain the necessary information and controls? |
| interaction | 10 | Do controls visibly respond across success, failure and recovery? |
| accessibility | 5 | Can users navigate and read the content without relying on color or a pointer? |
| content | 5 | Are values, imagery, language and finishing details credible? |

Use JSON containing `verification` (the exact printed SHA-256 of verification.json), `reviewer`, `checked_views` (sorted ID array), `ratings` (all keys above), `observations` (include image names, findings and evidence for each view), and `blockers` (array, empty only after resolution). Keep the report outside the prototype's rendered resources.

90–100 is eligible for owner review, 80–89 needs targeted polish, 70–79 needs another design pass and below 70 revisit the approach. These initial thresholds need calibration. Record a documented owner decision in `owner_exception` to accept a lower score only when all mandatory checks pass. A score grants no approval.
